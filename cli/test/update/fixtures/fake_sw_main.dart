// A stand-in for a downloaded sw: answers `version --json` as the file
// `fake_sw.txt` next to the executable says. Its first line is the mode:
// `print` (the rest of the file is written to stdout), `hang`, `big` (more
// than 1 MiB on stdout), `spew` (stderr without end) or `exit N`. Without
// that file, which a placed copy does not have, it reports FAKE_VERSION and
// FAKE_INTERFACE, compiled in with --define. See fake_sw.dart.
import 'dart:async';
import 'dart:convert';
import 'dart:ffi';
import 'dart:io';

import 'package:specwright_cli/src/update/file_ops.dart'
    show executableCopyCommand, runExecutableCopyChild;

const _version = String.fromEnvironment('FAKE_VERSION', defaultValue: '0.37.0');
const _interface = int.fromEnvironment('FAKE_INTERFACE', defaultValue: 1);

Future<void> main(List<String> args) async {
  if (args.isNotEmpty && args.first == executableCopyCommand) {
    final marker = Platform.environment['FAKE_SW_COPY_MARKER'];
    if (marker != null) File(marker).writeAsStringSync('copy started');
    if (Platform.environment.containsKey('FAKE_SW_COPY_OVERFLOW')) {
      stderr.write('fixture-private-diagnostic' * 1024);
      await stderr.flush();
      exit(1);
    }
    final status = runExecutableCopyChild(args.sublist(1), stderr);
    final gate = Platform.environment['FAKE_SW_COPY_GATE'];
    await stderr.flush();
    exit(status == 0 && gate != null ? await _gateCopy(args[2], gate) : status);
  }
  if (args.length == 2 && args[0] == '__hold-writer') {
    final writer = File(args[1]).openSync(mode: FileMode.append);
    try {
      stdout.writeln('ready');
      await stdout.flush();
      await stdin.drain<void>();
    } finally {
      writer.closeSync();
    }
    return;
  }
  final dir = File(Platform.resolvedExecutable).parent.path;
  final file = File('$dir/fake_sw.txt');
  final config = file.existsSync()
      ? file.readAsStringSync()
      : 'print\n{"version":"$_version","interface":$_interface}\n';
  final newline = config.indexOf('\n');
  final mode = (newline < 0 ? config : config.substring(0, newline)).trim();
  final rest = newline < 0 ? '' : config.substring(newline + 1);
  if (args.length != 2 || args[0] != 'version' || args[1] != '--json') {
    stderr.write('unexpected arguments: $args\n');
    exit(2);
  }
  if (mode == 'hang') {
    await Future<void>.delayed(const Duration(minutes: 5));
  } else if (mode == 'big') {
    stdout.write('x' * (1024 * 1024 + 10));
  } else if (mode == 'spew') {
    final chunk = List<int>.filled(64 * 1024, 0x78);
    while (true) {
      stderr.add(chunk);
      await stderr.flush();
    }
  } else if (mode.startsWith('exit ')) {
    exit(int.parse(mode.substring(5)));
  } else {
    stdout.write(rest);
  }
}

Future<int> _gateCopy(String target, String port) async {
  final peer = await Socket.connect(
    InternetAddress.loopbackIPv4,
    int.parse(port),
  );
  final commands = StreamIterator(
    utf8.decoder.bind(peer).transform(const LineSplitter()),
  );
  try {
    final writer = File(target).openSync(mode: FileMode.append);
    try {
      peer.writeln(target);
      await peer.flush();
      if (!await commands.moveNext() || commands.current != 'close') return 2;
    } finally {
      writer.closeSync();
    }
    // Keep the control socket open after the diagnostic pipes reach EOF.
    // Only the second control message lets this child exit.
    final close = DynamicLibrary.process()
        .lookupFunction<Int Function(Int), int Function(int)>('close');
    if (close(1) != 0 || close(2) != 0) return 2;
    peer.writeln('closed');
    await peer.flush();
    return await commands.moveNext() ? int.parse(commands.current) : 2;
  } finally {
    peer.destroy();
    await commands.cancel();
  }
}
