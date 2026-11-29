import 'dart:io';

import 'package:specwright_cli/src/update/file_ops.dart'
    show executableCopyCommand;

import '../../../bin/sw.dart' as sw;

Future<void> main(List<String> args) async {
  if (args.isNotEmpty && args.first == 'update') {
    stdout.writeln('ready');
    await stdout.flush();
    await stdin.drain<void>();
  }
  if (args.isNotEmpty && args.first == executableCopyCommand) {
    final port = Platform.environment['FAKE_SW_IMAGE_GATE'];
    if (port != null) {
      final gate = await Socket.connect(
        InternetAddress.loopbackIPv4,
        int.parse(port),
      );
      try {
        gate.writeln('ready');
        await gate.flush();
        if (await gate.expand((chunk) => chunk).first != 1) exit(2);
      } finally {
        gate.destroy();
      }
    }
  }
  await sw.main(args);
}
