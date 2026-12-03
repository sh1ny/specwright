import 'dart:convert';
import 'dart:typed_data';

import 'stop.dart';

/// The return of a Git read that accepts a batch on stdin.
typedef GitBatchRead = Future<({bool ok, Uint8List stdout})> Function(
  List<String> args,
  List<int> input,
);

/// Reads small UTF-8 blobs at Git object expressions, never from disk.
/// Missing expressions are absent from the result. Unusable ones are null.
Future<Map<String, String?>> smallGitTexts(
  List<String> specs,
  int maxBytes,
  GitBatchRead read,
) async {
  if (specs.isEmpty) return const {};
  if (specs.any((spec) => spec.contains('\n') || spec.contains('\r'))) {
    throw VcsStop(
      'git_failed',
      'cannot batch-read a Git path containing a newline',
    );
  }
  final index = await read(['cat-file', '--batch-check'], _input(specs));
  if (!index.ok) throw _failed();
  final rows = utf8.decode(index.stdout, allowMalformed: true).split('\n');
  if (rows.length != specs.length + 1 || rows.last.isNotEmpty) throw _failed();
  final wanted = <String, (String, int)>{};
  final result = <String, String?>{};
  for (var i = 0; i < specs.length; i++) {
    if (rows[i] == '${specs[i]} missing') continue;
    final fields = rows[i].split(' ');
    if (fields.length != 3 || !_oid.hasMatch(fields[0])) throw _failed();
    final size = int.tryParse(fields[2]);
    if (size == null || size < 0) throw _failed();
    if (fields[1] != 'blob' || size > maxBytes) {
      result[specs[i]] = null;
    } else {
      wanted[specs[i]] = (fields[0], size);
    }
  }
  if (wanted.isEmpty) return result;
  final blobs = await read([
    'cat-file',
    '--batch',
  ], _input([for (final (sha, _) in wanted.values) sha]));
  if (!blobs.ok) throw _failed();
  final bytes = blobs.stdout;
  var offset = 0;
  for (final entry in wanted.entries) {
    final (sha, size) = entry.value;
    final newline = bytes.indexOf(10, offset);
    if (newline < 0 ||
        newline + size + 1 >= bytes.length ||
        ascii.decode(
              Uint8List.sublistView(bytes, offset, newline),
              allowInvalid: true,
            ) !=
            '$sha blob $size' ||
        bytes[newline + size + 1] != 10) {
      throw _failed();
    }
    offset = newline + size + 2;
    try {
      result[entry.key] = utf8.decode(
        Uint8List.sublistView(bytes, newline + 1, offset - 1),
      );
    } on FormatException {
      result[entry.key] = null;
    }
  }
  if (offset != bytes.length) throw _failed();
  return result;
}

final _oid = RegExp(r'^[0-9a-f]{40}(?:[0-9a-f]{24})?$');

List<int> _input(List<String> specs) => utf8.encode('${specs.join('\n')}\n');

VcsStop _failed() =>
    VcsStop('git_failed', 'could not read Git branch records', code: 3);
