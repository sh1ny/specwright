import 'dart:convert';
import 'dart:io';

import 'package:path/path.dart' as p;

import '../entry/regular_file.dart' show NotRegularFile, readRegularFile;
import '../settings/rules.dart' show SettingsStop, loadSettings;
import 'stop.dart';

const operatorConfigKey = 'SPECWRIGHT_REVIEW_CONFIG';
const agyExecutableKey = 'review.routes.agy.executable';
const _maxConfigBytes = 64 * 1024;
final plainConfigName = RegExp(r'^[A-Za-z0-9_-]+$');
final _customRouteName = RegExp(r'^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$');
final _windowsDrivePath = RegExp(r'^[a-zA-Z]:[\\/]');

typedef _CheckedPath = ({String named, String? resolved});

Never _bad(String setting, String reason) =>
    throw ReviewStop('bad_settings', '$setting $reason');

/// Review workspaces cannot supply the files or executable paths that grant
/// a reviewer its local execution authority.
class ReviewerPaths {
  ReviewerPaths(Iterable<String> workspaces)
    : _roots = {
        for (final root in workspaces) ...[
          p.normalize(p.absolute(root)),
          p.normalize(Directory(root).resolveSymbolicLinksSync()),
        ],
      };

  final Set<String> _roots;

  ReviewerPaths._(this._roots);

  ReviewerPaths withWorkspace(String root) => ReviewerPaths._({
    ..._roots,
    ...ReviewerPaths([root])._roots,
  });

  String check(String path, String key) {
    final checked = _check(path, key);
    return checked.resolved ?? checked.named;
  }

  _CheckedPath _check(String path, String key) {
    if (!p.isAbsolute(path) ||
        (Platform.isWindows && !_windowsDrivePath.hasMatch(path)) ||
        path.contains('\u0000') ||
        p.split(path).contains('..')) {
      _bad(key, 'must use an absolute local path without parent traversal');
    }
    final named = p.normalize(path);
    _checkLocation(named, key);
    if (FileSystemEntity.typeSync(path, followLinks: false) ==
        FileSystemEntityType.notFound) {
      return (named: named, resolved: null);
    }
    final String resolved;
    try {
      resolved = p.normalize(File(path).resolveSymbolicLinksSync());
    } on FileSystemException {
      _bad(key, 'cannot be resolved');
    }
    if (resolved != named) _checkLocation(resolved, key);
    return (named: named, resolved: resolved);
  }

  void _checkLocation(String path, String key) {
    if (Platform.isWindows && !_windowsDrivePath.hasMatch(path)) {
      _bad(key, 'must not use a Windows network or device path');
    }
    if (_roots.any((root) => p.equals(root, path) || p.isWithin(root, path))) {
      _bad(key, 'must be outside the reviewed workspaces');
    }
  }

  _CheckedPath _checkExecutable(String path, String key) {
    final checked = _check(path, key);
    final resolved = checked.resolved;
    if (Platform.isWindows &&
        (_batch(checked.named) || (resolved != null && _batch(resolved)))) {
      _bad(key, 'must not use a Windows batch file');
    }
    return checked;
  }

  /// Returns null for a missing file; the caller decides whether it is optional.
  String? read(String path, String key) {
    final checked = check(path, key);
    try {
      final bytes = readRegularFile(checked, limit: _maxConfigBytes + 1);
      if (bytes == null) return null;
      if (bytes.length > _maxConfigBytes) _bad(key, 'exceeds 64 KiB');
      return utf8.decode(bytes).replaceAll('\r\n', '\n').replaceAll('\r', '\n');
    } on FileSystemException {
      _bad(key, 'cannot be read');
    } on NotRegularFile {
      _bad(key, 'must be a regular file');
    } on FormatException {
      _bad(key, 'must be UTF-8');
    }
  }
}

class OperatorRoute {
  OperatorRoute(List<String> command, this.output)
    : command = List.unmodifiable(command);

  final List<String> command;
  final String output;
}

class OperatorReviewConfig {
  const OperatorReviewConfig._({
    this.routes = const {},
    this.codexUserConfig = false,
    this.codexProfile,
    this._agy,
    this.path,
  });

  static const empty = OperatorReviewConfig._();
  final Map<String, OperatorRoute> routes;
  final bool codexUserConfig;
  final String? codexProfile;
  final String? path;
  final _CheckedPath? _agy;

  bool get agyApproved => _agy != null;

  /// The approved target pinned when the operator file was read, if installed.
  String? get agyExecutable => _agy?.resolved;

  static OperatorReviewConfig read(
    String path,
    ReviewerPaths paths,
    Iterable<String> reserved,
  ) {
    final text = paths.read(path, operatorConfigKey);
    if (text == null) _bad(operatorConfigKey, 'does not name a file');
    final Map<String, Object?> root;
    try {
      root = loadSettings(text);
    } on SettingsStop catch (e) {
      _bad(operatorConfigKey, e.message);
    }
    _only(root, '', const {'review'});
    final review = root.containsKey('review')
        ? _mapping(root['review'], 'review')
        : const <Object?, Object?>{};
    _only(review, 'review.', const {'routes'});
    final rawRoutes = review.containsKey('routes')
        ? _mapping(review['routes'], 'review.routes')
        : const <Object?, Object?>{};
    final routes = <String, OperatorRoute>{};
    var codexUserConfig = false;
    String? codexProfile;
    _CheckedPath? agy;
    for (final MapEntry(key: name, :value) in rawRoutes.entries) {
      final key = 'review.routes.$name';
      if (name == 'codex') {
        final fields = _mapping(value, key);
        _only(fields, '$key.', const {'user_config', 'profile'});
        if (fields.containsKey('user_config')) {
          final enabled = fields['user_config'];
          if (enabled is! bool) _bad('$key.user_config', 'must be a boolean');
          codexUserConfig = enabled;
        }
        if (fields.containsKey('profile')) {
          final profile = fields['profile'];
          if (profile is! String || !plainConfigName.hasMatch(profile)) {
            _bad('$key.profile', 'must be a plain name');
          }
          if (!codexUserConfig) {
            _bad('$key.profile', 'requires user_config: true');
          }
          codexProfile = profile;
        }
        continue;
      }
      if (name == 'agy') {
        final fields = _mapping(value, key);
        _only(fields, '$key.', const {'executable'});
        if (fields.containsKey('executable')) {
          final executable = fields['executable'];
          if (executable is! String || executable.isEmpty) {
            _bad(agyExecutableKey, 'must name an absolute local executable');
          }
          agy = paths._checkExecutable(executable, agyExecutableKey);
        }
        continue;
      }
      if (name is! String ||
          !_customRouteName.hasMatch(name) ||
          reserved.contains(name)) {
        _bad(key, 'is not a custom route name');
      }
      final fields = _mapping(value, key);
      _only(fields, '$key.', const {'command', 'output'});
      final command = fields['command'];
      if (command is! List ||
          command.isEmpty ||
          command.any((arg) => arg is! String || arg.contains('\u0000'))) {
        _bad('$key.command', 'must be a non-empty list of strings without NUL');
      }
      final output = fields['output'];
      if (output != 'text' && output != 'json') {
        _bad('$key.output', 'must be text or json');
      }
      routes[name] = OperatorRoute(command.cast<String>(), output as String);
    }
    final config = OperatorReviewConfig._(
      routes: Map.unmodifiable(routes),
      codexUserConfig: codexUserConfig,
      codexProfile: codexProfile,
      agy: agy,
      path: path,
    );
    config._checkOtherPaths(paths);
    return config;
  }

  void checkPaths(ReviewerPaths paths) {
    // A materialized tip adds a root, not authority to replace the pinned path.
    if (_agy case final approved?) {
      paths._checkLocation(approved.named, agyExecutableKey);
      final resolved = approved.resolved;
      if (resolved != null && resolved != approved.named) {
        paths._checkLocation(resolved, agyExecutableKey);
      }
    }
    _checkOtherPaths(paths);
  }

  void _checkOtherPaths(ReviewerPaths paths) {
    if (path case final value?) paths.check(value, operatorConfigKey);
    for (final MapEntry(key: name, value: route) in routes.entries) {
      final key = 'review.routes.$name.command';
      paths._checkExecutable(route.command.first, key);
      for (final arg in route.command.skip(1)) {
        _checkArgumentPath(paths, arg, key);
        final eq = arg.indexOf('=');
        if (eq >= 0) {
          _checkArgumentPath(paths, arg.substring(eq + 1), key);
        }
      }
    }
  }
}

void _checkArgumentPath(ReviewerPaths paths, String value, String key) {
  if (!p.isAbsolute(value)) return;
  if (Platform.isWindows && p.rootPrefix(value).length == 1) {
    // `/quiet` may be a switch, but `/repo/script.py` may be an operand.
    // Check where it would resolve on the child cwd's drive, without
    // changing the argument passed to the child.
    final childDrive = p.rootPrefix(Directory.systemTemp.absolute.path);
    paths.check('$childDrive${value.substring(1)}', key);
  } else {
    paths.check(value, key);
  }
}

bool _batch(String path) => switch (p.extension(path).toLowerCase()) {
  '.bat' || '.cmd' => true,
  _ => false,
};

Map<Object?, Object?> _mapping(Object? value, String key) {
  if (value is! Map) _bad(key, 'must be a mapping');
  return value.cast<Object?, Object?>();
}

void _only(Map<Object?, Object?> fields, String prefix, Set<String> accepted) {
  for (final key in fields.keys) {
    if (!accepted.contains(key)) {
      _bad('$prefix$key', 'is not an operator setting');
    }
  }
}
