import 'dart:convert';
import 'dart:io';

import 'package:path/path.dart' as p;

import '../entry/regular_file.dart' show NotRegularFile, readRegularFile;
import '../settings/rules.dart' show SettingsStop, loadSettings;
import 'stop.dart';

const operatorConfigKey = 'SPECWRIGHT_REVIEW_CONFIG';
const _maxConfigBytes = 64 * 1024;
final plainConfigName = RegExp(r'^[A-Za-z0-9_-]+$');
final _customRouteName = RegExp(r'^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$');
final _windowsDrivePath = RegExp(r'^[a-zA-Z]:[\\/]');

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
    if (!p.isAbsolute(path) ||
        (Platform.isWindows && !_windowsDrivePath.hasMatch(path)) ||
        path.contains('\u0000') ||
        p.split(path).contains('..')) {
      _bad(key, 'must use an absolute local path without parent traversal');
    }
    void checkLocation(String candidate) {
      if (Platform.isWindows && !_windowsDrivePath.hasMatch(candidate)) {
        _bad(key, 'must not use a Windows network or device path');
      }
      if (_roots.any(
        (root) => p.equals(root, candidate) || p.isWithin(root, candidate),
      )) {
        _bad(key, 'must be outside the reviewed workspaces');
      }
    }

    final named = p.normalize(path);
    checkLocation(named);
    if (FileSystemEntity.typeSync(path, followLinks: false) ==
        FileSystemEntityType.notFound) {
      return named;
    }
    final String resolved;
    try {
      resolved = p.normalize(File(path).resolveSymbolicLinksSync());
    } on FileSystemException {
      _bad(key, 'cannot be resolved');
    }
    checkLocation(resolved);
    return resolved;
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
    this.path,
  });

  static const empty = OperatorReviewConfig._();
  final Map<String, OperatorRoute> routes;
  final bool codexUserConfig;
  final String? codexProfile;
  final String? path;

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
      path: path,
    );
    config.checkPaths(paths);
    return config;
  }

  void checkPaths(ReviewerPaths paths) {
    if (path case final value?) paths.check(value, operatorConfigKey);
    for (final MapEntry(key: name, value: route) in routes.entries) {
      final key = 'review.routes.$name.command';
      final executable = route.command.first;
      final resolved = paths.check(executable, key);
      if (Platform.isWindows && (_batch(executable) || _batch(resolved))) {
        _bad(key, 'must not use a Windows batch file');
      }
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
