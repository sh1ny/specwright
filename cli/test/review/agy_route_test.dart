import 'dart:convert';
import 'dart:io';

import 'package:path/path.dart' as p;
import 'package:specwright_cli/src/review/routes.dart';
import 'package:specwright_cli/src/review/stop.dart';
import 'package:test/test.dart';

Matcher _stopped(String error, String key) => isA<ReviewStop>()
    .having((e) => e.error, 'error', error)
    .having((e) => e.code, 'code', 1)
    .having((e) => e.message, 'message', contains(key));

void main() {
  late Directory work;
  late String prompt;

  setUp(() {
    work = Directory.systemTemp.createTempSync('sw-agy-route-');
    prompt = File(p.join(work.path, 'prompt.md')).absolute.path;
    File(prompt).writeAsStringSync('Review this change.\nLine 2.');
  });

  tearDown(() => work.deleteSync(recursive: true));

  group('agy route settings', () {
    test('agy rejects tools and disable route keys', () {
      expect(
        () => parseReviewRoutes({
          'agy': {
            'tools': ['read_file'],
          },
        }),
        throwsA(_stopped('bad_route_setting', 'review.routes.agy.tools')),
      );
      expect(
        () => parseReviewRoutes({
          'agy': {
            'disable': ['apps'],
          },
        }),
        throwsA(_stopped('bad_route_setting', 'review.routes.agy.disable')),
      );
    });

    test('agy refuses all 28 protected flags', () {
      const protectedFlags = [
        '-p',
        '--print',
        '--prompt',
        '-i',
        '--prompt-interactive',
        '--settings',
        '--dangerously-skip-permissions',
        '--mode',
        '--sandbox',
        '--add-dir',
        '--model',
        '--effort',
        '--agent',
        '-c',
        '--continue',
        '-r',
        '--conversation',
        '--resume',
        '--project',
        '--new-project',
        '--remote-agent',
        '--remote-control',
        '--input-format',
        '--output-format',
        '--json-schema',
        '--disable-slash-commands',
        '--log-file',
        '--print-timeout',
      ];
      for (final flag in protectedFlags) {
        expect(
          () => parseReviewRoutes({
            'agy': {
              'args': [flag],
            },
          }),
          throwsA(_stopped('route_setting_unsafe', flag)),
          reason: flag,
        );
        if (flag.startsWith('--')) {
          expect(
            () => parseReviewRoutes({
              'agy': {
                'args': ['$flag=value'],
              },
            }),
            throwsA(_stopped('route_setting_unsafe', flag)),
            reason: '$flag=value',
          );
        }
      }
      expect(
        () => parseReviewRoutes({
          'agy': {
            'args': ['--model', 'gemini-4-neon-medium'],
          },
        }),
        throwsA(
          isA<ReviewStop>().having(
            (e) => e.message,
            'message',
            contains('review.models.<route>'),
          ),
        ),
      );
      expect(
        () => parseReviewRoutes({
          'agy': {
            'args': ['--effort', 'high'],
          },
        }),
        throwsA(
          isA<ReviewStop>().having(
            (e) => e.message,
            'message',
            contains('review.thinking.<route>'),
          ),
        ),
      );
    });

    test('agyVersionSupported enforces >= 1.5.21 floor', () {
      expect(agyMinVersion, '1.5.21');
      for (final ok in ['1.5.21', '1.5.22', '1.6.0', '2.0.0', 'agy/1.5.21', 'v1.5.21']) {
        expect(agyVersionSupported(ok), isTrue, reason: ok);
      }
      for (final bad in ['1.5.20', '1.5.19', '1.4.99', '0.9.0', '1.5.21-rc.1', 'unknown', '']) {
        expect(agyVersionSupported(bad), isFalse, reason: bad);
      }
    });
  });

  group('agy command builder', () {
    test('agy command includes fixed isolation flags and deny settings', () {
      final checkout = p.join(work.path, 'checkout');
      final store = p.join(work.path, 'store');
      final schemaPath = p.join(work.path, 'schema.json');
      File(schemaPath).writeAsStringSync('{"type":"object"}');

      final built = buildReviewCommand(
        route: 'agy',
        executable: 'agy',
        config: parseReviewRoutes({
          'agy': {
            'args': ['--verbose'],
          },
        })['agy']!,
        kind: 'preship',
        workDir: work,
        promptPath: prompt,
        model: 'gemini-4-neon-medium',
        thinking: 'high',
        schemaPath: schemaPath,
        allowedDirs: [checkout, store],
      );

      expect(
        built.argv,
        containsAllInOrder([
          'agy',
          '--input-format',
          'stream-json',
          '--output-format',
          'stream-json',
          '--disable-slash-commands',
        ]),
      );
      expect(built.argv, containsAllInOrder(['--add-dir', checkout]));
      expect(built.argv, containsAllInOrder(['--add-dir', store]));
      expect(built.argv, containsAllInOrder(['--json-schema', schemaPath]));
      expect(built.argv, containsAllInOrder(['--model', 'gemini-4-neon-medium']));
      expect(built.argv, containsAllInOrder(['--effort', 'high']));
      expect(built.argv.last, '--verbose');

      final settingsIdx = built.argv.indexOf('--settings');
      expect(settingsIdx, greaterThan(0));
      final settingsPath = built.argv[settingsIdx + 1];
      expect(p.isWithin(work.path, settingsPath), isTrue);
      final settingsJson =
          jsonDecode(File(settingsPath).readAsStringSync()) as Map<String, Object?>;
      final perms = settingsJson['permissions'] as Map<String, Object?>;
      expect(perms['deny'], agyDefaultDeny);
      expect(
        agyDefaultDeny,
        equals([
          'write_file(*)',
          'command(*)',
          'read_url(*)',
          'execute_url(*)',
          'download_url(*)',
          'mcp(*)',
        ]),
      );

      expect(built.stdinPath, isNotNull);
      expect(p.isWithin(work.path, built.stdinPath!), isTrue);
      final stdinLines = File(built.stdinPath!).readAsLinesSync();
      expect(stdinLines, hasLength(1));
      final event = jsonDecode(stdinLines.single) as Map<String, Object?>;
      expect(event['event'], 'user');
      expect(
        (event['message'] as Map<String, Object?>)['content'],
        'Review this change.\nLine 2.',
      );
    });

    test('agy design command omits --json-schema, --model, and --effort when unset', () {
      final built = buildReviewCommand(
        route: 'agy',
        executable: 'agy',
        config: parseReviewRoutes(null)['agy']!,
        kind: 'design',
        workDir: work,
        promptPath: prompt,
        allowedDirs: [work.path],
      );
      expect(built.argv, isNot(contains('--json-schema')));
      expect(built.argv, isNot(contains('--model')));
      expect(built.argv, isNot(contains('--effort')));
    });
  });
}
