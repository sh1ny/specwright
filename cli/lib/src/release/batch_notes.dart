import 'dart:convert';
import 'dart:io';

import 'git.dart';
import 'stop.dart';

final gitOid = RegExp(r'^(?:[0-9a-f]{40}|[0-9a-f]{64})$');
const _maxBatchNotes = 1024 * 1024;
final _batchHeader = RegExp(
  r'^<!-- specwright-batch-main: ([0-9a-f]{40}|[0-9a-f]{64}) -->\n\n',
);

String batchNotesPath(String version) => 'release-notes/v$version.md';

String batchNotesText(String main, String body) =>
    '<!-- specwright-batch-main: $main -->\n\n$body';

typedef TreeEntry = ({String mode, String object});

/// Only a successful tree read can prove that an entry is absent. Looking up
/// `<commit>:<path>` directly cannot distinguish absence from a missing blob.
Future<Map<String, TreeEntry>> batchTreeEntries(
  ReleaseGit git,
  String commit,
  Iterable<String> paths,
) async {
  final args = ['ls-tree', '--full-tree', '-z', commit, '--'];
  for (final path in paths) {
    args.add(':(literal)$path');
  }
  final r = await git.run(args);
  if (r.exitCode != 0 || (r.stdout.isNotEmpty && r.stdout.last != 0)) {
    throw ReleaseStop(
      'git_failed',
      'cannot read ${paths.join(', ')} in $commit: ${trimmed(r.stderr)}',
      code: 3,
    );
  }
  final entries = <String, TreeEntry>{};
  for (final row in utf8.decode(r.stdout).split('\x00')) {
    if (row.isEmpty) continue;
    final tab = row.indexOf('\t');
    final header = tab < 0
        ? const <String>[]
        : row.substring(0, tab).split(' ');
    if (header.length != 3 || !gitOid.hasMatch(header[2])) {
      throw ReleaseStop(
        'git_failed',
        'invalid git tree entry in $commit',
        code: 3,
      );
    }
    entries[row.substring(tab + 1)] = (mode: header[0], object: header[2]);
  }
  return entries;
}

bool regularBlob(TreeEntry? entry) => switch (entry?.mode) {
  '100644' || '100755' => true,
  _ => false,
};

typedef BatchNotes = ({String main, String body});

/// Reads one bounded notes document at a pinned commit. A null result means
/// the path is absent, not that an existing notes object was unreadable.
Future<BatchNotes?> readBatchNotes(
  ReleaseGit git,
  String commit,
  String version,
) async {
  final path = batchNotesPath(version);
  final entry = (await batchTreeEntries(git, commit, [path]))[path];
  if (entry == null) return null;
  Never bad(String why) => throw ReleaseStop(
    'invalid_batch_notes',
    'invalid $path at $commit: $why',
  );
  if (!regularBlob(entry)) bad('not a regular file');
  final size = await git.run(['cat-file', '-s', entry.object]);
  final bytes = int.tryParse(trimmed(size.stdout));
  if (size.exitCode != 0 || bytes == null) bad('cannot read the notes blob');
  _checkNotesSize(bytes, bad);
  final read = await git.run(['cat-file', 'blob', entry.object]);
  if (read.exitCode != 0 || read.stdout.length != bytes) {
    bad('cannot read the notes blob');
  }
  return _parseBatchNotes(read.stdout, bad);
}

/// Read a caller-owned draft once, without following a symlink or draining
/// more than the size limit. Only draft intake accepts CRLF line endings.
Future<BatchNotes> readBatchDraft(String path) async {
  Never bad(String why) =>
      throw ReleaseStop('invalid_batch_notes', 'invalid draft $path: $why');
  try {
    if (await FileSystemEntity.type(path, followLinks: false) !=
        FileSystemEntityType.file) {
      bad('expected a readable regular file');
    }
    final file = await File(path).open();
    final List<int> input;
    try {
      final size = await file.length();
      _checkNotesSize(size, bad);
      input = await file.read(size + 1);
      if (input.length != size) bad('file size changed while reading');
    } finally {
      await file.close();
    }
    return _parseBatchNotes(input, bad, normalizeCrLf: true);
  } on FileSystemException catch (error) {
    bad(error.osError?.message ?? error.message);
  }
}

/// Do not offer a generated draft that the import path cannot accept.
void validateBatchPreview(List<int> input, String tag) {
  Never bad(String why) => throw ReleaseStop(
    'invalid_batch_notes',
    'invalid generated draft for $tag: $why',
  );
  _checkNotesSize(input.length, bad);
  _parseBatchNotes(input, bad);
}

void _checkNotesSize(int size, Never Function(String) bad) {
  if (size < 1 || size > _maxBatchNotes) bad('expected 1 byte to 1 MiB');
}

BatchNotes _parseBatchNotes(
  List<int> input,
  Never Function(String) bad, {
  bool normalizeCrLf = false,
}) {
  if (input.first != 0x3c) {
    bad('expected the preparation comment at the start of the file');
  }
  final String text;
  try {
    final decoded = utf8.decode(input);
    text = normalizeCrLf ? decoded.replaceAll('\r\n', '\n') : decoded;
  } on FormatException {
    bad('not UTF-8');
  }
  if (text.contains('\x00')) bad('contains a NUL');
  final header = _batchHeader.firstMatch(text);
  if (header == null) {
    bad('expected the preparation comment followed by a blank line');
  }
  final body = text.substring(header.end);
  if (body.trim().isEmpty || !body.endsWith('\n') || body.endsWith('\n\n')) {
    bad('expected changelog text ending in one LF');
  }
  return (main: header.group(1)!, body: body);
}
