import 'dart:convert';

import '../commands/vcs.dart' show VcsSession;
import '../process/launch.dart' show launch;
import '../settings/branch_conventions.dart';
import '../settings/rules.dart'
    show SettingsStop, loadSettings, readSettingsText;
import 'stop.dart';

Future<Map<String, Object?>> changeBranchDocument(VcsSession session) async {
  final name = session.request.scope;
  if (name == null || !isChangeName(name)) {
    throw VcsStop(
      'usage',
      'change-branch needs --scope <change-name>',
      code: 2,
    );
  }
  final BranchConventions conventions;
  try {
    conventions = BranchConventions.fromSettings(
      loadSettings(readSettingsText([session.code])),
    );
  } on SettingsStop catch (e) {
    throw VcsStop(e.error, e.message, code: e.code);
  }
  final selected = conventions.select(name);
  if (utf8.encode(selected.branch).length >= maxBranchRecordBytes) {
    throw VcsStop(
      'bad_setting',
      'branch name is too long: ${selected.branch}',
      code: 2,
    );
  }
  final prefix = session.request.prefix;
  final existing = <String>[];
  if (prefix != null) {
    if (prefix.isEmpty ||
        prefix.startsWith('/') ||
        prefix.contains('\\') ||
        prefix.contains('\n') ||
        prefix.contains('\r') ||
        prefix.contains(':') ||
        prefix
            .split('/')
            .any((part) => part.isEmpty || part == '.' || part == '..')) {
      throw VcsStop(
        'usage',
        '--prefix must name the relative OpenSpec directory',
        code: 2,
      );
    }
    final listed = await launch([
      'git',
      'for-each-ref',
      '--format=%(refname)',
      'refs/heads',
    ], cwd: session.repo);
    if (listed.exitCode != 0) {
      throw VcsStop(
        'git_failed',
        'cannot list local branches in ${session.repo}',
        code: 3,
      );
    }
    final candidates = <String>[];
    for (final line in utf8.decode(listed.stdout).split('\n')) {
      if (!line.startsWith('refs/heads/')) continue;
      final branch = line.substring('refs/heads/'.length).trimRight();
      if (branch == selected.branch) {
        existing.add(branch);
      } else if (branch.endsWith('/$name')) {
        candidates.add(branch);
      }
    }
    if (candidates.isNotEmpty) {
      final contains = await launch(
        ['git', 'cat-file', '--batch-check=%(objecttype)'],
        cwd: session.repo,
        input: utf8.encode(
          [
            for (final branch in candidates)
              'refs/heads/$branch:$prefix/changes/$name\n',
          ].join(),
        ),
      );
      if (contains.exitCode != 0) {
        throw VcsStop(
          'git_failed',
          'cannot inspect existing change branches in ${session.repo}',
          code: 3,
        );
      }
      final kinds = utf8.decode(contains.stdout).split('\n');
      if (kinds.length != candidates.length + 1) {
        throw VcsStop(
          'git_failed',
          'unexpected response inspecting existing branches',
          code: 3,
        );
      }
      for (var i = 0; i < candidates.length; i++) {
        if (kinds[i] == 'tree') existing.add(candidates[i]);
      }
    }
  }
  return {
    'ok': true,
    'backend': session.info.backend,
    'branch': selected.branch,
    'legacy_branch': legacyChangeBranch(name),
    'fallback': selected.fallback,
    'existing': existing,
  };
}
