import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import '../fs/link.dart';
import '../options.dart';
import '../process/launch.dart' show launch;
import '../settings/branch_conventions.dart' show isChangeName;
import '../settings/rules.dart'
    show SettingsStop, loadSettings, readSettingsText;
import '../settings/subject_conventions.dart';
import '../vcs/workflow_trailers.dart';
import 'context.dart';

const _legacyPrefixError =
    "fit-subject.sh: line 1 is not '<type>(<scope>): task X.Y <task "
    "text>' or '<type>(<scope>): group N <group heading>': ";

/// Entry point of `sw commit fit-subject`: [fitSubject] with an unexpected
/// exception turned into one stderr line and exit 2.
Future<int> runFitSubject(List<String> args, CommitContext ctx) async {
  try {
    return await fitSubject(args, ctx);
  } on SettingsStop catch (e) {
    return _fail(ctx, 'fit-subject.sh: ${e.message}', e.code);
  } on FormatException catch (e) {
    return _fail(ctx, 'fit-subject.sh: ${e.message}', 2);
  } on Object catch (e) {
    final text = '$e'.replaceAll(RegExp(r'\s+'), ' ');
    return _fail(ctx, 'fit-subject.sh: unexpected failure: $text', 2);
  }
}

/// fit-subject rewrites the message file only through a sibling temporary file
/// and a rename, and leaves it untouched on every non-zero exit.
///
/// With no settings, keeps the legacy task and group subject contract. An
/// explicit kind also supports the configured template and evidence trailers.
/// Fitting works on bytes to retain original line endings and invalid UTF-8.
/// Exit 0 fitted or unchanged, 1 no word fits, 2 invalid input or settings.
Future<int> fitSubject(List<String> args, CommitContext ctx) async {
  final explicit = args.any(
    (arg) => arg == '--kind' || arg.startsWith('--kind='),
  );
  final options = explicit
      ? parseOptions(
          args,
          values: ['kind', 'trailer-line'],
          usage: (message) => throw FormatException(message),
        )
      : null;
  final kind = options?.option('kind');
  if (options != null &&
      (options.rest.length != 1 ||
          !const {
            'task',
            'group',
            'other',
            'archive',
            'merge',
          }.contains(kind))) {
    throw const FormatException(
      'use --kind task|group|other|archive|merge with one message file',
    );
  }
  final files = options?.rest ?? args;
  final arg = files.isEmpty ? '' : files.first;
  final file = arg.isEmpty ? null : File(arg);
  if (file == null || !file.existsSync()) {
    return _fail(ctx, "fit-subject.sh: no message file: '$arg'", 2);
  }
  final project = ctx.project;
  final settings = project == null
      ? SubjectConventions.legacy
      : SubjectConventions.fromSettings(
          loadSettings(readSettingsText([project])),
        );
  final limit = settings.limit;

  final content = await file.readAsBytes();
  var nl = content.indexOf(0x0a);
  final hasNewline = nl >= 0;
  if (!hasNewline) nl = content.length;
  var lineEnd = nl;
  var cr = false;
  if (lineEnd > 0 && content[lineEnd - 1] == 0x0d) {
    cr = true;
    lineEnd--;
  }
  final original = Uint8List.sublistView(content, 0, lineEnd);
  var line = original;
  final isTask = kind == null || kind == 'task' || kind == 'group';
  final int prefixLength;
  var evidence = const <String>[];
  if (kind != null && settings.templatePrefix != null) {
    final seed = _messageSeed(line, kind);
    final rendered = utf8.encode(settings.prefix(seed.type, seed.change));
    prefixLength = rendered.length;
    line = Uint8List.fromList([
      ...rendered,
      if (kind == 'merge')
        ...utf8.encode('merge change')
      else
        ...Uint8List.sublistView(line, seed.summary),
    ]);
    evidence = [
      '$changeTrailer: ${seed.change}',
      if (kind == 'task') 'Specwright-Task: ${seed.id}',
      if (kind == 'group') '$groupTrailer: ${seed.id}',
      if (kind == 'archive') '$archiveTrailer: ${seed.change}',
      if (kind == 'merge') '$mergeTrailer: ${seed.change}',
    ];
  } else if (isTask) {
    final legacyPrefix = _prefixLength(line);
    if (legacyPrefix == null) {
      return _failBytes(ctx, [
        ...utf8.encode(_legacyPrefixError),
        ...line,
        0x0a,
      ], 2);
    }
    prefixLength = legacyPrefix;
  } else if (settings.explicitLimit) {
    prefixLength = _messageSeed(line, kind).summary;
  } else {
    ctx.writeOut([...line, 0x0a]);
    return 0;
  }

  final fitted = _fit(line, prefixLength, limit);
  if (fitted == null) {
    return _failBytes(ctx, [
      ...utf8.encode(
        'fit-subject.sh: no word of the ${isTask ? 'task or group text' : 'summary'} fits in $limit characters: ',
      ),
      ...line,
      0x0a,
    ], 1);
  }

  if (kind == 'archive' &&
      evidence.isEmpty &&
      fitted.length < original.length) {
    final seed = _messageSeed(original, 'archive');
    evidence = ['$archiveTrailer: ${seed.change}'];
  }
  if (!identical(line, original) || fitted.length != original.length) {
    final trailerLine = options?.option('trailer-line');
    if (evidence.isNotEmpty && trailerLine == null && nl + 1 < content.length) {
      final parsed = await launch(
        ['git', 'interpret-trailers', '--parse'],
        cwd: Directory.current.path,
        input: content,
      );
      if (parsed.exitCode != 0) {
        return _fail(
          ctx,
          'fit-subject.sh: could not read existing Git trailers',
          2,
        );
      }
      if (parsed.stdout.isNotEmpty) {
        return _fail(
          ctx,
          'fit-subject.sh: pass --trailer-line to preserve existing Git trailers',
          2,
        );
      }
    }
    final tail = evidence.isEmpty
        ? Uint8List.sublistView(content, lineEnd)
        : _markedTail(content, lineEnd, nl, cr, trailerLine, evidence);
    final tmpPath = '$arg.fit.$pid';
    final tmp = File(tmpPath);
    try {
      final out = BytesBuilder(copy: false)
        ..add(fitted)
        ..add(tail);
      await tmp.writeAsBytes(out.takeBytes(), flush: true);
      // `File.rename` takes a decoded String, which loses a name's bytes that
      // are not UTF-8 (POSIX). The replacing rename of `fs/link.dart` takes
      // them exactly, as the script's own `mv -f` did.
      replaceFile(tmpPath, arg);
    } on Object {
      try {
        if (tmp.existsSync()) await tmp.delete();
      } on Object {
        // A directory or a locked file in the way: nothing more to remove.
      }
      return _fail(ctx, 'fit-subject.sh: could not rewrite $arg', 2);
    }
  }
  ctx.writeOut([...fitted, 0x0a]);
  return 0;
}

final _typedPrefix = RegExp(r'^([A-Za-z][A-Za-z0-9-]*)\(([a-z0-9-]+)\): ');

({String type, String change, int summary, String? id}) _messageSeed(
  Uint8List line,
  String kind,
) {
  final text = String.fromCharCodes(line);
  if (kind == 'merge' && text.startsWith('merge: ')) {
    final change = text.substring(7);
    if (isChangeName(change)) {
      return (type: 'merge', change: change, summary: 7, id: null);
    }
  } else {
    final m = _typedPrefix.matchAsPrefix(text);
    if (m != null && isChangeName(m[2]!)) {
      final ident = switch (kind) {
        'task' => _taskId.matchAsPrefix(text, m.end),
        'group' => _groupId.matchAsPrefix(text, m.end),
        _ => null,
      };
      final start = ident?.end ?? m.end;
      if (start < line.length &&
          (kind != 'archive' || text.substring(start) == 'archive change') &&
          ((kind != 'task' && kind != 'group') || ident != null)) {
        return (type: m[1]!, change: m[2]!, summary: start, id: ident?[1]);
      }
    }
  }
  throw FormatException('line 1 is not a $kind change subject');
}

final _taskId = RegExp(r'task ([0-9]+\.[0-9]+) ');
final _groupId = RegExp(r'group ([0-9]+) ');

Uint8List _markedTail(
  Uint8List content,
  int lineEnd,
  int nl,
  bool cr,
  String? trailerLine,
  List<String> evidence,
) {
  final newline = cr ? '\r\n' : '\n';
  var insert = content.length;
  var separator = '';
  if (trailerLine != null) {
    final number = int.tryParse(trailerLine);
    if (number == null || number < 3) {
      throw const FormatException(
        '--trailer-line must name the start of an existing final trailer block',
      );
    }
    insert = nl + 1;
    var before = 0;
    for (var line = 2; line < number && insert < content.length; line++) {
      before = insert;
      final following = content.indexOf(0x0a, insert);
      insert = following < 0 ? content.length : following + 1;
    }
    if (insert >= content.length ||
        (insert - before != 1 &&
            !(insert - before == 2 && content[before] == 0x0d))) {
      throw const FormatException(
        '--trailer-line must follow a blank line and precede the existing trailers',
      );
    }
  } else if (nl == content.length || content.last != 0x0a) {
    separator = '$newline$newline';
  } else {
    final previous = content.length - (cr ? 3 : 2);
    if (previous < 0 || content[previous] != 0x0a) separator = newline;
  }
  final tailStart = nl == content.length ? nl : lineEnd;
  return (BytesBuilder(copy: false)
        ..add(Uint8List.sublistView(content, tailStart, insert))
        ..add(utf8.encode('$separator${evidence.join(newline)}$newline'))
        ..add(Uint8List.sublistView(content, insert)))
      .takeBytes();
}

/// Length of the `<word>: task X.Y ` or `<word>: group N ` prefix of [line]
/// (matched on bytes, ASCII digits only), or null.
int? _prefixLength(List<int> line) {
  final text = String.fromCharCodes(line);
  final m = _taskPrefix.matchAsPrefix(text) ?? _groupPrefix.matchAsPrefix(text);
  return m?.end;
}

final RegExp _taskPrefix = RegExp(r'[^ ]+: task [0-9]+\.[0-9]+ ');
final RegExp _groupPrefix = RegExp(r'[^ ]+: group [0-9]+ ');

/// Counts UTF-8 characters as bytes outside 0x80-0xBF, preserving the
/// legacy behavior for malformed bytes as well. Scan at most one word past
/// the budget, remembering the previous complete word.
Uint8List? _fit(Uint8List line, int prefix, int limit) {
  var chars = 0;
  var lastNonSpace = -1;
  var cut = 0;
  for (var i = 0; i < line.length; i++) {
    final b = line[i];
    if (b == 0x20) {
      if (lastNonSpace >= prefix) cut = lastNonSpace + 1;
    } else {
      lastNonSpace = i;
    }
    if ((b < 0x80 || b > 0xbf) && ++chars > limit) {
      return cut == 0 ? null : Uint8List.sublistView(line, 0, cut);
    }
  }
  return line;
}

int _fail(CommitContext ctx, String message, int code) =>
    _failBytes(ctx, [...utf8.encode(message), 0x0a], code);

int _failBytes(CommitContext ctx, List<int> message, int code) {
  ctx.writeErr(message);
  return code;
}
