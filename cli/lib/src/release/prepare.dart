import 'dart:convert';
import 'dart:io';

import 'package:path/path.dart' as p;

import '../commands/vcs.dart';
import '../vcs/args.dart';
import '../vcs/stop.dart';
import 'batch_notes.dart';
import 'changes.dart';
import 'git.dart';
import 'history.dart';
import 'notes.dart';
import 'settings.dart';
import 'stop.dart';
import 'versions.dart';

Future<Map<String, Object?>> prepareBatch(
  ReleaseGit git,
  ReleaseSettings settings, {
  required String version,
  String? store,
  String? storeMain,
  String? storePrefix,
  String prefix = 'openspec',
  bool preview = false,
  String? notesFile,
}) async {
  if (!settings.batch) {
    throw ReleaseStop(
      'not_batch',
      'set release.mode: batch to prepare a batch release',
    );
  }
  final target = parseSemver(version);
  if (target == null || target.join('.') != version) {
    throw ReleaseStop(
      'bad_target',
      '$version is not a MAJOR.MINOR.PATCH version',
    );
  }
  _checkPrefix(prefix);
  if (storePrefix != null) _checkPrefix(storePrefix);
  final tag = tagFor(settings.tag, version);
  final branch = 'release/v$version';
  final ref = 'refs/heads/$branch';
  if (!await git.succeeds(['check-ref-format', 'refs/tags/$tag'])) {
    throw ReleaseStop(
      'bad_tag_template',
      'release.tag produces an invalid ref: $tag',
    );
  }
  final name = await releaseMainBranch(git, settings, null);
  final main = await git.proveMain(name);
  Future<Map<String, Object?>> vcs(
    String command, {
    String? requested,
    List<String> paths = const [],
    String? messageFile,
    bool snapshotWorkingCopy = true,
  }) async {
    try {
      return await vcsHandlers[command]!(
        VcsContext(
          VcsRequest(
            command: command,
            repo: git.root,
            role: 'code',
            code: git.root,
            main: name,
            branch: requested,
            paths: paths,
            messageFile: messageFile,
          ),
          strictCheckout: true,
          snapshotWorkingCopy: snapshotWorkingCopy,
        ),
      );
    } on VcsStop catch (e) {
      throw ReleaseStop(e.error, e.message, code: e.code, extra: e.extra);
    }
  }

  // The tracked and untracked checkout reads below check disk changes
  // without asking jj to snapshot them during preview or draft validation.
  final state = await vcs(
    'state',
    snapshotWorkingCopy: !preview && notesFile == null,
  );
  final backend = state['backend'];
  if (!_clean(state) ||
      switch (backend) {
        'gitbutler' => state['target'] != main.commit,
        'jj' => state['on_main'] != true || state['head'] != main.commit,
        _ => state['branch'] != name || state['head'] != main.commit,
      }) {
    throw ReleaseStop(
      'prepare_not_on_main',
      'prepare needs a clean checkout at current $name (${main.commit})',
    );
  }
  if (await _refObject(git, ref) != null) {
    throw ReleaseStop('branch_exists', 'branch $branch already exists');
  }
  final path = batchNotesPath(version);
  final notesParent = p.posix.dirname(path);
  final existing = await batchTreeEntries(git, main.commit, [
    notesParent,
    path,
  ]);
  final parentMode = existing[notesParent]?.mode;
  if (existing.containsKey(path) ||
      (parentMode != null && parentMode != '040000')) {
    throw ReleaseStop(
      'unsafe_notes_path',
      '$path exists or is not safe to create in captured main',
    );
  }
  await _checkNotesPath(git, path);
  final entries = settings.entries();
  final current = await agree(CommitTree(git.root, main.commit), entries);
  final published = await _previousBatch(
    git,
    settings,
    main.commit,
    entries,
    version,
    tag,
  );
  for (final prior in [current.version, ?published?.version]) {
    final semver = parseSemver(prior);
    if (semver == null || compareSemver(target, semver) <= 0) {
      throw ReleaseStop(
        'target_not_greater',
        'target $version must be greater than $prior',
      );
    }
  }
  final edited = notesFile == null ? null : await readBatchDraft(notesFile);
  if (edited != null && edited.main != main.commit) {
    throw ReleaseStop(
      'stale_batch_draft',
      'draft $notesFile was made at ${edited.main}, not current main '
          '${main.commit}; preview again and reapply the edits',
    );
  }
  final proposed = await _prepareNotes(
    git,
    settings,
    main,
    published?.boundary,
    tag,
    prefix: prefix,
    store: store,
    storeMain: storeMain,
    storePrefix: storePrefix,
  );
  final body = edited?.body ?? proposed.body;
  if (!preview && edited == null && body.contains('\x00')) {
    throw ReleaseStop(
      'invalid_batch_notes',
      'the generated notes for $tag contain a NUL',
    );
  }
  final notesText = batchNotesText(main.commit, body);
  final notesBytes = utf8.encode(notesText);
  final notesObject = await _hash(git, notesBytes);
  final baseEntries = await batchTreeEntries(git, main.commit, current.files);
  final read = await readVersions(WorkTree(git.root), entries);
  if (read.problems.isNotEmpty) throw invalidVersions(read);
  final versions = groupVersions(read);
  final files = readFiles(read);
  if (files.length < current.files.length) {
    final present = files.toSet();
    final missing = current.files.where((file) => !present.contains(file));
    throw ReleaseStop(
      'prepare_not_on_main',
      'version files missing from the checkout: ${missing.join(', ')}',
    );
  }
  if (versions.length != 1 || !versions.containsKey(current.version)) {
    throw disagreeStop(read.tree, versions, files);
  }
  final plan = planBump(read, version);
  final expected = <String, TreeEntry>{
    path: (mode: '100644', object: notesObject),
  };
  for (final file in read.files) {
    if (expected.containsKey(file.file)) continue;
    final entry = baseEntries[file.file];
    if (!regularBlob(entry) ||
        await _hash(git, file.raw, file.file) != entry!.object) {
      throw ReleaseStop(
        'prepare_not_on_main',
        '${file.file} does not match captured main',
      );
    }
    expected[file.file] = (
      mode: entry.mode,
      object: await _hash(git, plan[file.file]!, file.file),
    );
  }
  final destination = await git.bindTarget();
  final slug = destination?.slug;
  final hasPr = settings.finish != 'local' && slug != null;
  final handoffLogin = hasPr ? await git.batchHandoffLogin() : null;
  await git.requireVisibleBatchCheckout(scanUntracked: backend != 'git');
  if (backend != 'git') {
    await git.requireTrackedBatchCheckout(
      main.commit,
      gitButler: backend == 'gitbutler',
    );
  }
  final range = {
    'from': published?.boundary,
    'to': main.commit,
    'commits': proposed.commits,
  };
  if (preview) {
    validateBatchPreview(notesBytes, tag);
    return {
      'ok': true,
      'preview': true,
      'version': version,
      'prepared_main': main.commit,
      'draft': notesText,
      'range': range,
      'warnings': proposed.warnings,
    };
  }
  var stage = 'creating the branch';
  try {
    await vcs('branch-create', requested: branch);
    stage = 'checking the new branch';
    final onBranch = await vcs('state', requested: branch);
    if (!_clean(onBranch) ||
        onBranch['branch'] != branch ||
        await _refObject(git, ref) != main.commit ||
        (backend == 'gitbutler' && onBranch['target'] != main.commit)) {
      throw ReleaseStop(
        'candidate_mismatch',
        '$branch does not start cleanly at ${main.commit}',
      );
    }
    await git.requireVisibleBatchCheckout(scanUntracked: backend != 'git');
    if (backend != 'git') {
      await git.requireTrackedBatchCheckout(
        main.commit,
        gitButler: backend == 'gitbutler',
      );
    }
    await _checkNotesPath(git, path);
    stage = 'writing the version files and notes';
    writePlan(git.root, plan, version, batch: true);
    final notes = File(p.join(git.root, path));
    await notes.parent.create(recursive: true);
    await notes.create(exclusive: true);
    await notes.writeAsBytes(notesBytes, flush: true);
    stage = 'committing the release files';
    final subject = 'chore(release): v$version';
    final result = await withTempFile(
      '$subject\n',
      (message) => vcs(
        'commit',
        requested: branch,
        paths: expected.keys.toList(),
        messageFile: message,
      ),
    );
    stage = 'verifying the release commit';
    final commit = await _refObject(git, ref);
    if (commit == null ||
        commit != result['commit'] ||
        await git.text(['rev-list', '--parents', '-1', commit]) !=
            '$commit ${main.commit}' ||
        await git.text([
              'show',
              '-s',
              '--no-show-signature',
              '--format=%s',
              commit,
            ]) !=
            subject) {
      throw ReleaseStop(
        'candidate_mismatch',
        '$branch did not record the expected commit on ${main.commit}',
      );
    }
    final changed = await git.run([
      'diff',
      '--name-only',
      '--no-renames',
      '--ignore-submodules=none',
      '-z',
      main.commit,
      commit,
    ]);
    final Set<String> paths;
    try {
      paths = utf8
          .decode(changed.stdout)
          .split('\x00')
          .where((s) => s.isNotEmpty)
          .toSet();
    } on FormatException {
      throw ReleaseStop(
        'candidate_mismatch',
        '$branch changed a path that is not valid UTF-8',
      );
    }
    if (changed.exitCode != 0 ||
        changed.streamError != null ||
        (changed.stdout.isNotEmpty && changed.stdout.last != 0) ||
        paths.length != expected.length ||
        !paths.containsAll(expected.keys)) {
      throw ReleaseStop(
        'candidate_mismatch',
        '$branch changed unexpected paths: ${paths.join(', ')}',
      );
    }
    final recorded = await batchTreeEntries(git, commit, expected.keys);
    for (final file in expected.keys) {
      final entry = recorded[file];
      if (entry?.object != expected[file]!.object ||
          (file == path
              ? !regularBlob(entry)
              : entry?.mode != expected[file]!.mode)) {
        throw ReleaseStop(
          'candidate_mismatch',
          'unexpected committed contents or mode for $file',
        );
      }
    }
    final agreed = await agree(CommitTree(git.root, commit), entries);
    if (agreed.version != version) {
      throw ReleaseStop(
        'candidate_mismatch',
        'release commit reads ${agreed.version}, not $version',
      );
    }
    return {
      'ok': true,
      'branch': branch,
      'commit': commit,
      'version': version,
      'tag': tag,
      'main': main.branch,
      'handoff': hasPr
          ? {
              'destination': '${git.host}/$slug',
              'binding': destination!.handoffBinding(
                handoffLogin,
                main.branch,
                commit,
              ),
              'run_login': handoffLogin,
            }
          : null,
      'prepared_main': main.commit,
      'files': files,
      'notes_path': path,
      'notes': body,
      'previous': published == null
          ? null
          : {
              'version': published.version,
              'tag': published.tag,
              'commit': published.commit,
            },
      'range': range,
      'warnings': proposed.warnings,
      'store': ?proposed.store,
    };
  } on ReleaseStop catch (e) {
    throw ReleaseStop(
      e.error,
      '$branch: $stage failed: ${e.message}',
      code: e.code,
      extra: {...e.extra, 'branch': branch, 'operation': stage},
    );
  } on FileSystemException catch (e) {
    throw ReleaseStop(
      'write_failed',
      '$branch: $stage failed: ${e.message}',
      extra: {'branch': branch, 'operation': stage},
    );
  }
}

bool _clean(Map<String, Object?> state) =>
    state['clean'] == true && (state['dirty_paths'] as List?)?.isEmpty == true;

Future<String?> _refObject(ReleaseGit git, String ref) async {
  final r = await git.run(['rev-parse', '--verify', '--quiet', ref]);
  if (r.exitCode == 1) return null;
  final oid = trimmed(r.stdout);
  if (r.exitCode != 0 || !gitOid.hasMatch(oid)) {
    throw ReleaseStop(
      'git_failed',
      'cannot read $ref: ${trimmed(r.stderr)}',
      code: 3,
    );
  }
  return oid;
}

Future<String> _hash(ReleaseGit git, List<int> bytes, [String? path]) async {
  final r = await git.run([
    'hash-object',
    if (path != null) '--path=$path' else '--no-filters',
    '--stdin',
  ], input: bytes);
  final oid = trimmed(r.stdout);
  if (r.exitCode != 0 || !gitOid.hasMatch(oid)) {
    throw ReleaseStop(
      'git_failed',
      'cannot hash ${path ?? 'batch notes'}: ${trimmed(r.stderr)}',
      code: 3,
    );
  }
  return oid;
}

void _checkPrefix(String prefix) {
  if (prefix.isEmpty ||
      prefix.contains(RegExp(r'[\\:\r\x00]')) ||
      (Platform.isWindows && prefix.contains('\n')) ||
      prefix
          .split('/')
          .any((part) => part.isEmpty || part == '.' || part == '..')) {
    throw ReleaseStop(
      'bad_prefix',
      'use a repository-relative OpenSpec path: $prefix',
    );
  }
}

Future<void> _checkNotesPath(ReleaseGit git, String path) async {
  final parent = FileSystemEntity.typeSync(
    p.join(git.root, 'release-notes'),
    followLinks: false,
  );
  final type = FileSystemEntity.typeSync(
    p.join(git.root, path),
    followLinks: false,
  );
  if ((parent != FileSystemEntityType.notFound &&
          parent != FileSystemEntityType.directory) ||
      type != FileSystemEntityType.notFound) {
    throw ReleaseStop(
      'unsafe_notes_path',
      '$path exists or is not safe to create',
    );
  }
  final ignored = await git.run(['check-ignore', '-q', '--', path]);
  if (ignored.exitCode != 1) {
    throw ReleaseStop(
      'unsafe_notes_path',
      '$path is ignored or cannot be checked',
    );
  }
}

Future<({String version, String tag, String commit, String boundary})?>
_previousBatch(
  ReleaseGit git,
  ReleaseSettings settings,
  String head,
  List<VersionEntry> entries,
  String targetVersion,
  String targetTag,
) async {
  final remote = await git.hasRemote();
  final Set<String> published;
  if (remote) {
    published = await git.publishedTags();
  } else {
    final r = await git.run(['tag', '-l', '--no-column']);
    if (r.exitCode != 0) {
      throw ReleaseStop(
        'git_failed',
        'cannot list local release tags: ${trimmed(r.stderr)}',
        code: 3,
      );
    }
    published = trimmed(r.stdout).split(RegExp(r'\r?\n')).toSet();
  }
  if (published.contains(targetTag) ||
      await _refObject(git, 'refs/tags/$targetTag') != null) {
    throw ReleaseStop('tag_exists', 'tag $targetTag already exists');
  }
  final releases = Releases(
    await primaryHistory(git, entries, head, strict: true),
  );
  if (releases.first.containsKey(targetVersion)) {
    throw ReleaseStop(
      'version_already_used',
      'target must be greater than current main and unused: $targetVersion already appeared on main',
    );
  }
  String? version;
  List<int>? highest;
  for (final candidate in releases.first.keys) {
    final semver = parseSemver(candidate);
    if (semver != null &&
        published.contains(tagFor(settings.tag, candidate)) &&
        (highest == null || compareSemver(semver, highest) > 0)) {
      version = candidate;
      highest = semver;
    }
  }
  if (version == null) return null;
  final tag = tagFor(settings.tag, version);
  final commit = releases.first[version]!;
  final observed = remote
      ? (await git.remoteTag(tag)).commit
      : await _refObject(git, 'refs/tags/$tag^{commit}');
  if (observed != commit) {
    throw ReleaseStop(
      'tag_conflict',
      '$tag points to ${observed ?? 'no commit'}, not its version commit $commit on main',
    );
  }
  final previous = await readBatchNotes(git, commit, version);
  final boundary = previous?.main ?? commit;
  if (previous != null && boundary != commit) {
    final chain = await git.run(['rev-list', '--first-parent', commit]);
    if (chain.exitCode != 0 ||
        !lossy(chain.stdout).split('\n').contains(boundary)) {
      throw ReleaseStop(
        'invalid_batch_boundary',
        '${batchNotesPath(version)} names $boundary outside $tag first-parent history',
      );
    }
  }
  return (version: version, tag: tag, commit: commit, boundary: boundary);
}

Future<
  ({
    String body,
    int commits,
    List<Map<String, Object?>> warnings,
    Map<String, Object?>? store,
  })
>
_prepareNotes(
  ReleaseGit git,
  ReleaseSettings settings,
  ReleaseMain main,
  String? previous,
  String tag, {
  required String prefix,
  String? store,
  String? storeMain,
  String? storePrefix,
}) async {
  final range = await rangeCommits(git, previous, main.commit);
  final set = store == null
      ? await localChanges(git, previous, main.commit, range, prefix: prefix)
      : await storeChanges(
          git,
          settings,
          store: store,
          storeMain: storeMain,
          storePrefix: storePrefix,
          base: main.branch,
          prev: previous,
          rel: main.commit,
          range: range,
          batch: true,
        );
  final sections = await readSections(
    set.git,
    set.commit,
    set.prefix,
    set.rows,
    null,
  );
  final changes = [
    for (final row in set.rows)
      ReleaseChange(changeName(row.dir), sections[row.dir]?.why, row.pr),
  ];
  final notes = buildNotes(
    tag,
    changes,
    sections: [for (final row in set.rows) sections[row.dir]?.section],
    summary: 'Changes in $tag:',
    groupFallbacks: true,
  );
  return (
    body: '$notes\n',
    commits: range.length,
    store: set.store,
    warnings: [
      for (final row in set.rows)
        if (sections[row.dir]?.warning case final warning?)
          {'change': changeName(row.dir), 'error': warning},
    ],
  );
}
