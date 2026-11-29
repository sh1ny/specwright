import 'dart:async';
import 'dart:io';

import 'package:specwright_cli/src/commands/pr.dart';
import 'package:specwright_cli/src/pr/context.dart';

/// Drives the native PR dispatcher from the Python transport eval.
/// The bounded peer exclusively owns its connection. Fire the live timer
/// after readiness and wait for peer EOF; do not release it on the passing
/// path. Local Git and jj peers must have no live timer before release.
///
/// Remove inherited network overrides and start the monotonic hang guard
/// before dispatch, outside the timer probe. Guard expiry or a bounded
/// result without manual expiry is a sticky failure. Check the stopwatch
/// again before accepting the result, even if the guard callback is late.
///
/// Before accepting either bounded result, the Python fixture checks
/// `auth token` followed by `api user`, with the expected cwd and token state
/// for each identity, in the fresh log captured at read readiness.
Future<void> main(List<String> args) async {
  final bounded = args[0] == 'bounded';
  final server = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
  final env = Map.of(Platform.environment)
    ..removeWhere((name, _) => name.startsWith('SPECWRIGHT_NET_'));
  Future<ServerSocket>? closing;
  Future<ServerSocket> closeListener() => closing ??= server.close();
  File(env['WF_TRANSPORT_PORT']!).writeAsStringSync('${server.port}');

  final timers = <Timer, void Function()>{};
  Socket? held;
  Future<void>? peerExit;
  String? failure;
  var reached = false;
  const hangGuard = Duration(minutes: 2);
  final clock = Stopwatch()..start();
  final guard = Timer(hangGuard, () {
    failure ??= 'transport fixture hung';
    unawaited(closeListener());
    held?.destroy();
  });
  server.listen((peer) {
    if (clock.elapsed >= hangGuard) failure ??= 'transport fixture hung';
    if (failure != null) {
      peer.destroy();
      return;
    }
    timers.removeWhere((timer, _) => !timer.isActive);
    if (!bounded) {
      reached = true;
      if (timers.isNotEmpty) failure = 'local VCS call had an active timer';
      unawaited(peer.close());
      unawaited(peer.drain<void>().whenComplete(peer.destroy));
      return;
    }
    if (reached || timers.length != 1) {
      failure = 'expected one active Git deadline at read readiness';
      peer.destroy();
      return;
    }
    reached = true;
    held = peer;
    peerExit = peer
        .drain<void>()
        .then(
          (_) {},
          onError: (Object error) {
            failure ??= 'transport peer did not close cleanly: $error';
          },
        )
        .whenComplete(peer.destroy);
    final timer = timers.keys.single;
    timer.cancel();
    timers.remove(timer)!();
  });

  int code;
  try {
    code = await runZoned(
      () => runPrCommand(
        args.sublist(2),
        writeOut: stdout.add,
        writeErr: stderr.add,
        context: () => PrContext(
          writeOut: stdout.add,
          writeErr: stderr.add,
          environment: env,
          helperCommand: [args[1], '__exec'],
        ),
      ),
      zoneSpecification: ZoneSpecification(
        createTimer: (_, parent, zone, duration, callback) {
          final timer = parent.createTimer(zone, duration, callback);
          timers[timer] = zone.bindCallback(callback);
          return timer;
        },
      ),
    );
    if (peerExit case final exit?) await exit;
    if (clock.elapsed >= hangGuard) failure ??= 'transport fixture hung';
    if (!reached) failure ??= 'command exited before the fixture connected';
  } finally {
    guard.cancel();
    await closeListener();
    held?.destroy();
  }
  if (failure case final message?) {
    stderr.writeln(message);
    code = 2;
  }
  await stdout.flush();
  await stderr.flush();
  exit(code);
}
