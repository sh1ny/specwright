import 'dart:io';

import '../../../bin/sw.dart' as sw;

Future<void> main(List<String> args) async {
  if (args.isNotEmpty && args.first == 'update') {
    stdout.writeln('ready');
    await stdout.flush();
    await stdin.drain<void>();
  }
  await sw.main(args);
}
