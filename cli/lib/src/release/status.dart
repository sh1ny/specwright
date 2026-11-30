import 'batch_notes.dart';
import 'changes.dart';
import 'git.dart';
import 'history.dart';
import 'notes.dart';
import 'settings.dart';
import 'stop.dart';
import 'versions.dart';

/// The options of `status` and `publish`.
class StatusArgs {
  StatusArgs({
    this.version,
    this.main,
    this.base,
    this.proof,
    this.store,
    this.storeMain,
    this.storePrefix,
  });

  /// `--version`.
  final String? version;

  /// `--main`: the ref whose first-parent history holds the release commit.
  final String? main;

  /// `--base`: the GitHub base branch the closed-PR read lists.
  final String? base;

  /// `--proof`: the opaque exact-fetch result from `prove-main`.
  final String? proof;

  /// `--store`, `--store-main` and `--store-prefix`.
  final String? store;
  final String? storeMain;
  final String? storePrefix;
}

/// The entries, the main ref and its history, as [loadMain] reads them.
typedef LoadedMain = ({List<VersionEntry> entries, String ref, Releases rel});

/// The entries, the ref for [main] (default: the local main) and its
/// [Releases]; stops with `no_main` for a ref that does not exist.
Future<LoadedMain> loadMain(
  ReleaseGit git,
  ReleaseSettings settings,
  String? main, {
  bool strict = false,
}) async {
  final entries = settings.entries();
  final ref = main != null && main.isNotEmpty
      ? main
      : await detectMain(git, settings.mainBranch);
  if (!await git.refExists(ref)) {
    throw ReleaseStop('no_main', "main ref '$ref' does not exist");
  }
  return (
    entries: entries,
    ref: ref,
    rel: Releases(await primaryHistory(git, entries, ref, strict: strict)),
  );
}

/// The release commit of [version]: the first commit on [ref]'s history whose
/// primary file reads it. Per-change publication also checks merge shape.
Future<String> releaseCommitOf(
  ReleaseGit git,
  LoadedMain loaded,
  String version, {
  bool batch = false,
}) async {
  final sha = loaded.rel.first[version];
  if (sha == null) {
    throw ReleaseStop(
      'no_release_commit',
      "no commit on ${loaded.ref}'s first-parent history carries $version in "
          "the primary file '${loaded.entries.first.path}': the release commit "
          'must be on main (merged), not only on a branch',
    );
  }
  if (!batch) await requireReleaseShape(git, sha);
  return sha;
}

/// Everything `status` reports for one version: the release commit, notes,
/// previous release, local and remote tag and, unless [release] is false, the
/// GitHub release. [command] names the caller in a usage stop. [loaded] is
/// what [loadMain] read, when the caller has it already.
Future<Map<String, Object?>> statusDocument(
  ReleaseGit git,
  ReleaseSettings settings,
  StatusArgs args, {
  LoadedMain? loaded,
  bool release = true,
  String command = 'status',
  String? mainBranch,
}) async {
  final v = args.version;
  if (v == null || v.isEmpty) {
    throw ReleaseStop('usage', '$command needs --version', code: 2);
  }
  if (settings.batch && parseSemver(v)?.join('.') != v) {
    throw ReleaseStop('bad_target', '$v is not a MAJOR.MINOR.PATCH version');
  }
  final main =
      loaded ??
      await loadMain(
        git,
        settings,
        settings.batch
            ? await _batchStatusMain(git, settings, args.main)
            : args.main,
        strict: settings.batch,
      );
  final sha = await releaseCommitOf(git, main, v, batch: settings.batch);
  final agreed = await agree(CommitTree(git.root, sha), main.entries);
  if (agreed.version != v) {
    throw ReleaseStop(
      'version_mismatch',
      'version files at release commit ${sha.substring(0, 12)} read '
          '${agreed.version}, not $v',
    );
  }
  if (settings.batch) {
    final notes = await readBatchNotes(git, sha, v);
    if (notes == null) {
      throw ReleaseStop(
        'missing_batch_notes',
        '${batchNotesPath(v)} is absent from the release commit $sha',
      );
    }
    final tag = tagFor(settings.tag, v);
    final tags = await _batchTags(git, tag);
    return {
      'ok': true,
      'version': v,
      'tag': tag,
      'release_commit': sha,
      'main': main.ref,
      'files': agreed.files,
      'notes_path': batchNotesPath(v),
      'notes': notes.body,
      'prepared_main': notes.main,
      ...tags,
      if (release)
        'github_release': (await git.releaseState(
          tag,
          githubRelease: settings.githubRelease,
        )).state,
      'repo': git.root,
      'tag_repo': git.root,
    };
  }
  // a clone that never fetched tags still sees origin's
  final tags = {...await git.localTags(), ...await git.publishedTags()};
  final prev = previousRelease(settings.tag, main.rel, v, tags);
  final range = await rangeCommits(git, prev?.sha, sha);
  final ChangeSet set;
  if (args.store != null) {
    set = await storeChanges(
      git,
      settings,
      store: args.store!,
      storeMain: args.storeMain,
      storePrefix: args.storePrefix,
      main: args.main,
      base: mainBranch ?? args.base,
      prev: prev?.sha,
      rel: sha,
      range: range,
    );
  } else {
    set = await localChanges(git, prev?.sha, sha, range);
  }
  final secs = await readSections(set.git, set.commit, set.prefix, set.rows, v);
  final chosen = summaryChoice([
    for (final r in set.rows)
      if (secs[r.dir] != null) secs[r.dir]!,
  ]);
  bool hasSection(String dir) => secs[dir]?.section != null;
  final why = await whyLines(
    set.git,
    set.commit,
    set.prefix,
    [
      for (final r in set.rows)
        if (!hasSection(r.dir)) r.dir,
    ].take(100).toList(),
  );
  final changes = [
    for (final r in set.rows)
      ReleaseChange(changeName(r.dir), why[r.dir], r.pr),
  ];
  final warnings = [
    for (final r in set.rows)
      if (secs[r.dir]?.warning != null)
        {'change': changeName(r.dir), 'error': secs[r.dir]!.warning},
  ];
  final tag = tagFor(settings.tag, v);
  final tagLocal = await git.run([
    'rev-parse',
    '--verify',
    '--quiet',
    'refs/tags/$tag^{commit}',
  ]);
  final remote = await git.remoteTag(tag);
  final tagObject = tagLocal.exitCode == 0
      ? await git.run(['rev-parse', '--verify', '--quiet', 'refs/tags/$tag'])
      : null;
  final lightweight = [
    if (tagLocal.exitCode == 0 &&
        await git.text(['cat-file', '-t', 'refs/tags/$tag']) != 'tag')
      'locally',
    if (remote.commit != null && remote.annotated != true) 'on ${git.remote}',
  ];
  final notes = buildNotes(
    tag,
    changes,
    sections: [
      for (final r in set.rows) hasSection(r.dir) ? secs[r.dir]!.section : null,
    ],
    summary: chosen?.section!.summary,
  );
  final state = release
      ? (await git.releaseState(
          tag,
          githubRelease: settings.githubRelease,
        )).state
      : null;
  return {
    'ok': true,
    'version': v,
    'tag': tag,
    'release_commit': sha,
    'main': main.ref,
    'files': agreed.files,
    'previous': {
      'commit': prev?.sha,
      'version': prev?.version,
      'basis': prev?.basis,
    },
    'range': {'from': prev?.sha, 'to': sha, 'commits': range.length},
    'changes': [for (final c in changes) c.toJson()],
    'warnings': warnings,
    'notes': notes,
    'tag_local': tagLocal.exitCode == 0 ? trimmed(tagLocal.stdout) : null,
    'tag_remote': remote.commit,
    'tag_lightweight': lightweight,
    'tag_object': {
      'local': tagObject != null && tagObject.exitCode == 0
          ? trimmed(tagObject.stdout)
          : null,
      'remote': remote.object,
    },
    'github_release': ?state,
    'repo': git.root,
    'tag_repo': git.root,
    'store': ?set.store,
  };
}

Future<String> _batchStatusMain(
  ReleaseGit git,
  ReleaseSettings settings,
  String? requested,
) async {
  final main = await releaseMainBranch(git, settings, null);
  final ref = 'refs/heads/$main';
  if (requested == null || requested == main || requested == ref) return ref;
  final tracking = '${git.remote}/$main';
  if (requested == tracking || requested == 'refs/remotes/$tracking') {
    return 'refs/remotes/$tracking';
  }
  throw ReleaseStop(
    'release_main_mismatch',
    'batch status must use $main, not $requested',
  );
}

Future<Map<String, Object?>> _batchTags(ReleaseGit git, String tag) async {
  final ref = 'refs/tags/$tag';
  if (!await git.succeeds(['check-ref-format', ref])) {
    throw ReleaseStop(
      'bad_tag_template',
      'release.tag produces an invalid ref: $tag',
    );
  }
  final r = await git.run(['rev-parse', '--verify', '--quiet', ref]);
  String? localObject, localCommit;
  var lightweight = false;
  if (r.exitCode == 0) {
    localObject = trimmed(r.stdout);
    localCommit = await git.text([
      'rev-parse',
      '--verify',
      '$localObject^{commit}',
    ]);
    if (!gitOid.hasMatch(localObject) || !gitOid.hasMatch(localCommit)) {
      throw ReleaseStop(
        'tag_unreadable',
        'cannot read the local $tag object',
        code: 3,
      );
    }
    lightweight = await git.text(['cat-file', '-t', localObject]) != 'tag';
  } else if (r.exitCode != 1 || r.stderr.isNotEmpty) {
    throw ReleaseStop(
      'tag_unreadable',
      'cannot read $ref: ${trimmed(r.stderr)}',
      code: 3,
    );
  }
  final remote = await git.remoteTag(tag);
  return {
    'tag_local': localCommit,
    'tag_remote': remote.commit,
    'tag_lightweight': [
      if (lightweight) 'locally',
      if (remote.commit != null && remote.annotated != true) 'on ${git.remote}',
    ],
    'tag_object': {'local': localObject, 'remote': remote.object},
  };
}
