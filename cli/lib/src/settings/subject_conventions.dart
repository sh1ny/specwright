import 'rules.dart' show SettingsStop, settingSection;

const defaultSubjectLimit = 72;

final _tokens = RegExp(r'\{[^{}]*\}|[{}]');
final _control = RegExp(r'[\x00-\x1f\x7f\x85\u2028\u2029]');

class SubjectConventions {
  const SubjectConventions._(
    this.limit,
    this.templatePrefix,
    this.explicitLimit,
  );

  static const legacy = SubjectConventions._(defaultSubjectLimit, null, false);

  factory SubjectConventions.fromSettings(Map<String, Object?> settings) {
    final commit = settingSection(settings, 'commit', 'commit');
    final format = commit['subject_format'];
    final limit = commit['subject_limit'];
    if (limit != null && (limit is! int || limit < 1)) {
      throw SettingsStop(
        'bad_setting',
        'commit.subject_limit: must be a positive integer',
        code: 2,
      );
    }
    String? prefix;
    if (format != null) {
      if (format is! String ||
          !format.endsWith('{summary}') ||
          format.startsWith(' ') ||
          _control.hasMatch(format)) {
        _badFormat();
      }
      prefix = format.substring(0, format.length - '{summary}'.length);
      if (_tokens
          .allMatches(prefix)
          .any((m) => !const {'{type}', '{change}'}.contains(m[0]))) {
        _badFormat();
      }
    }
    return SubjectConventions._(
      limit as int? ?? defaultSubjectLimit,
      prefix,
      limit != null,
    );
  }

  final int limit;
  final String? templatePrefix;
  final bool explicitLimit;

  String prefix(String type, String change) => templatePrefix!.replaceAllMapped(
    _tokens,
    (m) => m[0] == '{type}' ? type : change,
  );
}

Never _badFormat() => throw SettingsStop(
  'bad_setting',
  'commit.subject_format: use a single line ending in one {summary}, with optional {type} and {change}',
  code: 2,
);
