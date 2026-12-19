// Route probes through the probe-runner seam (design D6): each test answers
// `select` and `run` probes with a BoundedResult, so deadlines, failed starts
// and held pipes are tested without starting or waiting for anything.
import 'dart:convert';
import 'dart:io';

import 'package:path/path.dart' as p;
import 'package:specwright_cli/src/process/bounded_run.dart';
import 'package:specwright_cli/src/process/limit_line.dart';
import 'package:specwright_cli/src/process/limits.dart';
import 'package:specwright_cli/src/process/resolve.dart';
import 'package:specwright_cli/src/review/routes.dart';
import 'package:specwright_cli/src/review/run.dart';
import 'package:specwright_cli/src/review/stop.dart';
import 'package:test/test.dart';

/// One probe answer: [result] for a command whose arguments after the
/// executable equal [args] (`--version`, `models find ...`, ...).
typedef Answer = BoundedResult? Function(List<String> args, RunLimits limits);

BoundedResult ok(String stdout) =>
    BoundedResult(exitCode: 0, stdout: utf8.encode(stdout));

BoundedResult failed(int code, String stderr) =>
    BoundedResult(exitCode: code, stderr: utf8.encode(stderr));

const _models = '[{"selector": "provider/m"}]';

void main() {
  late Directory work;
  setUp(() => work = Directory.systemTemp.createTempSync('sw-route-probe-'));
  tearDown(() => work.deleteSync(recursive: true));

  /// Resolves `omp` to [ompPath], each reviewer CLI in [installed] to
  /// `/bin/<name>` and the other reviewer CLIs to nothing; any other tool (Git)
  /// is looked up as usual.
  CommandResolver resolver(String ompPath, Set<String> installed) =>
      (name, environment, {workingDirectory}) => name == 'omp'
      ? ompPath
      : installed.contains(name)
      ? '/bin/$name'
      : const {'codex', 'claude', 'agy'}.contains(name)
      ? null
      : resolveCommand(name, environment, workingDirectory: workingDirectory);

  /// A probe runner that answers `omp` from [omp] and every other CLI with a
  /// passing `--version`. [deadlines] records each probe's deadline.
  ProbeRunner runner(Answer omp, [Map<String, Duration>? deadlines]) =>
      (command, limits) async {
        final args = command.sublist(1);
        deadlines?[args.join(' ')] = limits.deadline!;
        final isOmp =
            !command.first.startsWith('/bin/') || command.first == '/bin/omp';
        if (isOmp) {
          final answer = omp(args, limits);
          if (answer != null) return answer;
          if (args.first == '--version') return ok('omp/$ompMinVersion\n');
          return ok(_models);
        }
        return ok('${command.first} 1.0.0\n');
      };

  String settings(String order, {String model = 'provider/m'}) {
    final file = File('${work.path}/specwright.yaml')
      ..writeAsStringSync(
        'review:\n  order: [$order]\n  models:\n    omp: "$model"\n',
      );
    return file.path;
  }

  /// `select`'s skip reasons by route, whether it selects a route or stops.
  Future<(String?, Map<String, String>, ReviewStop?)> select(
    ProbeRunner probes, {
    String order = 'omp',
    String ompPath = '/bin/omp',
    Set<String> installed = const {},
    String runtime = 'claude',
    String model = 'provider/m',
  }) async {
    Map<String, Object?> out;
    ReviewStop? stop;
    try {
      out = await runReviewOperation(
        argv: [
          'select',
          '--runtime',
          runtime,
          '--settings',
          settings(order, model: model),
        ],
        resolve: resolver(ompPath, installed),
        probeRunner: probes,
      );
    } on ReviewStop catch (e) {
      stop = e;
      out = e.extra;
    }
    final reasons = {
      for (final item in (out['skipped'] as List<Object?>? ?? const []))
        (item! as Map)['route'] as String: (item as Map)['reason'] as String,
    };
    return (out['route'] as String?, reasons, stop);
  }

  String prefix(String probe, String path) => 'probe failed: $probe ($path): ';

  group('deadlines (D4)', () {
    test('a 12 s models find is waited for and omp selected', () async {
      final deadlines = <String, Duration>{};
      final (route, _, _) = await select(
        runner((args, limits) {
          if (args.first != 'models') return null;
          // a catalog refresh of 12 s ends before a deadline that allows it
          return limits.deadline! >= const Duration(seconds: 12)
              ? ok(_models)
              : const BoundedResult(limit: BoundedLimit.deadlineExceeded);
        }, deadlines),
      );
      expect(route, 'omp');
      expect(deadlines['--version'], const Duration(seconds: 10));
      expect(deadlines['models find m --json'], const Duration(seconds: 60));
    });

    test(
      'a models find past 60 s names the deadline, never exited 127',
      () async {
        final (_, reasons, _) = await select(
          runner(
            (args, _) => args.first == 'models'
                ? const BoundedResult(limit: BoundedLimit.deadlineExceeded)
                : null,
          ),
        );
        expect(
          reasons['omp'],
          '${prefix('omp models find', '/bin/omp')}took longer than 60s',
        );
        expect(reasons['omp'], isNot(contains('127')));
      },
    );

    test('the role probe has the model deadline too', () async {
      final deadlines = <String, Duration>{};
      await select(runner((_, _) => null, deadlines), model: '@default');
      expect(
        deadlines['config get modelRoles --json'],
        const Duration(seconds: 60),
      );
    });
  });

  group('agy models (D4)', () {
    /// `select` with an approved `agy` first in the order, its probes answered
    /// by [models]; returns the route, agy's skip reason, each deadline and
    /// the path the agy probes ran.
    Future<(String?, String?, Map<String, Duration>, String?)> selectAgy(
      BoundedResult models,
    ) async {
      final agy = File(p.join(work.path, 'agy'))..writeAsStringSync('');
      final config = File('${work.path}/operator.yaml')
        ..writeAsStringSync(
          "review:\n  routes:\n    agy:\n      executable: '${agy.path}'\n",
        );
      final deadlines = <String, Duration>{};
      String? ran;
      Map<String, Object?> out;
      try {
        out = await runReviewOperation(
          argv: [
            'select',
            '--runtime',
            'claude',
            '--settings',
            settings('agy, codex'),
          ],
          environment: {
            ...Platform.environment,
            'SPECWRIGHT_REVIEW_CONFIG': config.path,
          },
          resolve: (name, environment, {workingDirectory}) =>
              p.basename(name) == 'agy' || name == 'codex' ? name : null,
          probeRunner: (command, limits) async {
            final args = command.sublist(1);
            deadlines['${p.basename(command.first) == 'agy' ? 'agy' : command.first} '
                    '${args.join(' ')}'] =
                limits.deadline!;
            if (p.basename(command.first) != 'agy') return ok('codex 1.0.0\n');
            ran = command.first;
            return args.first == '--version'
                ? ok('agy/$agyMinVersion\n')
                : models;
          },
        );
      } on ReviewStop catch (e) {
        out = e.extra;
      }
      final reason = [
        for (final item in (out['skipped'] as List<Object?>? ?? const []))
          if ((item! as Map)['route'] == 'agy')
            (item as Map)['reason'] as String,
      ].firstOrNull;
      return (out['route'] as String?, reason, deadlines, ran);
    }

    test('agy models has the 60 s model deadline', () async {
      final (route, _, deadlines, _) = await selectAgy(
        ok('gemini-x\tGemini\n'),
      );
      expect(route, 'agy');
      expect(deadlines['agy --version'], const Duration(seconds: 10));
      expect(deadlines['agy models'], const Duration(seconds: 60));
    });

    test('an empty model list names the path', () async {
      final (route, reason, _, ran) = await selectAgy(ok(''));
      expect(route, 'codex');
      expect(reason, '${prefix('agy models', ran!)}returned no models');
    });
  });

  group('failure causes (D5)', () {
    test('a helper start error reads could not start, no exit code', () async {
      final (_, reasons, _) = await select(
        runner(
          (args, _) => args.first == 'models'
              ? const BoundedResult(startError: 'helper missing')
              : null,
        ),
      );
      expect(
        reasons['omp'],
        '${prefix('omp models find', '/bin/omp')}could not start: helper missing',
      );
    });

    test(
      'a helper ending without an exit status names it, no exit code',
      () async {
        final (_, reasons, _) = await select(
          runner(
            (args, _) => args.first == 'models'
                ? const BoundedResult(exitCode: 127, helperExited: true)
                : null,
          ),
        );
        expect(
          reasons['omp'],
          '${prefix('omp models find', '/bin/omp')}'
          "the launch helper ended without the probe's exit status",
        );
      },
    );

    test('a short stderr line ends the reason', () async {
      final (_, reasons, _) = await select(
        runner(
          (args, _) => args.first == 'models'
              ? failed(3, 'warming up\ncatalog locked\n\n')
              : null,
        ),
      );
      expect(
        reasons['omp'],
        '${prefix('omp models find', '/bin/omp')}exited 3: catalog locked',
      );
    });

    test('a held pipe after exit 0 rejects the model list', () async {
      final (route, reasons, _) = await select(
        runner(
          (args, _) => args.first == 'models'
              ? BoundedResult(
                  exitCode: 0,
                  pipesHeld: true,
                  stdout: utf8.encode(_models),
                )
              : null,
        ),
      );
      expect(route, isNot('omp'));
      expect(
        reasons['omp'],
        '${prefix('omp models find', '/bin/omp')}'
        'exited, but a process it started kept its output open',
      );
    });
  });

  group('bounded fields (C4)', () {
    test(
      'a long stderr line is cut to 200 with control characters replaced',
      () async {
        final line = 'a\u001b[31m${'x' * 4990}\tend';
        final (_, reasons, _) = await select(
          runner((args, _) => args.first == 'models' ? failed(3, line) : null),
        );
        final reason = reasons['omp']!;
        final head = '${prefix('omp models find', '/bin/omp')}exited 3: ';
        expect(reason, startsWith(head));
        final field = reason.substring(head.length);
        expect(field.length, lessThanOrEqualTo(200));
        expect(field, startsWith('a [31m'));
        expect(field, contains('...'));
        expect(field, endsWith('x end'));
        expect(reason, isNot(matches(RegExp(r'[\x00-\x1f\x7f]'))));
      },
    );

    test('a long path and a long stderr line keep exited 3', () async {
      final path = '/${'p' * 299}';
      final line = '${'s' * 4996}tail';
      final (_, reasons, _) = await select(
        runner((args, _) => args.first == 'models' ? failed(3, line) : null),
        ompPath: path,
      );
      final match = RegExp(
        r'^probe failed: omp models find \((.*)\): exited 3: (.*)$',
      ).firstMatch(reasons['omp']!)!;
      expect(match.group(1)!.length, lessThanOrEqualTo(120));
      expect(match.group(1), startsWith('/ppp'));
      expect(match.group(1), contains('...'));
      expect(match.group(2)!.length, lessThanOrEqualTo(200));
      expect(match.group(2), endsWith('stail'));
    });

    test('a 1,000-character path keeps exited 127 and both ends of the helper line', () async {
      final path = '/${'q' * 999}';
      final line = 'bounded: cannot start $path: access denied';
      final (_, reasons, _) = await select(
        runner((args, _) => args.first == 'models' ? failed(127, line) : null),
        ompPath: path,
      );
      final match = RegExp(
        r'^probe failed: omp models find \((.*)\): exited 127: (.*)$',
      ).firstMatch(reasons['omp']!)!;
      expect(match.group(1)!.length, lessThanOrEqualTo(120));
      expect(match.group(2)!.length, lessThanOrEqualTo(200));
      expect(match.group(2), startsWith('bounded: cannot start'));
      expect(match.group(2), endsWith('access denied'));
    });

    test('an oversized version line is cut and ends with the floor', () async {
      final line = 'v' * 5000;
      final (_, reasons, _) = await select(
        runner((args, _) => args.first == '--version' ? ok('$line\n') : null),
      );
      final reason = reasons['omp']!;
      expect(reason, startsWith('version v'));
      expect(reason, endsWith(' is below required $ompMinVersion'));
      final field = reason.substring(
        'version '.length,
        reason.length - ' is below required $ompMinVersion'.length,
      );
      expect(field.length, lessThanOrEqualTo(200));
    });

    test(
      'an oversized parsed version is cut and ends with the floor',
      () async {
        final (_, reasons, _) = await select(
          runner(
            (args, _) => args.first == '--version'
                ? ok('omp/18.18.0+${'a' * 5000}\n')
                : null,
          ),
        );
        final reason = reasons['omp']!;
        expect(reason, startsWith('version 18.18.0+'));
        expect(reason, endsWith(' is below required $ompMinVersion'));
        expect(
          reason.length,
          lessThanOrEqualTo(
            'version '.length +
                200 +
                ' is below required $ompMinVersion'.length,
          ),
        );
      },
    );
  });

  group('unusable routes (D1, D2)', () {
    test(
      'antigravity host: an unusable omp stops with reviewer_unavailable',
      () async {
        final (route, reasons, stop) = await select(
          runner(
            (args, _) => args.first == 'models'
                ? const BoundedResult(limit: BoundedLimit.deadlineExceeded)
                : null,
          ),
          order: 'agy, omp',
          runtime: 'agy',
        );
        expect(stop?.error, 'reviewer_unavailable');
        expect(stop?.message, contains('omp'));
        expect(stop?.message, contains('took longer than 60s'));
        expect(route, isNull);
        expect(reasons['agy'], 'current runtime');
      },
    );

    test('an absent route between the unusable and the chosen one adds '
        'no warning clause', () async {
      final out = await runReviewOperation(
        argv: [
          'select',
          '--runtime',
          'claude',
          '--settings',
          settings('omp, claude, codex'),
        ],
        resolve: resolver('/bin/omp', {'claude', 'codex'}),
        probeRunner: runner(
          (args, _) => args.first == 'models'
              ? const BoundedResult(limit: BoundedLimit.deadlineExceeded)
              : null,
        ),
      );
      expect(out['route'], 'codex');
      expect(
        out['warning'],
        'omp could not be used '
        '(${prefix('omp models find', '/bin/omp')}took longer than 60s); '
        'using codex, the next route in review.order',
      );
    });
  });

  group('explicit run (version-floor stop)', () {
    test('explicit omp run: a helper start error is omp_too_old with could not start', () async {
      final settingsPath = File('${work.path}/specwright.yaml')
        ..writeAsStringSync('');
      final promptFile = File('${work.path}/design.md')
        ..writeAsStringSync('review the design\n');
      await expectLater(
        runReviewOperation(
          argv: [
            'run',
            '--kind',
            'design',
            '--route',
            'omp',
            '--out',
            '${work.path}/review.md',
            '--change',
            'demo-change',
            '--prompt-file',
            promptFile.path,
            '--settings',
            settingsPath.path,
          ],
          resolve: resolver('/bin/omp', const {}),
          probeRunner: runner(
            (args, _) => args.first == '--version'
                ? const BoundedResult(startError: 'helper missing')
                : null,
          ),
        ),
        throwsA(
          isA<ReviewStop>()
              .having((e) => e.error, 'error', 'omp_too_old')
              .having(
                (e) => e.message,
                'message',
                contains(
                  '${prefix('--version', '/bin/omp')}could not start: helper missing',
                ),
              )
              .having((e) => e.message, 'message', isNot(contains('unknown'))),
        ),
      );
      expect(File('${work.path}/review.md').existsSync(), isFalse);
    });
  });
}
