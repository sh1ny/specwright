import 'rules.dart' show SettingsStop, settingSection;

const branchRecordFile = 'specwright-branch.txt';
const maxBranchRecordBytes = 512;

const _legacyPrefixes = <String, List<String>>{
  'feat': ['add', 'feat', 'feature', 'implement', 'introduce'],
  'bugfix': ['fix', 'bugfix', 'hotfix', 'patch', 'resolve'],
  'refactor': ['refactor', 'restructure', 'cleanup'],
  'docs': ['docs', 'doc', 'document'],
  'chore': ['chore', 'bump', 'deps', 'ci', 'build'],
};

final _keyword = RegExp(r'^[a-z0-9]+$');
final _name = RegExp(r'^[a-z0-9]+(?:-[a-z0-9]+)*$');
final _refChars = RegExp(r'[\x00-\x20\x7f~^:?*\[\\]');
final _invalidConfiguredPrefixChar = RegExp(r'[^A-Za-z0-9._/-]');
const _prefixCharacterRule =
    'use only ASCII letters, digits, dot (.), underscore (_), hyphen (-), '
    'and slash (/)';

bool isChangeName(String name) => _name.hasMatch(name);

bool _safePrefix(String prefix) =>
    prefix.isNotEmpty &&
    !prefix.startsWith('-') &&
    !prefix.contains('..') &&
    !prefix.contains('@{') &&
    !_refChars.hasMatch(prefix) &&
    prefix
        .split('/')
        .every(
          (part) =>
              part.isNotEmpty &&
              !part.startsWith('.') &&
              !part.endsWith('.lock'),
        );

/// The exact short branch name written by the workflow. No file is consulted
/// until its repository and ref have been selected by the caller.
String? parseBranchRecord(String text, String change) {
  if (!text.endsWith('\n')) return null;
  var name = text.substring(0, text.length - 1);
  if (name.endsWith('\r')) name = name.substring(0, name.length - 1);
  final slash = name.lastIndexOf('/');
  if (slash < 1 || name.substring(slash + 1) != change) return null;
  return _safePrefix(name.substring(0, slash)) ? name : null;
}

String _firstToken(String change) => change.split('-').first.toLowerCase();

String legacyChangeBranch(String change) {
  final token = _firstToken(change);
  for (final entry in _legacyPrefixes.entries) {
    if (entry.value.contains(token)) return '${entry.key}/$change';
  }
  return 'feat/$change';
}

class BranchConventions {
  const BranchConventions._(this.prefixes, this.defaultPrefix);

  static const legacy = BranchConventions._(_legacyPrefixes, 'feat');

  factory BranchConventions.fromSettings(Map<String, Object?> settings) {
    final branch = settingSection(settings, 'branch', 'branch');
    final raw = branch['prefixes'];
    final fallback = branch['default_prefix'];
    if (raw == null && fallback == null) return legacy;
    final entries = raw == null
        ? _legacyPrefixes
        : settingSection(branch, 'prefixes', 'branch.prefixes');
    final prefixes = <String, List<String>>{};
    final seen = <String>{};
    for (final e in entries.entries) {
      if (_invalidConfiguredPrefixChar.hasMatch(e.key)) {
        _bad('prefixes', _prefixCharacterRule);
      }
      final value = e.value;
      if (!_safePrefix(e.key) || e.key.length > 200) {
        _bad('prefixes', 'invalid Git branch prefix ${e.key}');
      }
      if (value is! List) {
        _bad('prefixes', '${e.key} must be a list of keywords');
      }
      final keys = <String>[];
      for (final token in value) {
        if (token is! String || !_keyword.hasMatch(token)) {
          _bad(
            'prefixes',
            '${e.key} must contain lowercase alphanumeric keywords',
          );
        }
        if (!seen.add(token)) {
          _bad('prefixes', 'keyword $token is assigned twice');
        }
        keys.add(token);
      }
      prefixes[e.key] = keys;
    }
    if (fallback is String && _invalidConfiguredPrefixChar.hasMatch(fallback)) {
      _bad('default_prefix', _prefixCharacterRule);
    }
    if (fallback is! String || !prefixes.containsKey(fallback)) {
      _bad('default_prefix', 'name a prefix in branch.prefixes');
    }
    return BranchConventions._(prefixes, fallback);
  }

  final Map<String, List<String>> prefixes;
  final String defaultPrefix;

  ({String branch, bool fallback}) select(String change) {
    final token = _firstToken(change);
    for (final entry in prefixes.entries) {
      if (entry.value.contains(token)) {
        return (branch: '${entry.key}/$change', fallback: false);
      }
    }
    return (branch: '$defaultPrefix/$change', fallback: true);
  }

  /// Update still recognizes all legacy paths, not just the derived branch.
  bool knownPrefix(String prefix) =>
      _legacyPrefixes.containsKey(prefix) || prefixes.containsKey(prefix);
}

Never _bad(String key, String why) =>
    throw SettingsStop('bad_setting', 'branch.$key: $why', code: 2);
