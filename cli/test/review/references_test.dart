import 'dart:io';
import 'dart:isolate';

import 'package:specwright_cli/src/fs/link.dart';
import 'package:specwright_cli/src/review/references.g.dart';
import 'package:test/test.dart';

import '../../tool/references.dart';

// Run from cli/, as `dart test` does: the checkout is its parent.
final Directory _tree = Directory.current.parent;

const _brief = '# Review brief\nRésumé\n';
const _schema = '{"type":"object"}\n';

File _output(Directory tree) =>
    File('${tree.path}/cli/lib/src/review/references.g.dart');

Future<void> _startWriter(String path, SendPort ready) => Isolate.run(() async {
  final start = ReceivePort();
  ready.send(start.sendPort);
  await start.first;
  writeReferences(Directory(path));
});

void main() {
  test('built-in references equal skills/specwright-review/references', () {
    expect(reviewBrief, readReference(_tree, 'brief.md'));
    expect(findingsSchema, readReference(_tree, 'findings.schema.json'));
  });

  test('the committed file is what the build tool generates', () {
    final generated = File('${_tree.path}/cli/lib/src/review/references.g.dart')
        .readAsStringSync()
        .replaceAll('\r\n', '\n');
    expect(
      generated,
      renderReferences(
        brief: readReference(_tree, 'brief.md'),
        schema: readReference(_tree, 'findings.schema.json'),
      ),
    );
  });

  test('reviewBrief carries constraint C4 as its doc comment', () {
    final generated = File('${_tree.path}/cli/lib/src/review/references.g.dart')
        .readAsStringSync()
        .replaceAll('\r\n', '\n');
    expect(
      generated,
      contains(
        '/// C4: The built-in brief and schema must equal\n'
        '/// `skills/specwright-review/references/`; the drift test guards it.\n'
        'const String reviewBrief =',
      ),
    );
  });

  group('reference generation', () {
    late Directory tree;
    late File output;
    final rendered = renderReferences(brief: _brief, schema: _schema);

    setUp(() {
      tree = Directory.systemTemp.createTempSync('sw-references-');
      addTearDown(() => tree.deleteSync(recursive: true));
      final sources = Directory(
        '${tree.path}/skills/specwright-review/references',
      )..createSync(recursive: true);
      File('${sources.path}/brief.md').writeAsStringSync(_brief);
      File('${sources.path}/findings.schema.json').writeAsStringSync(_schema);
      output = _output(tree);
    });

    File linkOutput(String contents) {
      output
        ..createSync(recursive: true)
        ..writeAsStringSync(contents);
      final linked = File('${tree.path}/prior');
      hardLink(output.path, linked.path);
      return linked;
    }

    for (final (label, eol) in [('LF', '\n'), ('CRLF', '\r\n')]) {
      test('matching $label output stays untouched', () {
        final linked = linkOutput(rendered.replaceAll('\n', eol));
        final before = output.readAsBytesSync();
        final timestamp = DateTime.utc(2000, 1, 1);
        output.setLastModifiedSync(timestamp);

        writeReferences(tree);

        expect(output.readAsBytesSync(), before);
        expect(output.lastModifiedSync().toUtc(), timestamp);
        expect(
          FileSystemEntity.identicalSync(output.path, linked.path),
          isTrue,
        );
      });
    }

    test('changed output replaces the old file', () {
      const stale = 'stale output\n';
      final old = linkOutput(stale);
      var observedPublication = false;

      writeReferences(
        tree,
        renameOutput: (staged, destination) {
          expect(destination.readAsStringSync(), stale);
          expect(staged.readAsStringSync(), rendered);
          staged.renameSync(destination.path);
          expect(destination.readAsStringSync(), rendered);
          observedPublication = true;
        },
      );

      expect(output.readAsStringSync(), rendered);
      expect(old.readAsStringSync(), stale);
      expect(observedPublication, isTrue);
      expect(output.parent.listSync(), hasLength(1));
    });

    test('missing output is generated', () {
      writeReferences(tree);

      expect(output.readAsStringSync(), rendered);
    });

    test('Windows retries a refused output comparison', () {
      final linked = linkOutput(rendered);
      var attempts = 0;

      writeReferences(
        tree,
        readOutput: (file) {
          if (attempts++ == 0) {
            throw FileSystemException(
              'Read failed',
              file.path,
              const OSError('Sharing violation', 32),
            );
          }
          return file.readAsBytesSync();
        },
      );

      expect(attempts, 2);
      expect(output.readAsStringSync(), rendered);
      expect(FileSystemEntity.identicalSync(output.path, linked.path), isTrue);
    }, skip: Platform.isWindows ? false : 'Windows sharing errors only');

    test('concurrent generators publish complete output', () async {
      final old = linkOutput('prior generated output\n');
      final ready = ReceivePort();
      addTearDown(ready.close);
      const count = 4;
      final starts = ready.cast<SendPort>().take(count).toList();
      final writers = [
        for (var i = 0; i < count; i++) _startWriter(tree.path, ready.sendPort),
      ];
      await Future.wait<void>([
        starts.then((ports) {
          for (final port in ports) {
            port.send(null);
          }
        }),
        ...writers,
      ], eagerError: true);

      expect(output.readAsStringSync(), rendered);
      expect(old.readAsStringSync(), 'prior generated output\n');
      expect(output.parent.listSync(), hasLength(1));
    }, timeout: const Timeout(Duration(minutes: 5)));
  });
}
