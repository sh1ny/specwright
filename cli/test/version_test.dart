import 'package:specwright_cli/src/cli.dart';
import 'package:specwright_cli/src/commands/version.dart';
import 'package:test/test.dart';

void main() {
  group('versionReport', () {
    test('has the version and the interface', () {
      expect(versionReport(version: '1.2.3'), {
        'version': '1.2.3',
        'interface': interfaceVersion,
      });
    });

    test('the interface is 3 (design D10 of fix-sw-port-gaps)', () {
      expect(interfaceVersion, 3);
      expect(versionReport(version: '1.2.3')['interface'], 3);
    });

    test('defaults to 0.0.0-dev when no SW_VERSION is defined', () {
      expect(buildVersion, '0.0.0-dev');
    });
  });

  group('runCli', () {
    Future<(int, String, String)> run(List<String> args) async {
      final out = StringBuffer();
      final err = StringBuffer();
      final code = await runCli(args, out: out, err: err);
      return (code, out.toString(), err.toString());
    }

    test('version --json prints one JSON object and exits 0', () async {
      final (code, out, err) = await run(['version', '--json']);
      expect(code, 0);
      expect(out, '{"version":"0.0.0-dev","interface":3}\n');
      expect(err, isEmpty);
    });

    test('plain version prints the same JSON', () async {
      final (code, out, _) = await run(['version']);
      expect(code, 0);
      expect(out, '{"version":"0.0.0-dev","interface":3}\n');
    });

    test('top-level usage lists the release commands', () async {
      final (code, _, err) = await run([]);
      expect(code, 2);
      final releaseLine = err
          .split('\n')
          .singleWhere((line) => line.trimLeft().startsWith('release '));
      for (final command in [
        'bump',
        'check',
        'prepare',
        'ship',
        'status',
        'prove-main',
        'untagged',
        'publish',
        'notes',
      ]) {
        expect(releaseLine, contains(command));
      }
    });

    for (final args in [
      <String>[],
      ['frobnicate'],
      ['version', '--bogus'],
    ]) {
      test('$args prints usage naming the commands and exits 2', () async {
        final (code, out, err) = await run(args);
        expect(code, 2);
        expect(out, isEmpty);
        expect(err, startsWith('usage: sw'));
        expect(err, contains('version'));
        expect(err, contains('run'));
      });
    }
  });
}
