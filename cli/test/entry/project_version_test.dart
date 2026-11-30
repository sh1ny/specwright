import 'dart:convert';
import 'dart:io';

import 'package:specwright_cli/src/cli.dart';
import 'package:specwright_cli/src/commands/version.dart';
import 'package:specwright_cli/src/entry/project_version.dart';
import 'package:specwright_cli/src/release/commands.dart';
import 'package:test/test.dart';

void main() {
  late Directory project;
  setUp(() {
    project = Directory.systemTemp.createTempSync('sw-project-version-');
    Directory('${project.path}/.git').createSync();
    Directory('${project.path}/openspec/.specwright')
        .createSync(recursive: true);
  });
  tearDown(() => project.deleteSync(recursive: true));

  void writeVersion(String text) =>
      File('${project.path}/openspec/.specwright/VERSION')
          .writeAsBytesSync(utf8.encode(text));

  Map<String, Object?>? check([String version = '0.38.0']) => versionMismatch(
    project.path,
    version: version,
    environment: {'SPECWRIGHT_HOME': '/home/u', 'HOME': '/home/u'},
  );

  group('the version check reads only a version', () {
    test('VERSION with CRLF matches', () {
      writeVersion('0.38.0\r\n');
      expect(check(), isNull);
    });

    test('a pre-release or build suffix is a version', () {
      writeVersion('0.38.0-rc.1+b5\n');
      expect(check('0.38.0-rc.1+b5'), isNull);
    });

    for (final value in [
      '../../../planted/.specwright/bin/0.38.0',
      '0.38.0\nextra\n',
      '0.38',
      '',
      '${'1' * 5000}.0.0',
    ]) {
      test('${value.length > 40 ? 'a long value' : jsonEncode(value)} '
          'is not a version', () {
        writeVersion(value);
        final doc = check()!;
        expect(doc['ok'], false);
        expect(doc['error'], 'sw_mismatch');
        expect(doc['message'], contains('not a version'));
        expect((doc['message'] as String).length, lessThan(500));
      });
    }
  });

  group('the mismatch document', () {
    test('another version names both versions and the binary to run', () {
      writeVersion('0.39.0\n');
      final doc = check()!;
      expect(doc['error'], 'sw_mismatch');
      final message = doc['message'] as String;
      expect(message, contains('0.38.0'));
      expect(message, contains('0.39.0'));
      expect(
        message,
        contains(
          '/home/u/.specwright/bin/0.39.0/sw${Platform.isWindows ? '.exe' : ''}',
        ),
      );
    });

    test('no VERSION says no installed version was found', () {
      final doc = check()!;
      expect(doc['error'], 'sw_mismatch');
      expect(doc['message'], contains('no installed version found'));
      expect(doc['message'], contains('rerun the install prompt'));
    });

    test('the project is the first directory at or above with .git', () {
      writeVersion('0.38.0\n');
      final deep = Directory('${project.path}/a/b')
        ..createSync(recursive: true);
      expect(
        versionMismatch(deep.path, version: '0.38.0'),
        isNull,
        reason: 'found the VERSION of the checkout the directory is in',
      );
    });
  });

  group('the project root is found from the physical path', () {
    /// A checkout `b` (with .git) and a link `a/link` to its `sub`, or null
    /// where links cannot be made.
    ({String real, String link})? linked() {
      final b = Directory('${project.path}/b/sub')..createSync(recursive: true);
      Directory('${project.path}/b/.git').createSync();
      Directory('${project.path}/a').createSync();
      try {
        Link('${project.path}/a/link').createSync(b.path);
      } on FileSystemException {
        return null;
      }
      return (
        real: Directory('${project.path}/b').resolveSymbolicLinksSync(),
        link: '${project.path}/a/link',
      );
    }

    test('a start that is a link resolves to the checkout it points into', () {
      final l = linked();
      if (l == null) {
        markTestSkipped('no symbolic links here');
        return;
      }
      expect(projectRoot(l.link), l.real);
    });

    test('a link followed by .. is resolved before the walk (POSIX)', () {
      final l = linked();
      if (l == null || Platform.isWindows) {
        markTestSkipped('needs POSIX symbolic links');
        return;
      }
      // lexically `a/link/..` is `a`, which holds no .git; physically it is
      // `b`, the directory above the link's target `b/sub`
      expect(projectRoot('${l.link}/..'), l.real);
    });

    test('a start that does not exist keeps its lexical form', () {
      // nothing at `no/`, so no link is resolved: the walk is lexical and
      // finds the temporary checkout by the spelling it was given
      expect(projectRoot('${project.path}/no/such/../dir'), project.path);
    });
  });

  group('a VERSION that is not a regular file', () {
    test('a directory is refused as not a regular file, not a version', () {
      Directory('${project.path}/openspec/.specwright/VERSION').createSync();
      final doc = check()!;
      expect(doc['error'], 'sw_mismatch');
      expect(doc['message'], contains('not a regular file'));
    });
  });

  group('chooseProject', () {
    test('an own argument that names no directory chooses nothing', () {
      final missing = '${Directory.systemTemp.path}/sw-no-such-dir-x/y';
      expect(
        chooseProject([
          'finish',
          '--dir',
          missing,
          'undo-archive-plan',
        ], 'cwd').dir,
        'cwd',
      );
      expect(
        chooseProject([
          'finish',
          '--dir',
          Directory.systemTemp.path,
        ], 'cwd').dir,
        Directory.systemTemp.path,
      );
    });
  });

  group('through runCli', () {
    Future<(int, String, String)> run(List<String> args) async {
      final out = <int>[];
      final errOut = <int>[];
      final text = StringBuffer();
      final err = StringBuffer();
      final code = await runCli(
        args,
        out: text,
        err: err,
        outBytes: out.addAll,
        errBytes: errOut.addAll,
      );
      return (
        code,
        text.toString() + utf8.decode(out),
        '$err${utf8.decode(errOut)}',
      );
    }

    test('release usage describes options and their modes', () async {
      writeVersion('$buildVersion\n');
      final (code, out, err) = await run([
        '--project',
        project.path,
        'release',
      ]);
      expect(code, 2);
      expect(err, isEmpty);
      final doc = jsonDecode(out) as Map<String, Object?>;
      expect(doc['error'], 'usage');
      final usage = doc['message']! as String;
      for (final phrases in [
        ['prepare', '--store-main', '--store-prefix'],
        [
          'ship',
          '--binding',
          '--login',
          'fenced mode requires --login <handoff.run_login>',
          'ambient mode omits --login',
        ],
        ['status', 'tracking ref', 'batch'],
        ['untagged', '--proof', '--local', 'batch workflows skip discovery'],
        ['publish', '--main', '--base', '--proof', 'per-change'],
        ['notes', '--proposal', 'invocation directory'],
      ]) {
        final command = phrases.first;
        final line = usage
            .split('\n')
            .singleWhere((line) => line.trimLeft().startsWith('$command '));
        for (final phrase in phrases.skip(1)) {
          expect(line, contains(phrase), reason: command);
        }
      }
      expect(usage, contains('planning_store.main_branch'));
      expect(usage, contains('main, then master'));
      expect(
        usage,
        contains('--store-main accepts an eligible branch or its tracking ref'),
      );
      expect(
        usage,
        contains('For publish, --base must match the selected main branch'),
      );
    });

    test(
      'release notes reads a relative proposal from the invocation directory',
      () async {
        final repo = Directory('${project.path}/repo')..createSync();
        File('${project.path}/proposal.md').writeAsStringSync(
          '## Release Notes\n\nFix the release warning.\n\n### Fixed\n- Explain batch publication.\n',
        );
        final result = await releaseOutcome([
          '--dir',
          repo.path,
          'notes',
          '--proposal',
          'proposal.md',
        ], cwd: project.path);
        expect(result.code, 0);
        expect(result.document['summary'], 'Fix the release warning.');
      },
    );

    test('fence argument diagnostics name sw as', () async {
      writeVersion('$buildVersion\n');
      for (final (args, status, message) in [
        (
          <String>[],
          1,
          'usage: sw as <login> <command> [args...] | sw as --resolve',
        ),
        (['release-user'], 2, 'sw as: no command given'),
        (
          ['--resolve', 'extra'],
          2,
          'sw as: --resolve takes no other arguments',
        ),
      ]) {
        final (code, out, err) = await run([
          '--project',
          project.path,
          'as',
          ...args,
        ]);
        expect(code, status, reason: '$args');
        expect(out, isEmpty);
        expect(err.trimRight(), message);
      }
    });

    test('a project command in another version stops with exit 1', () async {
      writeVersion('9.9.9\n');
      final (code, out, _) = await run([
        '--project',
        project.path,
        'vcs',
        'state',
      ]);
      expect(code, 1);
      final doc = jsonDecode(out) as Map<String, Object?>;
      expect(doc['error'], 'sw_mismatch');
      expect(doc['message'], contains('9.9.9'));
    });

    test('the command\'s own --code chooses the project', () async {
      writeVersion('9.9.9\n');
      final (code, out, _) = await run([
        'as',
        'someone',
        '--code',
        project.path,
      ]);
      expect(code, 1);
      expect((jsonDecode(out) as Map)['error'], 'sw_mismatch');
    });

    test(
      'the old handoff flag is no exemption: it is an unknown option',
      () async {
        writeVersion('9.9.9\n');
        final (code, out, err) = await run([
          '--project',
          project.path,
          'vcs',
          '--args-stdin',
        ]);
        expect(code, 2);
        expect(out, '');
        expect(err, contains('unknown option: --args-stdin'));
      },
    );

    test('two leading --project options are a usage stop, exit 2', () async {
      final (code, out, err) = await run([
        '--project',
        'a',
        '--project',
        'b',
        'vcs',
        'state',
      ]);
      expect(code, 2);
      expect(out, isEmpty);
      expect(err, contains('--project'));
    });

    test('--project without a value or with an empty one is a usage stop, '
        'exit 2', () async {
      for (final args in [
        ['--project'],
        ['--project', '', 'vcs', 'state'],
        ['--project=', 'vcs', 'state'],
      ]) {
        final (code, out, err) = await run(args);
        expect(code, 2, reason: '$args');
        expect(out, isEmpty);
        expect(err, contains('--project needs a value'));
      }
    });

    test('undo-archive-plan skips the entry check: its own options come '
        'first', () async {
      writeVersion('9.9.9\n');
      for (final args in [
        ['--project', project.path, 'finish', 'undo-archive-plan'],
        [
          '--project',
          project.path,
          'finish',
          '--dir',
          project.path,
          'undo-archive-plan',
          '--bogus',
          '1',
        ],
      ]) {
        final (code, out, _) = await run(args);
        expect(code, 2, reason: '$args $out');
        expect((jsonDecode(out) as Map)['error'], 'usage');
      }
    });

    test('every other finish form keeps the entry check', () async {
      writeVersion('9.9.9\n');
      for (final args in [
        ['--project', project.path, 'finish', 'bogus'],
        ['--project', project.path, 'finish', '--dir', project.path],
        ['--project', project.path, 'finish', '--dir'],
        ['--project', project.path, 'finish', 'undo-step', 'check', 'index'],
        // a malformed leading part: a word before the subcommand
        ['--project', project.path, 'finish', 'x', 'undo-archive-plan'],
      ]) {
        final (code, out, _) = await run(args);
        expect(code, 1, reason: '$args $out');
        expect((jsonDecode(out) as Map)['error'], 'sw_mismatch');
      }
    });

    test('version and pr reviewers check no project version', () async {
      writeVersion('9.9.9\n');
      final (versionCode, versionOut, _) = await run([
        '--project',
        project.path,
        'version',
        '--json',
      ]);
      expect(versionCode, 0);
      expect(versionOut, contains('"version"'));
      final (_, reviewersOut, reviewersErr) = await run([
        '--project',
        project.path,
        'pr',
        'reviewers',
      ]);
      expect(reviewersOut + reviewersErr, isNot(contains('sw_mismatch')));
    });
  });
}
