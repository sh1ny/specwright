import 'dart:convert';

import 'package:path/path.dart' as p;

import '../pr/identity.dart' show matchesPull;
import '../settings/branch_conventions.dart';
import '../vcs/document.dart' show decodeJson;
import '../vcs/small_blobs.dart';
import '../vcs/stop.dart' show VcsStop;
import '../vcs/workflow_trailers.dart';
import 'batch_notes.dart' show gitOid;
import 'git.dart';
import 'history.dart';
import 'notes.dart' show archiveMarkerMatches, changeName;
import 'settings.dart';
import 'stop.dart';
import 'versions.dart' show catBlobs;

/// One archived change of a release: the archive directory and the pull
/// request that carried it, when known.
typedef ArchiveRow = ({String dir, int? pr});

/// One first-parent commit of a release range.
typedef RangeCommit = ({String sha, String subject, String? localMerge});

/// The changes of a release range and where their proposals are read.
class ChangeSet {
  ChangeSet(this.rows, this.commit, this.prefix, this.git, [this.store]);

  /// The archive directories, oldest first.
  final List<ArchiveRow> rows;

  /// The commit the proposals are read at.
  final String commit;

  /// The planning prefix (`openspec`).
  final String prefix;

  /// The repository the proposals are read from: the code repository, or the
  /// store.
  final ReleaseGit git;

  /// The `store` field of the status document (null without `--store`).
  final Map<String, Object?>? store;
}

/// The first-parent commits in (prev, rel], oldest first.
Future<List<RangeCommit>> rangeCommits(
  ReleaseGit git,
  String? prev,
  String rel,
) async {
  final spec = prev != null ? '$prev..$rel' : rel;
  final r = await git.run([
    'log',
    '--first-parent',
    '--reverse',
    '-z',
    '--format=%H%x00%s%x00%P%x00${workflowTrailer(mergeTrailer)}%x00${workflowTrailer(changeTrailer)}%x00${workflowTrailer(archiveTrailer)}',
    spec,
  ]);
  if (r.exitCode != 0) {
    throw ReleaseStop(
      'git_failed',
      'git log failed: ${trimmed(r.stderr)}',
      code: 3,
    );
  }
  final fields = lossy(r.stdout).split('\x00');
  if (fields.last.isNotEmpty || (fields.length - 1) % 6 != 0) {
    throw ReleaseStop(
      'git_failed',
      'invalid release history from git log',
      code: 3,
    );
  }
  return [
    for (var i = 0; i + 5 < fields.length; i += 6)
      (
        sha: fields[i],
        subject: fields[i + 1],
        localMerge: _mergeName(
          fields[i + 1],
          fields[i + 2],
          fields[i + 3],
          fields[i + 4],
          fields[i + 5],
        ),
      ),
  ];
}

final _legacyMerge = RegExp(r'^merge: (\S+)$');

String? _mergeName(
  String subject,
  String parents,
  String merge,
  String scope,
  String archive,
) {
  if (merge.isEmpty) {
    if (scope.isNotEmpty || archive.isNotEmpty) return null;
    return _legacyMerge.firstMatch(subject.trim())?.group(1);
  }
  if (!parents.contains(' ')) return null;
  final name = singleWorkflowTrailer(merge);
  return scope.isEmpty || singleWorkflowTrailer(scope) == name ? name : null;
}

/// Intersect the verified code range with the reported PR merge commits,
/// without reading objects referenced only by an off-main PR.
Future<Set<String>> _reachablePulls(
  ReleaseGit git,
  String? prev,
  String rel,
  Set<String> candidates,
) async {
  if (candidates.isEmpty) return const {};
  // A shallow cut in either side of the range can change its membership,
  // even when the main branch's first-parent history is complete.
  final shallow = await git.run(['rev-parse', '--is-shallow-repository']);
  if (shallow.exitCode != 0 || trimmed(shallow.stdout) != 'false') {
    throw ReleaseStop(
      'incomplete_batch_history',
      'cannot verify store PR merges in shallow or unreadable code history; '
          'fetch full history before preparing',
      code: 3,
    );
  }
  final intersection = _PullIntersection(candidates);
  final lines = ascii.decoder.startChunkedConversion(
    const LineSplitter().startChunkedConversion(intersection),
  );
  final result = await git.run([
    'rev-list',
    prev == null ? rel : '$prev..$rel',
  ], stdoutSink: (chunk) async => lines.add(chunk));
  lines.close();
  if (result.exitCode != 0 ||
      result.streamError != null ||
      intersection.invalidLine) {
    final error = trimmed(result.stderr);
    throw ReleaseStop(
      'incomplete_batch_history',
      'cannot read the batch code range${error.isEmpty ? '' : ': $error'}',
      code: 3,
    );
  }
  return intersection.reachable;
}

class _PullIntersection implements Sink<String> {
  _PullIntersection(this.candidates);

  final Set<String> candidates;
  final reachable = <String>{};
  var invalidLine = false;

  @override
  void add(String sha) {
    if (!gitOid.hasMatch(sha)) invalidLine = true;
    if (candidates.remove(sha)) reachable.add(sha);
  }

  @override
  void close() {}
}

/// The names of the archive directories under `<prefix>/changes/archive/` at
/// [commit].
Future<Set<String>> archiveDirs(
  ReleaseGit git,
  String commit,
  String prefix,
) async {
  final base = '$prefix/changes/archive/';
  final r = await git.run([
    'ls-tree',
    '-d',
    '--name-only',
    '-z',
    commit,
    '--',
    base,
  ]);
  if (r.exitCode != 0 ||
      r.streamError != null ||
      (r.stdout.isNotEmpty && r.stdout.last != 0)) {
    throw ReleaseStop(
      'git_failed',
      'git ls-tree failed at $commit: ${trimmed(r.stderr)}',
      code: 3,
    );
  }
  return {
    for (final path in lossy(r.stdout).split('\x00'))
      if (path.startsWith(base)) path.substring(base.length),
  };
}

/// The first first-parent commit in (prev, rel] that adds a file under each
/// archive directory.
Future<Map<String, String>> archiveAdders(
  ReleaseGit git,
  String? prev,
  String rel,
  String prefix,
) async {
  final spec = prev != null ? '$prev..$rel' : rel;
  final r = await git.run([
    '-c',
    'log.diffMerges=first-parent',
    'log',
    '--no-show-signature',
    '--first-parent',
    '-m',
    '--no-renames',
    '--name-only',
    '--diff-filter=A',
    '--reverse',
    '-z',
    '--format=%x00%H',
    spec,
    '--',
    ':(literal)$prefix/changes/archive',
  ]);
  if (r.exitCode != 0 ||
      r.streamError != null ||
      (r.stdout.isNotEmpty && r.stdout.last != 0)) {
    throw ReleaseStop(
      'git_failed',
      'git log failed: ${trimmed(r.stderr)}',
      code: 3,
    );
  }
  final out = <String, String>{};
  final base = '$prefix/changes/archive/';
  final fields = lossy(r.stdout).split('\x00');
  String? commit;
  var firstPath = false;
  for (var i = 0; i < fields.length - 1; i++) {
    final field = fields[i];
    // Empty field marks a header. Git inserts a newline before its first path.
    if (field.isEmpty) {
      if (i + 1 >= fields.length || !gitOid.hasMatch(fields[i + 1])) {
        throw ReleaseStop(
          'git_failed',
          'invalid archive history from git log',
          code: 3,
        );
      }
      commit = fields[++i];
      firstPath = true;
      continue;
    }
    final f = firstPath && field.startsWith('\n') ? field.substring(1) : field;
    firstPath = false;
    final adder = commit;
    if (adder != null && f.startsWith(base)) {
      final end = f.indexOf('/', base.length);
      if (end != -1) {
        out.putIfAbsent(f.substring(base.length, end), () => adder);
      }
    }
  }
  return out;
}

/// The repository's own archive directories present at [rel] and absent at
/// [prev], oldest first by the commit that first holds them, each with the
/// pull request its commit's subject names.
Future<ChangeSet> localChanges(
  ReleaseGit git,
  String? prev,
  String rel,
  List<RangeCommit> range, {
  String prefix = 'openspec',
}) async {
  final fresh = (await archiveDirs(git, rel, prefix))
    ..removeAll(prev != null ? await archiveDirs(git, prev, prefix) : {});
  final adders = await archiveAdders(git, prev, rel, prefix);
  final position = {for (var i = 0; i < range.length; i++) range[i].sha: i};
  final subjects = {for (final c in range) c.sha: c.subject};
  final rows = [
    for (final d in fresh)
      (
        position[adders[d] ?? rel] ?? position.length,
        d,
        subjectPr(subjects[adders[d] ?? rel] ?? ''),
      ),
  ]..sort((a, b) => a.$1 != b.$1 ? a.$1.compareTo(b.$1) : a.$2.compareTo(b.$2));
  return ChangeSet(
    [for (final r in rows) (dir: r.$2, pr: r.$3)],
    rel,
    prefix,
    git,
  );
}

/// The closed pull requests into the code main: one `gh api --paginate
/// --slurp` call. Exit 3 (`pr_discovery_failed`) when it fails. [base] names
/// the GitHub branch independently of the commit used for release history.
Future<({String slug, List<Map<String, Object?>> pulls})> mergedPulls(
  ReleaseGit git,
  String ref,
  String? base,
) async {
  final slug = await git.releaseSlug();
  if (slug == null) {
    throw ReleaseStop(
      'no_github_origin',
      "store-backed notes in pr mode need '${git.remote}' to name a repository on ${git.host} "
          '(to find the merged code PRs)',
    );
  }
  final branch = Uri.encodeQueryComponent(base ?? ref);
  final url = 'repos/$slug/pulls?state=closed&base=$branch&per_page=100';
  final shown = 'gh api --paginate $url';
  final r = await git.gh(['api', '--paginate', '--slurp', url], paged: true);
  if (r.exitCode != 0) {
    final why = failureText(r);
    throw ReleaseStop(
      'pr_discovery_failed',
      '$shown failed: ${why.contains('slurp') ? '$why (--slurp needs gh 2.48 or later)' : why}',
      code: 3,
      extra: {'call': shown},
    );
  }
  final pulls = <Map<String, Object?>>[];
  try {
    final pages = decodeJson(lossy(r.stdout));
    if (pages is! List) throw const FormatException('not a list');
    for (final page in pages) {
      if (page is! List) throw const FormatException('not a list');
      pulls.addAll(page.cast<Map<String, Object?>>());
    }
  } on FormatException catch (e) {
    throw ReleaseStop(
      'pr_discovery_failed',
      '$shown returned unreadable output: ${e.message}',
      code: 3,
      extra: {'call': shown},
    );
  } on TypeError {
    throw ReleaseStop(
      'pr_discovery_failed',
      '$shown returned unreadable output: not a list of pull requests',
      code: 3,
      extra: {'call': shown},
    );
  }
  return (slug: slug, pulls: pulls);
}

final RegExp _planningOnly = RegExp(
  r'^code_changes:\s*none\s*$',
  multiLine: true,
);

Map<String, Object?> _map(Object? value) =>
    value is Map ? value.cast<String, Object?>() : const {};

/// Store archives with code-merge proof in (prev, rel]: a local merge,
/// or a merged PR from the code repository's own recorded branch (legacy
/// branch when unrecorded) with a merge commit in the release range.
Future<ChangeSet> storeChanges(
  ReleaseGit git,
  ReleaseSettings settings, {
  required String store,
  String? storeMain,
  String? storePrefix,
  String? main,
  String? base,
  String? prev,
  required String rel,
  required List<RangeCommit> range,
  bool batch = false,
}) async {
  final probe = ReleaseGit(store);
  final topText = await probe.run(['rev-parse', '--show-toplevel']);
  if (topText.exitCode != 0 || trimmed(topText.stdout).isEmpty) {
    throw ReleaseStop(
      'store_not_a_repo',
      '--store $store is not inside a git work tree',
    );
  }
  final top = p.normalize(trimmed(topText.stdout));
  final sg = ReleaseGit(top);
  final prefix = storePrefix ?? 'openspec';
  final names = [
    settings.storeMainBranch ?? 'main',
    if (settings.storeMainBranch == null) 'master',
  ];
  var ref = storeMain;
  if (batch && ref != null && ref.isNotEmpty) {
    for (final name in names) {
      if (ref != name && ref != 'refs/heads/$name') continue;
      final tracking = '${settings.storeRemote.name}/$name';
      ref = await sg.refExists('refs/remotes/$tracking')
          ? tracking
          : 'refs/heads/$name';
      break;
    }
  }
  if (ref == null || ref.isEmpty) {
    for (final n in names) {
      final tracking = 'refs/remotes/${settings.storeRemote.name}/$n';
      if (await sg.refExists(tracking)) {
        ref = '${settings.storeRemote.name}/$n';
        break;
      }
      if (await sg.refExists('refs/heads/$n')) {
        ref = n;
        break;
      }
    }
  }
  if (ref == null || ref.isEmpty || !await sg.refExists(ref)) {
    throw ReleaseStop(
      'no_store_main',
      "the store's main ref '${ref == null || ref.isEmpty ? 'main' : ref}' does not exist in $top",
    );
  }
  var commit = ref;
  if (batch) {
    String? fullRef;
    for (final name in names) {
      final tracking = '${settings.storeRemote.name}/$name';
      if (ref == name || ref == 'refs/heads/$name') {
        fullRef = 'refs/heads/$name';
      }
      if (ref == tracking || ref == 'refs/remotes/$tracking') {
        fullRef = 'refs/remotes/$tracking';
      }
    }
    if (fullRef == null) {
      throw ReleaseStop(
        'no_store_main',
        '$ref is not the selected store main branch',
      );
    }
    commit = await sg.text(['rev-parse', '--verify', '$fullRef^{commit}']);
    if (commit.isEmpty) {
      throw ReleaseStop('no_store_main', 'cannot resolve $fullRef in $top');
    }
  }
  final dirs = (await archiveDirs(sg, commit, prefix)).toList()..sort();
  String markerSpec(String dir) =>
      '$commit:$prefix/changes/archive/$dir/specwright-change.yaml';
  final planningOnly = batch
      ? const <bool>[]
      : (await catBlobs(top, [
          for (final dir in dirs) markerSpec(dir),
        ])).map((b) => b != null && _planningOnly.hasMatch(lossy(b))).toList();
  final candidates = <String, String>{
    for (var i = 0; i < dirs.length; i++)
      if (batch || !planningOnly[i]) changeName(dirs[i]): dirs[i],
  };
  final localEvidence =
      settings.finish == 'local' ||
      (batch && (await git.bindTarget())?.slug == null);
  final mode = localEvidence ? 'local' : 'pr';
  final found = <(int, String, int?)>[];
  if (mode == 'local') {
    for (var i = 0; i < range.length; i++) {
      final dir = candidates[range[i].localMerge];
      if (dir != null) found.add((i, dir, null));
    }
  } else if (candidates.isNotEmpty) {
    String record(String dir) =>
        '$commit:$prefix/changes/archive/$dir/$branchRecordFile';
    final Map<String, String?> records;
    try {
      records = await smallGitTexts(
        [for (final dir in candidates.values) record(dir)],
        maxBranchRecordBytes,
        (args, input) async {
          final r = await sg.run(args, input: input);
          return (
            ok: r.exitCode == 0 && r.streamError == null,
            stdout: r.stdout,
          );
        },
      );
    } on VcsStop catch (e) {
      throw ReleaseStop(e.error, e.message, code: e.code);
    }
    final byBranch = <String, String>{};
    for (final MapEntry(key: name, value: dir) in candidates.entries) {
      final key = record(dir);
      final text = records[key];
      final branch = text != null
          ? parseBranchRecord(text, name)
          : records.containsKey(key)
          ? null
          : legacyChangeBranch(name);
      if (branch != null) byBranch[branch] = dir;
    }
    final selected = main ?? '';
    final tracking = '${git.remote}/';
    final fullTracking = 'refs/remotes/$tracking';
    final branch =
        base ??
        (selected.startsWith(fullTracking)
            ? selected.substring(fullTracking.length)
            : selected.startsWith(tracking)
            ? selected.substring(tracking.length)
            : selected.startsWith('refs/heads/')
            ? selected.substring('refs/heads/'.length)
            : await detectMain(git, settings.mainBranch));
    final merged = await mergedPulls(git, branch, null);
    final position = {for (var i = 0; i < range.length; i++) range[i].sha: i};
    final pulls = [...merged.pulls]
      ..sort(
        (a, b) =>
            ((a['number'] as int?) ?? 0).compareTo((b['number'] as int?) ?? 0),
      );
    final eligible = <(String sha, String dir, int? pr)>[];
    for (final pull in pulls) {
      final head = _map(pull['head']);
      final sha = pull['merge_commit_sha'];
      final headRef = (head['ref'] as String?) ?? '';
      final repo = (_map(head['repo'])['full_name'] as String?) ?? '';
      if (pull['merged_at'] == null ||
          !matchesPull(
            pull['html_url'],
            git.host,
            merged.slug,
            pull['number'],
          ) ||
          sha is! String ||
          sha.isEmpty ||
          repo.toLowerCase() != merged.slug.toLowerCase() ||
          !headRef.contains('/')) {
        continue;
      }
      final dir = byBranch[headRef];
      if (dir != null) {
        eligible.add((sha, dir, pull['number'] as int?));
      }
    }
    final reachable = batch
        ? await _reachablePulls(git, prev, rel, {
            for (final row in eligible) row.$1,
          })
        : null;
    final matched = <String>{};
    for (final (sha, dir, pr) in eligible) {
      if (matched.contains(dir)) continue;
      final inRange = reachable != null
          ? reachable.contains(sha)
          : await git.isAncestor(sha, rel) &&
                !(prev != null && await git.isAncestor(sha, prev));
      if (inRange) {
        matched.add(dir);
        found.add((position[sha] ?? position.length, dir, pr));
      }
    }
  }
  found.sort(
    (a, b) => a.$1 != b.$1 ? a.$1.compareTo(b.$1) : a.$2.compareTo(b.$2),
  );
  final excluded = batch
      ? await archiveMarkerMatches(sg, commit, [
          for (final row in found) markerSpec(row.$2),
        ], _planningOnly)
      : const <bool>[];
  return ChangeSet(
    [
      for (var i = 0; i < found.length; i++)
        if (!batch || !excluded[i]) (dir: found[i].$2, pr: found[i].$3),
    ],
    commit,
    prefix,
    sg,
    {
      'dir': top,
      'main': ref,
      if (batch) 'commit': commit,
      'prefix': prefix,
      'mode': mode,
      'candidates': candidates.length,
    },
  );
}
