import 'dart:convert';
import 'dart:io';

import '../commands/vcs.dart';
import '../pr/context.dart';
import '../pr/identity.dart' show matchesPull;
import '../pr/pair.dart' show PairStop;
import '../pr/workflow.dart';
import '../process/command_line.dart' show commandInterpreter;
import '../process/launch.dart' show launch;
import '../vcs/args.dart';
import '../vcs/stop.dart';
import 'batch_notes.dart';
import 'git.dart';
import 'history.dart';
import 'settings.dart';
import 'stop.dart';
import 'versions.dart';

/// Takes the immutable evidence returned by prepare. A retry can create or
/// find the PR after the branch already landed, without another push.
Future<Map<String, Object?>> shipBatch(
  ReleaseGit git,
  ReleaseSettings settings,
  Map<String, String> args,
) async {
  String need(String key) => switch (args[key]) {
    final String value when value.isNotEmpty => value,
    _ => throw ReleaseStop('usage', 'ship needs --$key from prepare', code: 2),
  };
  final version = need('version');
  final commit = need('commit');
  final main = need('main');
  final destination = need('destination');
  final binding = need('binding');
  final login = git.runLogin;
  final semver = parseSemver(version);
  if (semver == null ||
      semver.join('.') != version ||
      !gitOid.hasMatch(commit)) {
    throw ReleaseStop(
      'usage',
      'ship needs the version and full commit from prepare',
      code: 2,
    );
  }
  if (!settings.batch || settings.finish == 'local') {
    throw ReleaseStop(
      'batch_pr_disabled',
      'release ship requires batch mode and PR finish',
    );
  }
  if (settings.connection.fence && login == null) {
    throw ReleaseStop(
      'usage',
      'ship needs --login from the preparation run',
      code: 2,
    );
  }
  final branch = 'release/v$version';
  final ref = 'refs/heads/$branch';
  final evidence = {
    'version': version,
    'branch': branch,
    'commit': commit,
    'main': main,
    'handoff': {
      'destination': destination,
      'binding': binding,
      'run_login': login,
    },
  };
  bool? pushed = false;
  try {
    final target = await git.bindTarget();
    final slug = target?.slug;
    if (slug == null ||
        target!.handoffBinding(login, main, commit) != binding ||
        '${git.host}/$slug'.toLowerCase() != destination.toLowerCase()) {
      throw ReleaseStop(
        'release_target_changed',
        'the destination, account, base or commit does not match the prepared handoff for $destination',
      );
    }
    final baseBranch = await releaseMainBranch(git, settings, main);
    final tip = await git.text([
      'rev-parse',
      '--verify',
      '--quiet',
      '$ref^{commit}',
    ]);
    if (tip != commit) {
      throw ReleaseStop(
        'release_branch_moved',
        '$branch does not point to $commit',
      );
    }
    final title = 'chore(release): v$version';
    final notes = await readBatchNotes(git, commit, version);
    if (notes == null ||
        await git.text(['rev-list', '--parents', '-1', commit]) !=
            '$commit ${notes.main}' ||
        await git.text([
              'show',
              '-s',
              '--no-show-signature',
              '--format=%s',
              commit,
            ]) !=
            title) {
      throw ReleaseStop(
        'candidate_mismatch',
        '$commit is not the prepared $branch commit',
      );
    }
    Future<Map<String, Object?>> vcs(String command) => vcsHandlers[command]!(
      VcsContext(
        VcsRequest(
          command: command,
          repo: git.root,
          code: git.root,
          role: 'code',
          branch: branch,
          main: main,
          login: login,
          expectedRepo: destination,
          expectedCommit: commit,
        ),
        strictCheckout: true,
      ),
    );
    Future<void> requirePreparedCheckout({bool forValidation = false}) async {
      final state = await vcs('state');
      if (state['branch'] != branch ||
          state['head'] != commit ||
          state['clean'] != true ||
          (state['dirty_paths'] as List?)?.isNotEmpty == true) {
        throw ReleaseStop(
          'release_branch_not_ready',
          'check out a clean $branch at $commit before shipping',
        );
      }
      await git.requireVisibleBatchCheckout(
        scanUntracked: state['backend'] != 'git',
      );
      if (!forValidation) return;
      if (state['backend'] == 'gitbutler') {
        final workspaceTree = await git.text(['rev-parse', 'HEAD^{tree}']);
        if (!gitOid.hasMatch(workspaceTree) ||
            workspaceTree != await git.text(['rev-parse', '$commit^{tree}'])) {
          throw ReleaseStop(
            'release_validation_tree_mismatch',
            'the workspace differs from $branch; unapply other branches '
                'before running release validation',
          );
        }
      }
      if (state['backend'] != 'git') {
        // A backend's clean tree does not prove submodule working-copy state.
        final diff = await git.run([
          '-c',
          'core.fsmonitor=false',
          'diff',
          '--quiet',
          '--ignore-submodules=none',
          commit,
          '--',
        ]);
        if (diff.exitCode != 0) {
          throw ReleaseStop(
            'release_branch_not_ready',
            'cannot verify the tracked checkout and submodules at $commit',
            code: diff.exitCode == 1 ? 1 : 3,
          );
        }
      }
    }

    final entries = settings.entries();
    final candidate = await agree(CommitTree(git.root, commit), entries);
    if (candidate.version != version) {
      throw ReleaseStop(
        'candidate_mismatch',
        '$branch carries ${candidate.version}, not $version',
      );
    }
    final observed = await git.proveMain(baseBranch);
    final current = await agree(CommitTree(git.root, observed.commit), entries);
    final mainVersion = parseSemver(current.version);
    if (mainVersion == null || compareSemver(semver, mainVersion) <= 0) {
      throw ReleaseStop(
        'version_not_ahead_of_main',
        '$branch carries $version but current $baseBranch carries '
            '${current.version}; prepare a new batch above ${current.version}',
        extra: {'main_version': current.version},
      );
    }
    await requirePreparedCheckout(forValidation: settings.validate.isNotEmpty);
    if (settings.validate.isNotEmpty) {
      await _validateRelease(git.root, settings.validate);
      // Keep the project's installed validator tooling available, but discard
      // its result if the checkout stopped representing the prepared commit.
      await requirePreparedCheckout(forValidation: true);
    }
    await git.verifyTarget();
    final remote = await _remoteBranch(git, ref);
    if (remote != null && remote != commit) {
      throw ReleaseStop(
        'release_branch_moved',
        '$ref on ${git.remote} points to $remote, not $commit',
      );
    }
    if (remote == null) {
      pushed = null;
      await git.guarded(() => vcs('push'), writes: true);
    }
    final confirmed = await _remoteBranch(git, ref);
    if (confirmed != commit) {
      throw ReleaseStop(
        'release_branch_moved',
        '${git.remote} did not confirm $ref at $commit',
      );
    }
    pushed = true;
    final workflow = Workflow(
      PrContext(writeOut: (_) {}, writeErr: (_) {}, cwd: git.root),
    );
    final result = await withTempFile(
      'Bump the release to v$version. Review the changelog in `${batchNotesPath(version)}`.\n',
      (body) => git.guarded(
        () => workflow.run('ensure-pr', [
          '--repo',
          slug,
          '--branch',
          branch,
          '--base',
          main,
          '--title',
          title,
          '--body-file',
          body,
          if (login != null) ...['--handoff', '--run-login', login],
        ]),
        writes: true,
      ),
    );
    final selected = result['pr'];
    final n = selected is Map ? selected['number'] : null;
    final pr = n is int && n > 0
        ? await git.guarded(() => workflow.object('repos/$slug/pulls/$n'))
        : null;
    final head = pr is Map ? pr['head'] : null;
    final base = pr is Map ? pr['base'] : null;
    final repo = head is Map ? head['repo'] : null;
    if (pr is! Map ||
        !matchesPull(pr['html_url'], git.host, slug, n) ||
        pr['state'] != 'open' ||
        head is! Map ||
        head['ref'] != branch ||
        head['sha'] != commit ||
        base is! Map ||
        base['ref'] != main ||
        repo is! Map ||
        '${repo['full_name']}'.toLowerCase() != slug.toLowerCase()) {
      throw ReleaseStop(
        'release_pr_mismatch',
        'PR #$n does not confirm $branch at $commit into $main',
      );
    }
    return {
      'ok': true,
      ...evidence,
      'action': result['action'],
      'pr': workflow.normalize(pr),
    };
  } on PairStop catch (e) {
    throw ReleaseStop(
      e.error,
      e.message,
      code: e.code,
      extra: {...e.extra, ...evidence, 'branch_pushed': pushed},
    );
  } on VcsStop catch (e) {
    throw ReleaseStop(
      e.error,
      e.message,
      code: e.code,
      extra: {...e.extra, ...evidence, 'branch_pushed': pushed},
    );
  } on ReleaseStop catch (e) {
    throw ReleaseStop(
      e.error,
      e.message,
      code: e.code,
      extra: {...e.extra, ...evidence, 'branch_pushed': pushed},
    );
  } on ReleaseCut catch (cut) {
    throw cutStop(cut, 'read the reported release branch before retrying', {
      ...evidence,
      'branch_pushed': pushed,
    });
  }
}

Future<void> _validateRelease(String root, String command) async {
  final windows = Platform.isWindows;
  // Read commands in command-line mode. In a .cmd file a command that
  // starts another .cmd can transfer control and skip the remaining lines.
  final result = await launch(
    windows
        ? [commandInterpreter(Platform.environment), '/d', '/q']
        : ['sh', '-c', command],
    cwd: root,
    input: windows
        ? utf8.encode(
            '@echo off\r\n@chcp 65001 >nul\r\n'
            '${command.replaceAll(RegExp(r'\r?\n'), '\r\n')}\r\n'
            '@exit /b %errorlevel%\r\n',
          )
        : null,
    stdoutCap: 1024 * 1024,
    stderrCap: 1024 * 1024,
  );
  if (result.exitCode != 0 ||
      result.outputTooLarge ||
      result.streamError != null) {
    final error = trimmed(result.stderr);
    throw ReleaseStop(
      'validation_failed',
      'pr.validate failed${error.isEmpty ? ' (exit ${result.exitCode})' : ': $error'}',
    );
  }
}

Future<String?> _remoteBranch(ReleaseGit git, String ref) async {
  final r = await git.net([
    'ls-remote',
    '--exit-code',
    '--refs',
    git.remote,
    ref,
  ]);
  if (r.exitCode == 2 && r.stdout.isEmpty && r.stderr.isEmpty) return null;
  final fields = trimmed(r.stdout).split('\t');
  if (r.exitCode != 0 ||
      fields.length != 2 ||
      fields[1] != ref ||
      !gitOid.hasMatch(fields[0])) {
    throw ReleaseStop(
      'remote_branch_unreadable',
      'cannot verify $ref on ${git.remote}: ${failureText(r)}',
      code: 3,
    );
  }
  return fields[0];
}
