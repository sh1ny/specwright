/// Ask Git for the whole matching trailer line. An empty value is not the
/// same as an absent trailer: only the latter permits a legacy subject match.
String workflowTrailer(String key) =>
    '%(trailers:key=$key,separator=%x1f,unfold)';

/// The exact value of a single trailer, or null if absent, empty, or repeated.
String? singleWorkflowTrailer(String field) {
  final colon = field.indexOf(':');
  if (colon < 1 || field.contains('\x1f')) return null;
  final value = field.substring(colon + 1).trim();
  return value.isEmpty ? null : value;
}

const changeTrailer = 'Specwright-Change';
const groupTrailer = 'Specwright-Group';
const archiveTrailer = 'Specwright-Archive';
const mergeTrailer = 'Specwright-Merge';
