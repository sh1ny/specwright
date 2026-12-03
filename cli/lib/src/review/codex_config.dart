import 'dart:convert';

import 'package:path/path.dart' as p;
import 'package:toml/toml.dart';

import 'operator_config.dart';
import 'stop.dart';

const _providerFields = {
  'name',
  'base_url',
  'env_key',
  'wire_api',
  'requires_openai_auth',
  'env_http_headers',
};
final _envName = RegExp(r'^[A-Za-z_][A-Za-z0-9_]*$');

Never _bad(String setting, String reason) =>
    throw ReviewStop('bad_settings', '$setting $reason');

String? codexConfigHome(Map<String, String> env, {required bool windows}) {
  final codex = env['CODEX_HOME'];
  if (codex != null && codex.isNotEmpty) return codex;
  var home = windows ? env['USERPROFILE'] : env['HOME'];
  if (home == null || home.isEmpty) {
    home = windows ? env['HOME'] : env['USERPROFILE'];
  }
  if (windows &&
      (home == null || home.isEmpty) &&
      (env['HOMEDRIVE']?.isNotEmpty ?? false) &&
      (env['HOMEPATH']?.isNotEmpty ?? false)) {
    home = '${env['HOMEDRIVE']}${env['HOMEPATH']}';
  }
  return home == null || home.isEmpty ? null : p.join(home, '.codex');
}

String? codexWindowsSandbox(Map<String, Object?> config) {
  final table = config['windows'];
  final value = table is Map ? table['sandbox'] : null;
  return value is String && RegExp(r'^[a-z][a-z0-9-]*$').hasMatch(value)
      ? value
      : null;
}

/// The selected provider data, not a way to load ambient Codex automation.
/// Do not add a credential value or executable credential source to argv.
class CodexReviewConfig {
  const CodexReviewConfig._(
    this.model,
    this.thinking,
    this.windowsSandbox,
    this.providerArgs,
  );

  final String? model;
  final String? thinking;
  final String? windowsSandbox;
  final List<String> providerArgs;

  static CodexReviewConfig read(
    ReviewerPaths paths,
    Map<String, String> env, {
    required bool windows,
    String? profile,
  }) {
    final home = codexConfigHome(env, windows: windows);
    if (home == null) _bad('Codex config.toml', 'cannot locate the user home');
    final baseText = paths.read(
      p.join(home, 'config.toml'),
      'Codex config.toml',
    );
    if (baseText == null) _bad('Codex config.toml', 'was not found');
    final base = _toml(baseText, 'Codex config.toml');
    Map<String, Object?> overlay = const {};
    if (profile != null) {
      final name = '$profile.config.toml';
      final text = paths.read(p.join(home, name), 'Codex $name');
      if (text != null) {
        overlay = _toml(text, 'Codex $name');
      } else {
        final profiles = base['profiles'];
        final legacy = profiles is Map ? profiles[profile] : null;
        if (legacy is! Map) _bad('Codex profile $profile', 'was not found');
        overlay = legacy.cast<String, Object?>();
      }
    }

    String? setting(String name) {
      final value = overlay.containsKey(name) ? overlay[name] : base[name];
      if (value == null) return null;
      if (value is! String || value.isEmpty || value.contains('\u0000')) {
        _bad('Codex $name', 'must be a non-empty string');
      }
      return value;
    }

    final provider = setting('model_provider');
    final args = <String>[];
    if (provider != null) {
      if (!plainConfigName.hasMatch(provider)) {
        _bad('Codex model_provider', 'must be a plain name');
      }
      args.addAll(['-c', 'model_provider=${jsonEncode(provider)}']);
      final prefix = 'model_providers.$provider';
      final fields = {
        ..._provider(base, provider, prefix),
        ..._provider(overlay, provider, prefix),
      };
      for (final MapEntry(:key, :value) in fields.entries) {
        final path = '$prefix.$key';
        if (!_providerFields.contains(key)) {
          _bad('Codex $path', 'is not supported for reviewer config reuse');
        }
        args.addAll(['-c', '$path=${_providerValue(key, value, path)}']);
      }
    }
    return CodexReviewConfig._(
      setting('model'),
      setting('model_reasoning_effort'),
      windows ? codexWindowsSandbox(base) : null,
      args,
    );
  }
}

Map<String, Object?> _toml(String text, String key) {
  try {
    return TomlDocument.parse(text).toMap().cast<String, Object?>();
  } on Exception {
    _bad(key, 'is not valid TOML');
  }
}

Map<String, Object?> _provider(
  Map<String, Object?> config,
  String id,
  String key,
) {
  final providers = config['model_providers'];
  if (providers == null) return const {};
  if (providers is! Map) _bad('Codex model_providers', 'must be a table');
  final provider = providers[id];
  if (provider == null) return const {};
  if (provider is! Map) _bad('Codex $key', 'must be a table');
  return provider.cast<String, Object?>();
}

String _providerValue(String key, Object? value, String path) {
  if (key == 'requires_openai_auth') {
    if (value is! bool) _bad('Codex $path', 'must be a boolean');
    return value.toString();
  }
  if (key == 'env_http_headers') {
    if (value is! Map ||
        value.values.any(
          (name) => name is! String || !_envName.hasMatch(name),
        )) {
      _bad(
        'Codex $path',
        'must map header names to environment variable names',
      );
    }
    return '{${value.entries.map((e) => '${jsonEncode(e.key)} = ${jsonEncode(e.value)}').join(', ')}}';
  }
  if (value is! String || value.isEmpty || value.contains('\u0000')) {
    _bad('Codex $path', 'must be a non-empty string');
  }
  if (key == 'env_key' && !_envName.hasMatch(value)) {
    _bad('Codex $path', 'must be an environment variable name');
  }
  if (key == 'base_url') {
    final uri = Uri.tryParse(value);
    if (uri == null ||
        (uri.scheme != 'http' && uri.scheme != 'https') ||
        uri.host.isEmpty ||
        uri.authority.contains('@') ||
        uri.hasQuery ||
        uri.hasFragment) {
      _bad(
        'Codex $path',
        'must be an HTTP(S) URL without userinfo, query or fragment',
      );
    }
    if (uri.scheme == 'http' &&
        !const {'127.0.0.1', '::1', 'localhost'}.contains(uri.host)) {
      _bad('Codex $path', 'must use HTTPS outside loopback');
    }
  }
  return jsonEncode(value);
}
