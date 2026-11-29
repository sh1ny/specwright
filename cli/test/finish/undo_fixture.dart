import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:test/test.dart';

/// Registers each complete body against the fixture created by its `setUp`.
void Function(String, FutureOr<void> Function(), {Object? skip}) fixtureTests(
  UndoFixture Function() current,
) =>
    (name, body, {skip}) => test(name, () => current().run(body), skip: skip);

class UndoFixture {
  UndoFixture(this.root) {
    addTearDown(close);
  }

  final Directory root;
  late final Map<String, String> environment = _environment();
  Future<void>? _closing;
  Future<void>? _settled;

  Map<String, String> _environment() {
    final home = Directory('${root.path}/home')..createSync();
    final gitConfig = File('${home.path}/gitconfig')
      ..writeAsStringSync('''
[user]
    name = T
    email = t@example.com
[commit]
    gpgsign = false
[core]
    autocrlf = false
''');
    final jjConfig = File('${home.path}/jj.toml')
      ..writeAsStringSync('[user]\nname = "T"\nemail = "t@example.com"\n');
    const loader = {
      'PATH',
      'PATHEXT',
      'COMSPEC',
      'SYSTEMROOT',
      'SYSTEMDRIVE',
      'WINDIR',
    };
    return {
      for (final entry in Platform.environment.entries)
        if (loader.contains(entry.key.toUpperCase()))
          entry.key.toUpperCase(): entry.value,
      'HOME': home.path,
      'USERPROFILE': home.path,
      'APPDATA': home.path,
      'LOCALAPPDATA': home.path,
      'XDG_CONFIG_HOME': home.path,
      'TMPDIR': root.path,
      'TMP': root.path,
      'TEMP': root.path,
      'GIT_CONFIG_GLOBAL': gitConfig.path,
      'GIT_CONFIG_NOSYSTEM': '1',
      'GIT_ATTR_NOSYSTEM': '1',
      'JJ_CONFIG': jjConfig.path,
    };
  }

  /// Checked setup only. Do not merge the parent's environment back in or use
  /// this wrapper for planner/step reads, whose exit codes and bytes are tested.
  String git(String repo, List<String> args) {
    final ProcessResult result;
    try {
      result = Process.runSync(
        'git',
        args,
        workingDirectory: repo,
        environment: environment,
        includeParentEnvironment: false,
        stdoutEncoding: null,
        stderrEncoding: const Utf8Codec(allowMalformed: true),
      );
    } on ProcessException catch (error) {
      fail('Cannot start git in $repo: $error');
    }
    final stdout = result.stdout as List<int>;
    if (result.exitCode != 0) {
      fail(
        'git ${args.join(' ')} in $repo exited ${result.exitCode}\n'
        'stdout:\n${utf8.decode(stdout, allowMalformed: true)}\n'
        'stderr:\n${result.stderr}',
      );
    }
    return utf8.decode(stdout).trim();
  }

  void init(String repo) {
    git(repo, ['init', '-q', '--template=', '-b', 'main']);
    Directory('$repo/.git/info').createSync();
  }

  /// After any archive `git add -A`, commit a tracked gitlink at `sub` and
  /// stage a different object ID. The ordinary cached diff must omit `sub`;
  /// the same diff with `--ignore-submodules=none` must name `sub`.
  void stageHiddenGitlink(String repo) {
    String head() => git(repo, ['rev-parse', 'HEAD']);
    git(repo, ['update-index', '--add', '--cacheinfo', '160000,${head()},sub']);
    git(repo, ['commit', '-q', '-m', 'Add a tracked gitlink']);
    git(repo, ['config', 'diff.ignoreSubmodules', 'all']);
    git(repo, ['update-index', '--cacheinfo', '160000,${head()},sub']);
    expect(git(repo, ['diff', '--cached', '--name-only']), isEmpty);
    expect(
      git(repo, [
        'diff',
        '--cached',
        '--ignore-submodules=none',
        '--name-only',
      ]),
      'sub',
    );
  }

  Future<void> run(FutureOr<void> Function() body) {
    // Register settlement before the body can start the cleanup.
    final result = Future<void>.microtask(body);
    _settled = result.then<void>((_) {}, onError: (Object _, StackTrace _) {});
    return result;
  }

  /// A Dart test timeout does not cancel the body, which may start more Git
  /// commands after an await. Keep the root until the whole body settles. A
  /// hung body can need the CI job deadline or external termination locally.
  Future<void> close() => _closing ??= _close();

  Future<void> _close() async {
    final settled = _settled;
    if (settled != null) await settled;
    root.deleteSync(recursive: true);
  }
}
