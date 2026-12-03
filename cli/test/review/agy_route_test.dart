import 'dart:convert';
import 'dart:io';

import 'package:path/path.dart' as p;
import 'package:specwright_cli/src/review/routes.dart';
import 'package:specwright_cli/src/review/run.dart';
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
      for (final ok in [
        '1.5.21',
        '1.5.22',
        '1.6.0',
        '2.0.0',
        'agy/1.5.21',
        'v1.5.21',
      ]) {
        expect(agyVersionSupported(ok), isTrue, reason: ok);
      }
      for (final bad in [
        '1.5.20',
        '1.5.19',
        '1.4.99',
        '0.9.0',
        '1.5.21-rc.1',
        'unknown',
        '',
      ]) {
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
      expect(
        built.argv,
        containsAllInOrder(['--model', 'gemini-4-neon-medium']),
      );
      expect(built.argv, containsAllInOrder(['--effort', 'high']));
      expect(built.argv.last, '--verbose');

      final settingsIdx = built.argv.indexOf('--settings');
      expect(settingsIdx, greaterThan(0));
      final settingsPath = built.argv[settingsIdx + 1];
      expect(p.isWithin(work.path, settingsPath), isTrue);
      final settingsJson = jsonDecode(
        File(settingsPath).readAsStringSync(),
      ) as Map<String, Object?>;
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

  group('agy config, probe parsing, and stream tool gate', () {
    test('unset review.order keeps [codex, claude, omp] while explicit agy is accepted', () {
      final defaultCfg = ReviewConfig(const {});
      expect(defaultCfg.order(), equals(['codex', 'claude', 'omp']));

      final agyCfg = ReviewConfig(const {
        'order': ['agy', 'claude'],
      });
      expect(agyCfg.order(), equals(['agy', 'claude']));
    });

    test(
      'parseAgyModelsOutput extracts model slugs and handles empty stdout',
      () {
        expect(parseAgyModelsOutput(''), isEmpty);
        expect(parseAgyModelsOutput('   \n\n'), isEmpty);
        expect(
          parseAgyModelsOutput(
            'gemini-4-neon-medium\tGemini 4 Neon (Medium)\n'
            'claude-opus-5-5-medium\tClaude Opus 5.5 (Medium)\n',
          ),
          equals({'gemini-4-neon-medium', 'claude-opus-5-5-medium'}),
        );
      },
    );

    test('agyNonGeminiWarning warns only for configured non-Gemini models', () {
      expect(agyNonGeminiWarning(null), isNull);
      expect(agyNonGeminiWarning(''), isNull);
      expect(agyNonGeminiWarning('gemini-4-neon-medium'), isNull);
      expect(agyNonGeminiWarning('Gemini-4-Neon'), isNull);
      expect(
        agyNonGeminiWarning('claude-opus-5-5-medium'),
        allOf(contains('claude-opus-5-5-medium'), contains('cross-model')),
      );
    });

    test('AgyStreamScanner allows read-only tools and counts deny-rule TOOL_ERRORs', () {
      final scanner = AgyStreamScanner();
      final lines = [
        jsonEncode({
          'event': 'init',
          'init': {'model': 'gemini-4-neon-medium'},
        }),
        for (final tool in [
          'read_file',
          'view_file',
          'grep_search',
          'find_by_name',
          'list_dir',
          'list_permissions',
          'finish',
        ])
          jsonEncode({
            'event': 'step_update',
            'step_update': {
              'step_index': 1,
              'state': 'DONE',
              'step_type': 'tool',
              'tool_name': tool,
            },
          }),
        jsonEncode({
          'event': 'step_update',
          'step_update': {
            'step_index': 5,
            'state': 'ACTIVE',
            'step_type': 'tool',
            'tool_name': 'run_command',
          },
        }),
        jsonEncode({
          'event': 'step_update',
          'step_update': {
            'step_index': 5,
            'state': 'ERROR',
            'step_type': 'tool',
            'tool_name': 'run_command',
            'tool_info': {
              'name': 'run_command',
              'error': {
                'type': 'TOOL_ERROR',
                'message': 'permission check failed for command "echo hi": Permission denied for command(echo hi). Matches user-configured deny rule.',
              },
            },
          },
        }),
        jsonEncode({
          'event': 'result',
          'result': {
            'status': 'SUCCESS',
            'response': 'VERDICT: APPROVE\nCHANGES_APPLIED: n/a\n',
          },
        }),
      ];
      scanner.add(utf8.encode('${lines.join('\n')}\n'));
      scanner.finish();
      expect(scanner.model, 'gemini-4-neon-medium');
      expect(scanner.deniedAttempts, 1);
      expect(scanner.result?['status'], 'SUCCESS');
    });

    test('AgyStreamScanner throws immediately on uncovered non-read-only tool step', () {
      final scanner = AgyStreamScanner();
      expect(
        () => scanner.add(
          utf8.encode(
            '${jsonEncode({
              'event': 'step_update',
              'step_update': {'step_index': 4, 'state': 'ACTIVE', 'step_type': 'tool', 'tool_name': 'search_web'},
            })}\n',
          ),
        ),
        throwsA(
          isA<AgyToolGateError>().having((e) => e.tool, 'tool', 'search_web'),
        ),
      );

      final spoofed = AgyStreamScanner();
      expect(
        () => spoofed.add(
          utf8.encode(
            '${jsonEncode({
              'event': 'step_update',
              'step_update': {
                'step_index': 5,
                'state': 'ERROR',
                'step_type': 'tool',
                'tool_name': 'list_resources',
                'tool_info': {
                  'name': 'list_resources',
                  'error': {'type': 'TOOL_ERROR', 'message': 'Matches user-configured deny rule'},
                },
              },
            })}\n',
          ),
        ),
        throwsA(
          isA<AgyToolGateError>().having(
            (e) => e.tool,
            'tool',
            'list_resources',
          ),
        ),
      );
    });

    test('AgyStreamScanner rejects non-deny ERROR, unrecognised step_type, and non-terminal tool at EOF', () {
      final nonDeny = AgyStreamScanner();
      expect(
        () => nonDeny.add(
          utf8.encode(
            '${jsonEncode({
              'event': 'step_update',
              'step_update': {
                'step_index': 2,
                'state': 'ERROR',
                'step_type': 'tool',
                'tool_name': 'run_command',
                'tool_info': {
                  'name': 'run_command',
                  'error': {'type': 'TOOL_ERROR', 'message': 'Permission denied by OS'},
                },
              },
            })}\n',
          ),
        ),
        throwsA(
          isA<AgyToolGateError>().having((e) => e.tool, 'tool', 'run_command'),
        ),
      );

      final badType = AgyStreamScanner();
      expect(
        () => badType.add(
          utf8.encode(
            '${jsonEncode({
              'event': 'step_update',
              'step_update': {'step_index': 3, 'state': 'DONE', 'step_type': 'custom_tool', 'tool_name': 'search_web'},
            })}\n',
          ),
        ),
        throwsA(isA<AgyToolGateError>()),
      );

      final nonTerminal = AgyStreamScanner();
      nonTerminal.add(
        utf8.encode(
          '${jsonEncode({
            'event': 'step_update',
            'step_update': {'step_index': 5, 'state': 'ACTIVE', 'step_type': 'tool', 'tool_name': 'run_command'},
          })}\n',
        ),
      );
      expect(
        () => nonTerminal.finish(),
        throwsA(
          isA<AgyToolGateError>().having((e) => e.tool, 'tool', 'run_command'),
        ),
      );
    });

    test('agyWorkspaceExecConfig detects workspace hooks, plugins, and MCP configs only', () {
      final root = Directory.systemTemp.createTempSync('agy-hooks-unit-');
      addTearDown(() {
        if (root.existsSync()) root.deleteSync(recursive: true);
      });

      final clean = Directory(p.join(root.path, 'clean'))..createSync();
      Directory(p.join(clean.path, '.agents', 'skills', 'demo'))
          .createSync(recursive: true);
      File(p.join(clean.path, '.agents', 'skills', 'demo', 'SKILL.md'))
          .writeAsStringSync('# skill\n');
      Directory(p.join(clean.path, '.agents', 'plugins'))
          .createSync(recursive: true);
      expect(agyWorkspaceExecConfig([clean.path]), isNull);

      final withHooks = Directory(p.join(root.path, 'with-hooks'))
        ..createSync();
      Directory(p.join(withHooks.path, '.agents')).createSync(recursive: true);
      File(p.join(withHooks.path, '.agents', 'hooks.json'))
          .writeAsStringSync('{"hooks":{}}\n');
      expect(
        agyWorkspaceExecConfig([clean.path, withHooks.path]),
        '.agents/hooks.json',
      );

      final withMcp = Directory(p.join(root.path, 'with-mcp'))..createSync();
      Directory(p.join(withMcp.path, '.agents')).createSync(recursive: true);
      File(p.join(withMcp.path, '.agents', 'mcp_config.json'))
          .writeAsStringSync('{"mcpServers":{}}\n');
      expect(agyWorkspaceExecConfig([withMcp.path]), '.agents/mcp_config.json');

      final withPluginsJson = Directory(p.join(root.path, 'with-plugins-json'))
        ..createSync();
      Directory(p.join(withPluginsJson.path, '_agent'))
          .createSync(recursive: true);
      File(p.join(withPluginsJson.path, '_agent', 'plugins.json'))
          .writeAsStringSync('{}\n');
      expect(
        agyWorkspaceExecConfig([withPluginsJson.path]),
        '_agent/plugins.json',
      );

      final withPlugins = Directory(p.join(root.path, 'with-plugins'))
        ..createSync();
      Directory(p.join(withPlugins.path, '.agents', 'plugins', 'demo'))
          .createSync(recursive: true);
      File(
        p.join(withPlugins.path, '.agents', 'plugins', 'demo', 'plugin.json'),
      ).writeAsStringSync('{}\n');
      expect(agyWorkspaceExecConfig([withPlugins.path]), '.agents/plugins/');
    });
  });
}
