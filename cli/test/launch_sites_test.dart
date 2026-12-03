// The launch-site allowlist (D7 of native-cli-internal-calls).
//
// A scan over `lib/src` lists every call that starts a process and every
// caller of the process runners, and fails on:
//   * a launch site missing from [launchAllowlist] (or a count that moved);
//   * a `Process.start` / `Process.run` inside a function that is not a listed
//     runner (the runner list is closed);
//   * a self-launch other than the `__exec` process helper, the `pr reviewers`
//     evaluator under `PrContext.bounded`, or the Linux updater's private
//     executable copy from `/proc/self/exe` into its stage. The process and
//     evaluator heads must stay literal; the copy has its own shape check.
//     `selfReferences` lists reads of the running path that start nothing;
//   * a binary check (`sw update` placing a download) that runs anything but
//     `version --json`;
//   * a shipped script name (`as.sh`, `vcs.sh`, ..., or any `.py`) in a launch's
//     arguments, or written anywhere under `lib/src` outside a listed
//     printed-command, message or label site;
//   * a shell as a launch command: a literal `bash` or `sh` (with or without
//     `.exe`), bare or at the end of a path (`/bin/bash`, `/bin/sh`, a Git Bash
//     path), inside a launch call other than the configured release validator;
//   * a shell named by absolute path anywhere under `lib/src`. The Windows
//     `bash -c` stdin transport (C9) names bash bare but starts nothing itself.
//
// Registering a new launch (constraints C1 and C2): add the file and runner
// symbol to `calls` in [launchAllowlist] with its count and one of the kinds
// (external tool, process helper, reviewer evaluator, executable copy helper
// or binary check). `Process.start` / `Process.run` also name their enclosing
// `function`. A launch of `sw` itself is never added for a script or Python.
// A shipped script name written in a message, printed command or label is
// added to `scriptNames` with its reason and count. The scanner is pure; the
// negative fixtures below run it on in-memory sources.
import 'dart:io';

import 'package:test/test.dart';

/// What a launch site is for.
enum LaunchKind {
  externalTool('external tool'),
  processHelper('process helper'),
  reviewerEvaluator('reviewer evaluator'),
  executableCopyHelper('executable copy helper'),
  binaryCheck('binary check');

  const LaunchKind(this.label);
  final String label;
}

/// One runner symbol in one file: how many calls, of what kind.
class Call {
  const Call(
    this.count,
    this.kind, {
    this.function,
    this.labels = const {},
    this.binaryArgs,
    this.validationShell = false,
  });
  final int count;
  final LaunchKind kind;

  /// For a binary check: the literal arguments after the executable, and the
  /// only ones the launch may pass (`version --json` for `sw update`).
  final List<String>? binaryArgs;

  /// An enclosing function required by a runner or a site-specific permit.
  final String? function;

  /// Script names a call's arguments may hold as a label (the `$0` of the
  /// fence prelude), not as a launched script.
  final Set<String> labels;

  /// The release validator may pass the project's `pr.validate` to `sh -c`.
  final bool validationShell;
}

/// A permitted self-launch list: the literal head after the executable, and
/// the text that must stand right before the `[` of the list.
class SelfLaunch {
  const SelfLaunch(this.count, this.head, this.before, this.kind);
  final int count;
  final List<String> head;
  final String before;
  final LaunchKind kind;
}

/// A permitted read of the running executable's path that starts nothing: how
/// many times, and the text that must stand right before it (`??`, a default
/// for a parameter). It must end an argument (`)` follows), so it is never an
/// element of a list that could be launched.
class SelfReference {
  const SelfReference(this.count, this.before);
  final int count;
  final String before;
}

/// A listed non-launch site for a script name: how many times, and why.
class ScriptSite {
  const ScriptSite(this.count, this.reason);
  final int count;
  final String reason;
}

class Allowlist {
  const Allowlist({
    required this.calls,
    required this.selfLaunches,
    required this.scriptNames,
    this.selfReferences = const {},
    this.callerShellSites = const {},
  });

  /// file -> why it may name a shell: a site that runs a shell only because a
  /// caller asked for one (the Windows `bash -c` stdin transport, C9). It may
  /// name a shell bare; no file names one by absolute path.
  final Map<String, String> callerShellSites;

  /// file -> permitted read of the running executable that launches nothing.
  final Map<String, SelfReference> selfReferences;

  /// file -> runner symbol -> call.
  final Map<String, Map<String, Call>> calls;

  /// file -> permitted self-launch.
  final Map<String, SelfLaunch> selfLaunches;

  /// file -> script name -> listed site.
  final Map<String, Map<String, ScriptSite>> scriptNames;
}

// ---------------------------------------------------------------------------
// The scanner: a pure function over path -> source and the allowlist.
// ---------------------------------------------------------------------------

/// The source with comments blanked ([code]: strings intact, so literals can
/// be read) and with string contents blanked as well ([skeleton]: only the
/// structure is left, so brackets and calls cannot be fooled by text). Both
/// keep the offsets of the original.
class _Stripped {
  _Stripped(this.code, this.skeleton);
  final String code;
  final String skeleton;
}

bool _isIdent(String c) => RegExp(r'[A-Za-z0-9_$]').hasMatch(c);

_Stripped _strip(String s) {
  final code = StringBuffer();
  final skel = StringBuffer();
  final n = s.length;
  // A string being read: its quote, whether it is triple-quoted and raw.
  String? quote;
  var triple = false;
  var raw = false;
  // Strings waiting while a `${...}` runs, and the brace depth inside it.
  final suspended = <(String, bool, bool)>[];
  final depths = <int>[];

  void both(String c) {
    code.write(c);
    skel.write(c);
  }

  void body(String c) {
    code.write(c);
    skel.write(c == '\n' ? '\n' : ' ');
  }

  var i = 0;
  while (i < n) {
    final c = s[i];
    if (quote != null) {
      if (!raw && c == r'\' && i + 1 < n) {
        body(c);
        body(s[i + 1]);
        i += 2;
        continue;
      }
      if (!raw && c == r'$' && i + 1 < n && s[i + 1] == '{') {
        suspended.add((quote, triple, raw));
        depths.add(0);
        quote = null;
        both(r'${');
        i += 2;
        continue;
      }
      if (triple ? s.startsWith(quote * 3, i) : c == quote) {
        final length = triple ? 3 : 1;
        both(s.substring(i, i + length));
        quote = null;
        i += length;
        continue;
      }
      body(c);
      i++;
      continue;
    }
    if (c == '/' && i + 1 < n && s[i + 1] == '/') {
      while (i < n && s[i] != '\n') {
        code.write(' ');
        skel.write(' ');
        i++;
      }
      continue;
    }
    if (c == '/' && i + 1 < n && s[i + 1] == '*') {
      var depth = 0;
      while (i < n) {
        if (s.startsWith('/*', i)) {
          depth++;
          code.write('  ');
          skel.write('  ');
          i += 2;
        } else if (s.startsWith('*/', i)) {
          depth--;
          code.write('  ');
          skel.write('  ');
          i += 2;
          if (depth == 0) break;
        } else {
          final keep = s[i] == '\n' ? '\n' : ' ';
          code.write(keep);
          skel.write(keep);
          i++;
        }
      }
      continue;
    }
    if (c == "'" || c == '"') {
      raw = i > 0 && s[i - 1] == 'r' && (i < 2 || !_isIdent(s[i - 2]));
      triple = s.startsWith(c * 3, i);
      quote = c;
      final length = triple ? 3 : 1;
      both(s.substring(i, i + length));
      i += length;
      continue;
    }
    if (suspended.isNotEmpty) {
      if (c == '{') {
        depths[depths.length - 1]++;
      } else if (c == '}') {
        if (depths.last == 0) {
          depths.removeLast();
          (quote, triple, raw) = suspended.removeLast();
          both('}');
          i++;
          continue;
        }
        depths[depths.length - 1]--;
      }
    }
    both(c);
    i++;
  }
  return _Stripped(code.toString(), skel.toString());
}

RegExp _fn(String name) =>
    RegExp('(?<![\\w\$])(?<![\\w>]>\\s)${RegExp.escape(name)}\\(');

/// Is the match at [start] (its `(` at [open]) a declaration, not a call?
/// Decided by what follows the parameter list: a body (`{`, `=>`, `async`,
/// `sync*`), or, for a name that starts its line, a constructor's
/// initializer list (`:`). Indentation decides nothing.
bool _isDeclaration(String skeleton, int start, int open) {
  final rest = skeleton.substring(_closeOf(skeleton, open) + 1).trimLeft();
  if (rest.startsWith('{') ||
      rest.startsWith('=>') ||
      RegExp(r'^(?:async|sync)\b').hasMatch(rest)) {
    return true;
  }
  final lineStart = skeleton.lastIndexOf('\n', start - 1) + 1;
  return rest.startsWith(':') &&
      skeleton.substring(lineStart, start).trim().isEmpty;
}

/// The runner symbols: every function that starts a process, and the wrappers
/// whose callers are launch sites (D7).
final Map<String, RegExp> _symbols = {
  'Process.start': RegExp(r'\bProcess\.start\('),
  'Process.run': RegExp(r'\bProcess\.run(?:Sync)?\('),
  'launch': _fn('launch'),
  'copyExecutable': _fn('copyExecutable'),
  'runWithCommandLine': _fn('runWithCommandLine'),
  'runTool': _fn('runTool'),
  'runToolCapped': _fn('runToolCapped'),
  'runText': _fn('runText'),
  'runGh': _fn('runGh'),
  'runBoundedCommand': _fn('runBoundedCommand'),
  'runFenced': _fn('runFenced'),
  'fencedText': _fn('fencedText'),
  'BoundedRun': _fn('BoundedRun'),
  'runExecHelper': _fn('runExecHelper'),
  'PrContext.tool': _fn('tool'),
  'PrContext.bounded': _fn('bounded'),
  'WorkflowTransport.runner': _fn('runner'),
};

final RegExp _selfToken = RegExp(
  r'\bPlatform\.(?:resolvedExecutable|executable)\b',
);

final _copyImageLiteral = RegExp(r"""(['"])/proc/self/exe\1""");
final _copyImageDefinition = RegExp(
  r"""^const\s+_runningImage\s*=\s*(['"])/proc/self/exe\1\s*;""",
  multiLine: true,
);
final _copyCommandDefinition = RegExp(
  r"""^const\s+executableCopyCommand\s*=\s*(['"])__copy-executable\1\s*;""",
  multiLine: true,
);
final _copyLinuxGate = RegExp(
  r'^  Future<void>\s+copyExecutable\(\s*String\s+source\s*,\s*String\s+destDir\s*,?\s*\)\s*async\s*\{\s*'
  r'if\s*\(\s*!Platform\.isLinux\s*\)\s*\{\s*copy\(source\s*,\s*destDir\);\s*return;\s*\}',
  multiLine: true,
);
// Match from the end of the Linux gate to the launch. The target declaration
// cannot satisfy the check if a nearer binding shadows it at the call.
final _copyTarget = RegExp(
  r"""^\s*if\s*\(\s*!_before\((['"])cp \$source \$destDir\1\)\s*\)\s*return;\s*"""
  r'\s*_requireNamedRunningImage\(\);\s*'
  r"""final\s+target\s*=\s*(['"])\$destDir/\$\{_basename\(source\)\}\2\s*;"""
  r'\s*String\?\s+failure;\s*try\s*\{\s*final\s+result\s*=\s*await\s*$',
);
final _copyArgv = RegExp(
  r'^\s*\[\s*_runningImage\s*,\s*executableCopyCommand\s*,\s*source\s*,\s*target\s*,?\s*\]\s*,',
);
final _copyIntoStage = RegExp(r'^\s*build\s*,\s*stage\s*,?\s*$');
// The copy is the first statement in the try block after the private stage is
// created. Binding the whole prefix to this call excludes a shadowing local.
final _copyStage = RegExp(
  r"""(?<![\w$])final\s+stage\s*=\s*(['"])\$vdir/\.sw-\$\{_token\(\)\}\.stage\1\s*;"""
  r'\s*files\.mkdir\(stage\);\s*try\s*\{\s*await\s+files\.$',
);

final RegExp _scriptName = RegExp(
  r'(?<![\w.-])(?:as|vcs|pr-pair|pr-snapshot|pr-reply|review-run|release|sw-path|finish|update|install-sw)\.sh\b'
  r'|(?<![\w-])[\w-]+\.py\b',
);

/// A string literal inside a launch call that names a shell: `bash` or `sh`
/// (with or without `.exe`), bare or at the end of any path (`/bin/bash`,
/// `/bin/sh`, a Git Bash `...\bin\bash.exe`, written with `/`, `\` or `\\`).
final RegExp _shellLiteral = RegExp(
  r'''(['"])(?:[^'"]*[/\\])?(?:bash|sh)(?:\.exe)?\1''',
  caseSensitive: false,
);

const _notFunction = {
  'if', 'for', 'while', 'switch', 'catch', 'return', 'await', 'throw', //
  'else', 'yield', 'assert', 'super', 'this',
};

/// The name of the function whose declaration line (at indent 0 or 2) is the
/// nearest one above [offset] in [skeleton].
String? _enclosingFunction(String skeleton, int offset) {
  final lines = skeleton.substring(0, offset).split('\n');
  final decl = RegExp(
    r'^ {0,2}(?:@\w+\s+)?(?:static\s+)?((?:[\w<>?,.][\w<>?,. ]*\s)?)(_?[A-Za-z]\w*)\s*\(',
  );
  var lineEnd = offset;
  for (var i = lines.length - 1; i >= 0; i--) {
    final lineStart = lineEnd - lines[i].length;
    lineEnd = lineStart - 1;
    final m = decl.firstMatch(lines[i]);
    if (m == null) continue;
    final first = m.group(1)!.trim().split(RegExp(r'\s+')).first;
    if (_notFunction.contains(first) || _notFunction.contains(m.group(2))) {
      continue;
    }
    if (!_isDeclaration(skeleton, lineStart + m.start, lineStart + m.end - 1)) {
      continue;
    }
    return m.group(2);
  }
  return null;
}

/// The end of the parenthesis group opened at [open] in [skeleton].
int _closeOf(String skeleton, int open) {
  var depth = 0;
  for (var i = open; i < skeleton.length; i++) {
    final c = skeleton[i];
    if (c == '(') depth++;
    if (c == ')' && --depth == 0) return i;
  }
  return skeleton.length;
}

List<String> scanLaunchSites(Map<String, String> sources, Allowlist allow) {
  final findings = <String>[];
  final files = sources.keys.toList()..sort();
  for (final file in [
    ...allow.calls.keys,
    ...allow.selfLaunches.keys,
    ...allow.scriptNames.keys,
    ...allow.selfReferences.keys,
    ...allow.callerShellSites.keys,
  ]) {
    if (!sources.containsKey(file)) {
      findings.add(
        '$file: listed in the allowlist but not found under lib/src',
      );
    }
  }
  for (final file in files) {
    final stripped = _strip(sources[file]!);
    final code = stripped.code;
    final skeleton = stripped.skeleton;
    final listed = allow.calls[file] ?? const <String, Call>{};

    // 1. runner calls: counts, closed runner list, launch arguments
    for (final entry in _symbols.entries) {
      final symbol = entry.key;
      final matches = [
        for (final m in entry.value.allMatches(skeleton))
          if (!_isDeclaration(skeleton, m.start, m.end - 1)) m,
      ];
      final call = listed[symbol];
      if (call == null) {
        if (matches.isNotEmpty) {
          findings.add(
            '$file: $symbol call is not on the allowlist (${matches.length} found)',
          );
        }
        continue;
      }
      if (matches.length != call.count) {
        findings.add(
          '$file: $symbol call count ${matches.length}, the allowlist lists ${call.count}',
        );
      }
      for (final m in matches) {
        if (call.function != null || symbol.startsWith('Process.')) {
          final function = _enclosingFunction(skeleton, m.start);
          if (function != call.function) {
            findings.add(
              '$file: $symbol in `$function` is not a listed runner (the allowlist names `${call.function}`)',
            );
          }
        }
        final open = m.end - 1;
        final close = _closeOf(skeleton, open);
        for (final name in _scriptName.allMatches(code, open)) {
          if (name.start > close) break;
          if (call.labels.contains(name.group(0))) continue;
          findings.add(
            '$file: $symbol launch argument names shipped script ${name.group(0)}',
          );
        }
        final only = call.binaryArgs;
        if (only != null) {
          _checkBinaryArgs(findings, file, symbol, code, open, close, only);
        }
        if (call.kind == LaunchKind.executableCopyHelper) {
          if (symbol == 'launch') {
            _checkExecutableCopy(findings, file, code, m.start, open, close);
          } else if (!_copyIntoStage.hasMatch(
                code.substring(open + 1, close),
              ) ||
              !_copyStage.hasMatch(code.substring(0, m.start))) {
            findings.add(
              '$file: $symbol must copy the build into its private stage',
            );
          }
        }
        final argv = code.substring(open, close);
        for (final shell in _shellLiteral.allMatches(argv)) {
          if (call.validationShell &&
              shell.start > 0 &&
              argv.startsWith("['sh', '-c', command]", shell.start - 1)) {
            continue;
          }
          findings.add(
            '$file: $symbol launch command is an unlisted shell (${shell.group(0)})',
          );
        }
      }
    }
    for (final symbol in listed.keys) {
      if (!_symbols.containsKey(symbol)) {
        findings.add(
          '$file: the allowlist names unknown runner symbol $symbol',
        );
      }
    }

    if (listed['launch']?.kind != LaunchKind.executableCopyHelper &&
        _copyImageLiteral.hasMatch(code)) {
      findings.add(
        '$file: /proc/self/exe is not allowed outside the Linux copy site',
      );
    }

    // 2. self-launches
    final selves = _selfToken.allMatches(skeleton).toList();
    final self = allow.selfLaunches[file];
    final reference = allow.selfReferences[file];
    if (self == null && reference != null) {
      if (selves.length != reference.count) {
        findings.add(
          '$file: self reference count ${selves.length}, the allowlist lists ${reference.count}',
        );
      }
      for (final m in selves) {
        final before = skeleton.substring(0, m.start).trimRight();
        final after = skeleton.substring(m.end).trimLeft();
        if (!before.endsWith(reference.before) || !after.startsWith(')')) {
          findings.add(
            '$file: self-launch of `sw` is not allowed here; the running executable may only be read as `${reference.before} Platform.resolvedExecutable)`',
          );
        }
      }
    } else if (selves.isNotEmpty && self == null) {
      findings.add(
        '$file: self-launch of `sw` is not allowed here (${selves.length} found)',
      );
    } else if (self != null) {
      if (selves.length != self.count) {
        findings.add(
          '$file: self-launch count ${selves.length}, the allowlist lists ${self.count}',
        );
      }
      for (final m in selves) {
        _checkSelfLaunch(findings, file, code, skeleton, m, self);
      }
    }

    // 2b. a shell by absolute path, anywhere under `lib/src`; a listed
    // caller-requested shell site must still name one (bare)
    final shells = _shellLiteral.allMatches(code).toList();
    for (final shell in shells) {
      final text = shell.group(0)!;
      if (text.contains('/') || text.contains(r'\')) {
        findings.add(
          '$file: shell named by absolute path ($text); a shell is only named bare, at a caller-requested shell site',
        );
      }
    }
    if (allow.callerShellSites.containsKey(file) && shells.isEmpty) {
      findings.add(
        '$file: listed as a caller-requested shell site but names no shell',
      );
    }

    // 3. script names anywhere
    final counts = <String, int>{};
    for (final m in _scriptName.allMatches(code)) {
      counts.update(m.group(0)!, (v) => v + 1, ifAbsent: () => 1);
    }
    final sites = allow.scriptNames[file] ?? const <String, ScriptSite>{};
    for (final name in {...counts.keys, ...sites.keys}) {
      final found = counts[name] ?? 0;
      final expected = sites[name]?.count ?? 0;
      if (found != expected) {
        findings.add(
          '$file: shipped script name $name written $found times outside a listed site (listed: $expected)',
        );
      }
    }
  }
  return findings;
}

void _checkExecutableCopy(
  List<String> findings,
  String file,
  String code,
  int start,
  int open,
  int close,
) {
  final before = code.substring(0, start);
  final gate = _copyLinuxGate.firstMatch(before);
  if (gate == null) {
    findings.add('$file: launch must follow the non-Linux return');
  } else if (!_copyTarget.hasMatch(before.substring(gate.end))) {
    findings.add(
      '$file: launch must derive the staged target from the source basename',
    );
  }
  if (!_copyImageDefinition.hasMatch(before) ||
      _copyImageLiteral.allMatches(code).length != 1) {
    findings.add(
      '$file: launch must name /proc/self/exe as the running executable',
    );
  }
  if (!_copyCommandDefinition.hasMatch(before)) {
    findings.add(
      '$file: launch must name __copy-executable as the private command',
    );
  }
  if (!_copyArgv.hasMatch(code.substring(open + 1, close))) {
    findings.add(
      '$file: launch must use the fixed copy command and ordered operands',
    );
  }
}

/// A binary check starts a downloaded `sw` with a literal list: the
/// executable, then exactly [only] and nothing more.
void _checkBinaryArgs(
  List<String> findings,
  String file,
  String symbol,
  String code,
  int open,
  int close,
  List<String> only,
) {
  final call = code.substring(open + 1, close);
  final list = RegExp(r"^\s*\[\s*\w+\s*((?:,\s*'[^'\\]*'\s*)*),?\s*\]")
      .firstMatch(call);
  final shown = only.map((a) => "'$a'").join(', ');
  if (list == null) {
    findings.add(
      '$file: $symbol binary check is not a literal list of the executable and [$shown]',
    );
    return;
  }
  final got = [
    for (final a in RegExp(r"'([^'\\]*)'").allMatches(list.group(1)!))
      a.group(1)!,
  ];
  if (got.length != only.length ||
      [for (var k = 0; k < got.length; k++) got[k] == only[k]]
          .contains(false)) {
    findings.add(
      "$file: $symbol binary check runs [${got.map((a) => "'$a'").join(', ')}], the allowlist permits only [$shown]",
    );
  }
}

void _checkSelfLaunch(
  List<String> findings,
  String file,
  String code,
  String skeleton,
  RegExpMatch m,
  SelfLaunch self,
) {
  // the executable must be the first element of a list literal
  var i = m.start - 1;
  while (i >= 0 && skeleton[i].trim().isEmpty) {
    i--;
  }
  if (i < 0 || skeleton[i] != '[') {
    findings.add(
      '$file: self-launch list is not a literal that starts with the executable',
    );
    return;
  }
  final before = skeleton.substring(0, i).trimRight();
  if (!before.endsWith(self.before)) {
    findings.add(
      '$file: self-launch is not passed to `${self.before}` (it must run under its bound), found `${before.substring(before.length > 24 ? before.length - 24 : 0)}`',
    );
  }
  final head = <String>[];
  final item = RegExp(r"\s*,\s*'([^'\\]*)'");
  var at = m.end;
  while (true) {
    final next = item.matchAsPrefix(code, at);
    if (next == null) break;
    head.add(next.group(1)!);
    at = next.end;
  }
  final wanted = self.head;
  final same =
      head.length >= wanted.length &&
      [for (var k = 0; k < wanted.length; k++) head[k] == wanted[k]]
          .every((b) => b);
  if (!same) {
    findings.add(
      "$file: self-launch argument head [${head.map((h) => "'$h'").join(', ')}] differs from the allowed [${wanted.map((h) => "'$h'").join(', ')}]",
    );
  }
}

// ---------------------------------------------------------------------------
// The synthetic world the negative fixtures mutate.
// ---------------------------------------------------------------------------

const _miniAllow = Allowlist(
  calls: {
    'run.dart': {'runTool': Call(1, LaunchKind.externalTool)},
    'helper.dart': {
      'Process.start': Call(
        1,
        LaunchKind.processHelper,
        function: 'startHelper',
      ),
    },
    'snap.dart': {'PrContext.bounded': Call(1, LaunchKind.reviewerEvaluator)},
    'check.dart': {
      'launch': Call(
        1,
        LaunchKind.binaryCheck,
        binaryArgs: ['version', '--json'],
      ),
    },
    'copy.dart': {
      'launch': Call(1, _executableCopy, function: 'copyExecutable'),
    },
    'stage.dart': {
      'copyExecutable': Call(1, _executableCopy, function: '_placeBuild'),
    },
  },
  selfReferences: {'check.dart': SelfReference(1, '??')},
  callerShellSites: {'transport.dart': 'the caller asked for bash'},
  selfLaunches: {
    'helper.dart': SelfLaunch(
      1,
      ['__exec'],
      'helperCommand ??',
      LaunchKind.processHelper,
    ),
    'snap.dart': SelfLaunch(
      1,
      ['pr', 'reviewers'],
      '.bounded(',
      LaunchKind.reviewerEvaluator,
    ),
  },
  scriptNames: {
    'msg.dart': {'as.sh': ScriptSite(1, 'message prefix')},
  },
);

Map<String, String> _miniSources() => {
  'run.dart': '''
Future<void> go(String bash) async {
  // runTool(bash, '.', ['as.sh']) in a comment is not a call
  await runTool(bash, '.', ['git', 'status']);
}
''',
  'helper.dart': '''
class Helper {
  Helper({List<String>? helperCommand})
    : helperCommand = helperCommand ?? [Platform.resolvedExecutable, '__exec'];
  final List<String> helperCommand;
}

Future<void> startHelper(List<String> command) async {
  await Process.start(command.first, command.sublist(1));
}
''',
  'snap.dart': '''
Future<void> evaluate(ctx) async {
  final r = await ctx.bounded([
    Platform.resolvedExecutable,
    'pr',
    'reviewers',
    '--head',
    'x',
  ]);
}
''',
  'check.dart': '''
Future<void> check(String path, [String? running]) async {
  final same = path == (running ?? Platform.resolvedExecutable);
  await launch([path, 'version', '--json'], cwd: '.');
}
''',
  'copy.dart': r'''
const executableCopyCommand = '__copy-executable';
const _runningImage = '/proc/self/exe';

class UpdateFileOps {
  Future<void> copyExecutable(String source, String destDir) async {
    if (!Platform.isLinux) {
      copy(source, destDir);
      return;
    }
    if (!_before('cp $source $destDir')) return;
    _requireNamedRunningImage();
    final target = '$destDir/${_basename(source)}';
    String? failure;
    try {
      final result = await launch([_runningImage, executableCopyCommand, source, target], cwd: '.');
      failure = _copyFailure(result);
    } on Unrepresentable {
      failure = 'copy helper arguments cannot be represented';
    }
  }
}
''',
  'stage.dart': r'''
Future<void> _placeBuild(String build, String vdir, UpdateFileOps files) async {
  final stage = '$vdir/.sw-${_token()}.stage';
  files.mkdir(stage);
  try {
    await files.copyExecutable(build, stage);
  } finally {
    files.removeQuietly(stage);
  }
}
''',
  'transport.dart': '''
bool wantsBash(List<String> command) => stem(command[0]) == 'bash';
''',
  'msg.dart': '''
void refuse(void Function(String) err) {
  err('as.sh: refused');
}
''',
};

bool _mentions(List<String> findings, List<String> parts) =>
    findings.any((f) => parts.every((p) => f.contains(p)));

void main() {
  group('the scanner on the synthetic world', () {
    test('the baseline is clean', () {
      expect(scanLaunchSites(_miniSources(), _miniAllow), isEmpty);
    });

    test('the Linux executable copy only accepts its fixed launch form', () {
      for (final (before, after, reason) in [
        ("'/proc/self/exe'", "'/usr/bin/sw'", 'running executable'),
        ("'__copy-executable'", "'update'", 'private command'),
        ('source, target]', 'target, source]', 'ordered operands'),
        ('source, target]', 'source, target, extra]', 'ordered operands'),
        ('!Platform.isLinux', 'false', 'non-Linux return'),
        (r"'$destDir/${_basename(source)}'", 'source', 'staged target'),
        (
          'final result = await launch(',
          'final target = source; final result = await launch(',
          'staged target',
        ),
        ('copyExecutable(', 'other(', 'not a listed runner'),
      ]) {
        final sources = _miniSources();
        sources['copy.dart'] = sources['copy.dart']!.replaceFirst(
          before,
          after,
        );
        final findings = scanLaunchSites(sources, _miniAllow);
        expect(
          _mentions(findings, ['copy.dart', 'launch', reason]),
          isTrue,
          reason: '$after: ${findings.join('\n')}',
        );
      }

      final sources = _miniSources();
      sources['run.dart'] = sources['run.dart']!.replaceFirst(
        "'git'",
        "'/proc/self/exe'",
      );
      expect(
        _mentions(scanLaunchSites(sources, _miniAllow), [
          'run.dart',
          '/proc/self/exe',
          'not allowed',
        ]),
        isTrue,
      );

      final wrongStage = _miniSources();
      wrongStage['stage.dart'] = wrongStage['stage.dart']!.replaceFirst(
        'copyExecutable(build, stage)',
        'copyExecutable(build, build)',
      );
      expect(
        _mentions(scanLaunchSites(wrongStage, _miniAllow), [
          'stage.dart',
          'copyExecutable',
          'private stage',
        ]),
        isTrue,
      );

      final shadowedStage = _miniSources();
      shadowedStage['stage.dart'] = shadowedStage['stage.dart']!.replaceFirst(
        'await files.copyExecutable(build, stage);',
        '{ final stage = vdir; await files.copyExecutable(build, stage); }',
      );
      expect(
        _mentions(scanLaunchSites(shadowedStage, _miniAllow), [
          'stage.dart',
          'copyExecutable',
          'private stage',
        ]),
        isTrue,
      );
    });

    test('callback types do not replace the enclosing runner identity', () {
      final sources = _miniSources();
      sources['helper.dart'] = sources['helper.dart']!.replaceFirst(
        'startHelper(List<String> command)',
        'startHelper(\n'
            '  List<String> command,\n'
            '  Future<void> Function(List<int>)? stdoutSink,\n'
            ')',
      );
      expect(scanLaunchSites(sources, _miniAllow), isEmpty);
      sources['helper.dart'] = sources['helper.dart']!.replaceFirst(
        'startHelper(',
        'unlisted(',
      );
      expect(
        _mentions(scanLaunchSites(sources, _miniAllow), [
          'Process.start',
          'unlisted',
          'not a listed runner',
        ]),
        isTrue,
      );
    });

    test('an unlisted runner call fails naming the file', () {
      // (a) a runner call in a file the allowlist does not name
      final a = _miniSources()
        ..['extra.dart'] = '''
Future<void> sneak(String bash) async {
  await runTool(bash, '.', ['rm', '-rf']);
}
''';
      final findings = scanLaunchSites(a, _miniAllow);
      expect(findings, isNotEmpty);
      expect(
        _mentions(findings, ['extra.dart', 'runTool', 'not on the allowlist']),
        isTrue,
        reason: findings.join('\n'),
      );

      // (j) an unawaited runner call at the start of a two-space-indented
      // statement: indentation does not make it a declaration
      final j = _miniSources()
        ..['indent.dart'] = '''
void go(String bash) {
  runTool(bash, '.', ['git', 'status']);
}
''';
      final jFindings = scanLaunchSites(j, _miniAllow);
      expect(
        _mentions(jFindings, [
          'indent.dart',
          'runTool',
          'not on the allowlist',
        ]),
        isTrue,
        reason: jFindings.join('\n'),
      );

      // (k) a declaration is not a call: a constructor with an initializer
      // list, a block body and an arrow body add no finding
      final k = _miniSources()
        ..['decl.dart'] = '''
class BoundedRun {
  BoundedRun({this.a}) : b = 1;
  final int? a;
  final int b;
}
class Runner {
  Future<void> runner(String x) async {}
  int tool(int x) => x;
}
''';
      expect(scanLaunchSites(k, _miniAllow), isEmpty);

      // (g) an unlisted Process.start caller
      final g = _miniSources()
        ..['spawn.dart'] = '''
Future<void> spawn() async {
  await Process.start('x', []);
}
''';
      final gFindings = scanLaunchSites(g, _miniAllow);
      expect(
        _mentions(gFindings, [
          'spawn.dart',
          'Process.start',
          'not on the allowlist',
        ]),
        isTrue,
        reason: gFindings.join('\n'),
      );

      // a Process.start in a function that is not the listed runner
      final h = _miniSources();
      h['helper.dart'] = h['helper.dart']!.replaceFirst(
        'startHelper',
        'somethingElse',
      );
      final hFindings = scanLaunchSites(h, _miniAllow);
      expect(
        _mentions(hFindings, [
          'helper.dart',
          'Process.start',
          'somethingElse',
          'not a listed runner',
        ]),
        isTrue,
        reason: hFindings.join('\n'),
      );

      // a call count that moved, with the listed file unchanged otherwise
      final i = _miniSources();
      i['run.dart'] =
          '${i['run.dart']!}\n'
          'Future<void> more(String bash) => runTool(bash, ".", ["ls"]);\n';
      final iFindings = scanLaunchSites(i, _miniAllow);
      expect(
        _mentions(iFindings, ['run.dart', 'runTool', 'count 2']),
        isTrue,
        reason: iFindings.join('\n'),
      );
    });

    test('a script name in launch arguments fails', () {
      // (b) the call count and the listed sites are unchanged
      for (final name in [
        'as.sh',
        'vcs.sh',
        'pr-pair.sh',
        'pr-snapshot.sh',
        'pr-reply.sh',
        'review-run.sh',
        'release.sh',
        'tool.py',
      ]) {
        final b = _miniSources();
        b['run.dart'] = b['run.dart']!.replaceFirst(
          "['git', 'status']",
          "['bash', '$name']",
        );
        final findings = scanLaunchSites(b, _miniAllow);
        expect(
          _mentions(findings, ['run.dart', 'runTool', 'launch argument', name]),
          isTrue,
          reason: '$name: ${findings.join('\n')}',
        );
      }
    });

    test('update.sh and install-sw.sh count as shipped script names', () {
      for (final name in ['update.sh', 'install-sw.sh']) {
        // in a launch argument
        final a = _miniSources();
        a['run.dart'] = a['run.dart']!.replaceFirst(
          "['git', 'status']",
          "['bash', '$name']",
        );
        final aFindings = scanLaunchSites(a, _miniAllow);
        expect(
          _mentions(aFindings, [
            'run.dart',
            'runTool',
            'launch argument',
            name,
          ]),
          isTrue,
          reason: '$name: ${aFindings.join('\n')}',
        );

        // written outside a listed site
        final b = _miniSources()..['name.dart'] = "const script = '$name';\n";
        final bFindings = scanLaunchSites(b, _miniAllow);
        expect(
          _mentions(bFindings, ['name.dart', name, 'outside a listed site']),
          isTrue,
          reason: '$name: ${bFindings.join('\n')}',
        );
      }
    });

    test('the binary check of sw update allows only version --json', () {
      // `sw version --json` and the default read of the running path pass
      expect(scanLaunchSites(_miniSources(), _miniAllow), isEmpty);

      // `update interface` (the build tool's check) is not run from lib/src
      for (final args in [
        "'update', 'interface'",
        "'version', '--json', 'extra'",
        "'version'",
        "'version', '--json', '--help'",
      ]) {
        final a = _miniSources();
        a['check.dart'] = a['check.dart']!.replaceFirst(
          "'version', '--json'",
          args,
        );
        final findings = scanLaunchSites(a, _miniAllow);
        expect(
          _mentions(findings, ['check.dart', 'binary check', 'permits only']),
          isTrue,
          reason: '$args: ${findings.join('\n')}',
        );
      }

      // arguments that are not a literal list
      final b = _miniSources();
      b['check.dart'] = b['check.dart']!.replaceFirst(
        "[path, 'version', '--json']",
        '[path, ...args]',
      );
      final bFindings = scanLaunchSites(b, _miniAllow);
      expect(
        _mentions(bFindings, ['check.dart', 'binary check', 'literal']),
        isTrue,
        reason: bFindings.join('\n'),
      );

      // the running executable is read, never started: as a list element
      final c = _miniSources();
      c['check.dart'] = c['check.dart']!.replaceFirst(
        "[path, 'version', '--json']",
        "[Platform.resolvedExecutable, 'version', '--json']",
      );
      final cFindings = scanLaunchSites(c, _miniAllow);
      expect(
        _mentions(cFindings, ['check.dart', 'self-launch', 'not allowed']),
        isTrue,
        reason: cFindings.join('\n'),
      );

      // a read of the running path in a file that is not listed
      final d = _miniSources()
        ..['other.dart'] =
            'bool same(String p, String? r) => p == (r ?? Platform.resolvedExecutable);\n';
      final dFindings = scanLaunchSites(d, _miniAllow);
      expect(
        _mentions(dFindings, ['other.dart', 'self-launch', 'not allowed']),
        isTrue,
        reason: dFindings.join('\n'),
      );
    });

    test('a changed, non-literal or unbounded self-launch fails', () {
      // (c) the evaluator's head is 'pr', 'snapshot'; every count is equal
      final c = _miniSources();
      c['snap.dart'] = c['snap.dart']!.replaceFirst(
        "'reviewers'",
        "'snapshot'",
      );
      final cFindings = scanLaunchSites(c, _miniAllow);
      expect(
        _mentions(cFindings, ['snap.dart', 'self-launch', 'head']),
        isTrue,
        reason: cFindings.join('\n'),
      );

      // (d) the evaluator runs through the unbounded PrContext.tool
      final d = _miniSources();
      d['snap.dart'] = d['snap.dart']!.replaceFirst('.bounded(', '.tool(');
      final dFindings = scanLaunchSites(d, _miniAllow);
      expect(
        _mentions(dFindings, ['snap.dart', 'self-launch', 'bound']),
        isTrue,
        reason: dFindings.join('\n'),
      );

      // (e) the self-launch list is not a literal
      final e = _miniSources();
      e['snap.dart'] = '''
Future<void> evaluate(ctx, List<String> argv) async {
  final exe = Platform.resolvedExecutable;
  final r = await ctx.bounded([exe, ...argv]);
}
''';
      final eFindings = scanLaunchSites(e, _miniAllow);
      expect(
        _mentions(eFindings, ['snap.dart', 'self-launch', 'literal']),
        isTrue,
        reason: eFindings.join('\n'),
      );

      // a self-launch in a file the allowlist does not name
      final f = _miniSources()
        ..['own.dart'] = '''
Future<void> again(ctx) async {
  await ctx.bounded([Platform.resolvedExecutable, 'vcs', 'plan']);
}
''';
      final fFindings = scanLaunchSites(f, _miniAllow);
      expect(
        _mentions(fFindings, ['own.dart', 'self-launch', 'not allowed']),
        isTrue,
        reason: fFindings.join('\n'),
      );
    });

    test('a script name built away from the launch fails', () {
      // (f) as.sh is assigned to a variable in an unlisted file and the
      // variable is passed to a listed runTool call
      final f = _miniSources()..['name.dart'] = "const script = 'as.sh';\n";
      f['run.dart'] = f['run.dart']!.replaceFirst(
        "['git', 'status']",
        '[script]',
      );
      final findings = scanLaunchSites(f, _miniAllow);
      expect(
        _mentions(findings, ['name.dart', 'as.sh', 'outside a listed site']),
        isTrue,
        reason: findings.join('\n'),
      );

      // a listed message file that grows a second mention
      final g = _miniSources();
      g['msg.dart'] = "${g['msg.dart']!}\nconst more = 'as.sh: again';\n";
      final gFindings = scanLaunchSites(g, _miniAllow);
      expect(
        _mentions(gFindings, ['msg.dart', 'as.sh', 'outside a listed site']),
        isTrue,
        reason: gFindings.join('\n'),
      );
    });

    test('no runner starts a shell by name or absolute path', () {
      // The baseline holds no shell as a launch command (the check is not
      // vacuous: each rejected name below is the only change).
      expect(scanLaunchSites(_miniSources(), _miniAllow), isEmpty);
      for (final shell in [
        'bash',
        'sh',
        '/bin/bash',
        '/bin/sh',
        r'C:\\Program Files\\Git\\bin\\bash.exe',
        r'C:\\Program Files\\Git\\usr\\bin\\sh.exe',
        'C:/Program Files/Git/bin/bash.exe',
        'bash.exe',
      ]) {
        // a listed runner call
        final a = _miniSources();
        a['run.dart'] = a['run.dart']!.replaceFirst(
          "['git', 'status']",
          "['$shell', '-c', 'git status']",
        );
        final aFindings = scanLaunchSites(a, _miniAllow);
        expect(
          _mentions(aFindings, ['run.dart', 'runTool', 'shell', shell]),
          isTrue,
          reason: '$shell: ${aFindings.join('\n')}',
        );

        // the Process.start of a listed helper, command given as a literal
        final b = _miniSources();
        b['helper.dart'] = b['helper.dart']!.replaceFirst(
          'Process.start(command.first, command.sublist(1))',
          "Process.start('$shell', ['-c', 'x'])",
        );
        final bFindings = scanLaunchSites(b, _miniAllow);
        expect(
          _mentions(bFindings, ['helper.dart', 'Process.start', 'shell']),
          isTrue,
          reason: '$shell: ${bFindings.join('\n')}',
        );
      }

      // a shell name that is a label or printed command, not a launch
      // command, is no finding: it sits outside every launch call
      final printed = _miniSources()
        ..['msg.dart'] =
            "${_miniSources()['msg.dart']!}\n"
            "final shown = ['bash', 'as.sh'];\n";
      final printedAllow = Allowlist(
        calls: _miniAllow.calls,
        selfLaunches: _miniAllow.selfLaunches,
        selfReferences: _miniAllow.selfReferences,
        scriptNames: {
          ..._miniAllow.scriptNames,
          'msg.dart': {'as.sh': ScriptSite(2, 'message prefix, printed')},
        },
      );
      expect(scanLaunchSites(printed, printedAllow), isEmpty);
    });

    test('an absolute-path shell at a listed site fails', () {
      // the baseline names bash bare at the caller-requested site and is clean
      expect(scanLaunchSites(_miniSources(), _miniAllow), isEmpty);
      for (final shell in [
        '/bin/bash',
        '/bin/sh',
        r'C:\Program Files\Git\bin\bash.exe',
        'C:/Program Files/Git/usr/bin/sh.exe',
      ]) {
        // a listed launch site, the path held away from the launch call
        final a = _miniSources();
        a['run.dart'] = "const shell = '$shell';\n${a['run.dart']!}";
        final aFindings = scanLaunchSites(a, _miniAllow);
        expect(
          _mentions(aFindings, ['run.dart', 'absolute path', shell]),
          isTrue,
          reason: '$shell: ${aFindings.join('\n')}',
        );

        // the caller-requested shell site names a shell bare, never by path
        final b = _miniSources();
        b['transport.dart'] = b['transport.dart']!.replaceFirst(
          "'bash'",
          "'$shell'",
        );
        final bFindings = scanLaunchSites(b, _miniAllow);
        expect(
          _mentions(bFindings, ['transport.dart', 'absolute path', shell]),
          isTrue,
          reason: '$shell: ${bFindings.join('\n')}',
        );
      }

      // a caller-requested site that no longer names a shell is a stale entry
      final c = _miniSources();
      c['transport.dart'] = 'int none() => 0;\n';
      expect(
        _mentions(scanLaunchSites(c, _miniAllow), [
          'transport.dart',
          'caller-requested shell site',
        ]),
        isTrue,
      );

      // a bare shell name outside the listed site stays unflagged (a label)
      final d = _miniSources()..['label.dart'] = "const tool = 'bash';\n";
      expect(scanLaunchSites(d, _miniAllow), isEmpty);
    });

    test('comments and string contents are not launches', () {
      final s = _miniSources();
      s['run.dart'] = '''
/// Mentions runTool(a), Process.start(b) and as.sh in a doc comment.
// Platform.resolvedExecutable, vcs.sh
/* block runFramed(x) /* nested */ still a comment as.sh */
Future<void> go(String bash) async {
  final text = 'Process.start( and runFramed( and // not a comment';
  await runTool(bash, '.', ['git', 'status']);
}
''';
      expect(scanLaunchSites(s, _miniAllow), isEmpty);
    });
  });

  test('the tree matches the allowlist', () {
    final sources = _readTree();
    expect(sources, isNotEmpty);
    final findings = scanLaunchSites(sources, launchAllowlist);
    expect(findings, isEmpty, reason: findings.join('\n'));
  });
}

// ---------------------------------------------------------------------------
// The allowlist for the current tree. Files are keyed by their path below
// `lib/src`; sites by the runner symbol or the script name and a count, never
// by a line number, so ordinary edits do not break it.
// ---------------------------------------------------------------------------

const _tool = LaunchKind.externalTool;
const _helper = LaunchKind.processHelper;
const _executableCopy = LaunchKind.executableCopyHelper;

const launchAllowlist = Allowlist(
  calls: {
    'cli.dart': {'runExecHelper': Call(1, _helper)},
    'commands/run.dart': {'BoundedRun': Call(1, _tool)},
    // `git interpret-trailers --parse` checks the message on stdin.
    'commit/fit_subject.dart': {'launch': Call(1, _tool)},
    'commit/task_cover.dart': {'runTool': Call(1, _tool)},
    'fence/as_command.dart': {
      'runTool': Call(1, _tool),
      'runGh': Call(1, _tool),
      'runFenced': Call(1, _tool),
    },
    'fence/exec_inherit.dart': {
      // the fenced command starts directly with the caller's stdio, no shell
      'Process.start': Call(1, _tool, function: '_inherit'),
      // a `.cmd` or `.bat` runs in process through its raw `cmd.exe` line
      'runWithCommandLine': Call(1, _tool),
    },
    'fence/fence.dart': {'launch': Call(1, _tool)},
    'fence/fenced_text.dart': {
      'launch': Call(
        1,
        _tool,
      ), // Git runs in the verified destination environment.
      'runTool': Call(2, _tool),
      'runGh': Call(1, _tool),
    },
    // the index-flag and untracked-file scans read `git ls-files -z` as it
    // arrives and end the child at the first flagged entry or the twentieth
    // path (C45), which the buffered runner cannot
    'finish/git_guard.dart': {
      'Process.start': Call(1, _tool, function: '_scanListing'),
    },
    'finish/undo_plan.dart': {'runTool': Call(1, _tool)},
    'finish/undo_step.dart': {'runTool': Call(1, _tool)},
    'pr/context.dart': {
      'runText': Call(1, _tool),
      'runGh': Call(1, _tool),
      'runBoundedCommand': Call(1, _tool),
    },
    'pr/gh.dart': {'BoundedRun': Call(1, _tool)},
    'pr/snapshot.dart': {
      'PrContext.bounded': Call(1, LaunchKind.reviewerEvaluator),
    },
    'pr/workflow.dart': {'runBoundedCommand': Call(1, _tool)},
    'pr/workflow_transport.dart': {
      'runTool': Call(1, _tool),
      'runBoundedCommand': Call(1, _tool),
      'WorkflowTransport.runner': Call(1, _tool),
    },
    // D5: the helper's argv comes from `planBoundedLaunch`; `BoundedRun`
    // starts it through the `ProcessStarter` it is given, whose default is the
    // one `Process.start` below.
    'process/bounded_run.dart': {
      'Process.start': Call(1, _helper, function: 'startHelperProcess'),
    },
    'process/launch.dart': {
      // external tools start directly, without a shell; a batch file goes
      // through the bounded helper
      'Process.start': Call(1, _tool, function: '_startTool'),
      'BoundedRun': Call(1, _tool),
    },
    'process/exec_helper.dart': {
      'Process.start': Call(1, _helper, function: '_run'),
      // the in-process start of a raw `cmd.exe` line (a batch file)
      'runWithCommandLine': Call(1, _helper),
    },
    // Native review subprocesses and the streamed Git snapshot pipeline.
    'review/run.dart': {'BoundedRun': Call(1, _tool)},
    'review/snapshot.dart': {'launch': Call(2, _tool)},
    // Local git reads of version files at a commit (`ls-tree`, `cat-file`).
    'release/versions.dart': {'launch': Call(1, _tool)},
    // Release git: local reads through `launch`, network git and `gh` bounded.
    'release/git.dart': {
      'launch': Call(1, _tool),
      'runBoundedCommand': Call(1, _tool),
    },
    'release/ship.dart': {
      'launch': Call(
        1,
        _tool,
        function: '_validateRelease',
        validationShell: true,
      ),
    },
    // `sw update`: external tools through `launch()` (no shell), the network
    // `git ls-remote` bounded. The downloaded `sw` runs only `version --json`
    // (D6 of native-cli-update); the build tool's `update interface` check is
    // in `cli/tool`, outside this scan.
    'update/git.dart': {'launch': Call(1, _tool)},
    'update/openspec.dart': {'launch': Call(1, _tool)},
    'update/file_ops.dart': {
      'launch': Call(1, _executableCopy, function: 'copyExecutable'),
    },
    'update/place.dart': {
      'launch': Call(
        1,
        LaunchKind.binaryCheck,
        binaryArgs: ['version', '--json'],
      ),
    },
    'update/store.dart': {'runBoundedCommand': Call(1, _tool)},
    // `git remote get-url origin` and `xattr`
    'update/sw_install.dart': {
      'launch': Call(2, _tool),
      'copyExecutable': Call(1, _executableCopy, function: '_placeBuild'),
    },
    'vcs/tool_runner.dart': {'launch': Call(2, _tool)},
    'process/windows_tree.dart': {
      'Process.start': Call(1, _tool, function: 'killTree'),
    },
    // `git status --porcelain -z`, drained to a no-op sink
    'vcs/git_backend.dart': {'launch': Call(1, _tool)},
    // `git for-each-ref` and `git cat-file --batch-check` read branch trees.
    'vcs/change_branch.dart': {'launch': Call(2, _tool)},
    // Actual fetch and every push destination are resolved before launching a Git write.
    'vcs/git_common.dart': {'runText': Call(4, _tool)},
    'vcs/gitbutler_backend.dart': {
      'runTool': Call(1, _tool),
      'runToolCapped': Call(1, _tool),
    },
    'vcs/jj_backend.dart': {
      'runTool': Call(1, _tool),
      'runText': Call(1, _tool),
    },
    'vcs/probe.dart': {'runText': Call(7, _tool)},
    'vcs/scripts.dart': {
      'runTool': Call(1, _tool),
      'fencedText': Call(1, _tool),
    },
  },
  selfLaunches: {
    // the bounded process helper: `sw __exec -- <command>`
    'process/bounded_run.dart': SelfLaunch(
      1,
      ['__exec'],
      'helperCommand ??',
      _helper,
    ),
    // the reviewer evaluator, always under the poll deadline (ADR 0022)
    'pr/snapshot.dart': SelfLaunch(
      1,
      ['pr', 'reviewers'],
      '.bounded(',
      LaunchKind.reviewerEvaluator,
    ),
  },
  // `place.dart` reads the running file's path to refuse replacing it (D7); it
  // never starts it.
  selfReferences: {
    'update/place.dart': SelfReference(1, '??'),
    // the printed steps name the running `sw`; nothing here starts it
    'finish/undo_plan.dart': SelfReference(1, '??'),
    'vcs/plan.dart': SelfReference(1, '??'),
    'pr/workflow.dart': SelfReference(1, 'printedPath('),
  },
  // `transport.dart` rewrites a `bash -c` command a caller asked for (the
  // Windows stdin transport, C9); it starts nothing and names bash bare.
  callerShellSites: {
    'process/transport.dart': 'Windows bash -c stdin transport (C9)',
  },
  scriptNames: {
    'cli.dart': {'as.sh': ScriptSite(1, 'native fence diagnostic')},
    'fence/exec_inherit.dart': {
      'as.sh': ScriptSite(
        4,
        'message: `as.sh:` prefixes of the start refusals',
      ),
    },
    'fence/fence.dart': {
      'as.sh': ScriptSite(
        29,
        'native fence and destination refusal diagnostics',
      ),
    },
    'finish/undo_plan.dart': {'vcs.sh': ScriptSite(1, 'message text')},
    'pr/queries.dart': {
      'pr-reply.sh': ScriptSite(2, 'comment text inside a jq program'),
      'reviewers.py': ScriptSite(4, 'comment text inside a jq program'),
    },
    'pr/reply.dart': {
      'pr-reply.sh': ScriptSite(8, 'message and printed command text'),
    },
    'pr/reviewers.dart': {
      'reviewers.py': ScriptSite(1, 'label: the name in messages'),
    },
    'pr/snapshot.dart': {
      'pr-snapshot.sh': ScriptSite(1, 'message prefix'),
      'pr-pair.sh': ScriptSite(1, 'message text'),
      'reviewers.py': ScriptSite(1, 'label of the limit line'),
    },
    'pr/workflow_transport.dart': {'as.sh': ScriptSite(1, 'message text')},
    'vcs/gitbutler_backend.dart': {
      'as.sh': ScriptSite(1, 'message prefix compared, not launched'),
    },
    'vcs/scripts.dart': {'as.sh': ScriptSite(1, 'message text')},
  },
);

/// Every `.dart` file under the package's `lib/src`, keyed by its path below
/// `lib/src` with `/` separators. The package root is found from the working
/// directory (`cli/`, or the repository root), so the scan does not depend on
/// where `dart test` was started or on the OS.
Map<String, String> _readTree() {
  Directory? root;
  for (var dir = Directory.current.absolute; ; dir = dir.parent) {
    for (final candidate in [
      Directory(
        '${dir.path}${Platform.pathSeparator}lib${Platform.pathSeparator}src',
      ),
      Directory(
        '${dir.path}${Platform.pathSeparator}cli${Platform.pathSeparator}lib${Platform.pathSeparator}src',
      ),
    ]) {
      if (File('${candidate.path}${Platform.pathSeparator}cli.dart')
          .existsSync()) {
        root = candidate;
      }
    }
    if (root != null || dir.parent.path == dir.path) break;
  }
  if (root == null) fail('lib/src not found from ${Directory.current.path}');
  final base = root.path.replaceAll(r'\', '/');
  return {
    for (final entity in root.listSync(recursive: true))
      if (entity is File && entity.path.endsWith('.dart'))
        entity.path.replaceAll(r'\', '/').substring(base.length + 1): entity
            .readAsStringSync(),
  };
}
