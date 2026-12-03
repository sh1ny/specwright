import 'dart:typed_data';

import 'batch_notes.dart' show batchTreeEntries, gitOid;
import 'git.dart';
import 'glob.dart';
import 'settings.dart';
import 'stop.dart';
import 'version_scheme.dart';
import 'versions.dart';

/// A primary file that exists but does not read exactly one version (or whose
/// files disagree). It proves nothing on its own, but a version outside
/// [versions] (what the file did match, possibly nothing) is still a change.
class Unreadable {
  Unreadable(this.versions);

  final Set<String> versions;
}

String _pathspec(String path) =>
    VersionGlob.hasGlob(path) ? ':(glob)$path' : ':(literal)$path';

/// Every value [entry] captures in [raw], read lossily as UTF-8.
Iterable<String> _captures(VersionEntry entry, Uint8List raw) => [
  for (final m in entry.regex.allMatches(lossy(raw))) m.group(1)!,
];

String? _strictPrimary(VersionEntry entry, List<Uint8List> blobs) {
  String? version;
  for (final blob in blobs) {
    final matches = entry.regex.allMatches(lossy(blob)).iterator;
    if (!matches.moveNext()) return null;
    final value = matches.current.group(1)!;
    if (matches.moveNext() || (version != null && value != version)) {
      return null;
    }
    version = value;
  }
  return version;
}

/// The commits on [ref]'s first-parent history that touch the primary file,
/// oldest first, each with the one version the file reads there (every match
/// of every file the entry names); null when it reads none or several. One
/// `git log` and one `cat-file --batch`; for a glob the log's first-parent
/// name-status tracks which matching files exist at each commit.
/// Strict reads require a single matching capture per file, agreement across
/// the files, and complete first-parent history. A known unreadable blob
/// stops the read; a deleted file still supplies no version.
Future<List<(String, String?)>> primaryHistory(
  ReleaseGit git,
  List<VersionEntry> entries,
  String ref, {
  bool strict = false,
}) async {
  if (strict) await _requireCompleteHistory(git, ref);
  final entry = entries.first;
  final spec = _pathspec(entry.path);
  Never unreadable(String sha, String path) => throw ReleaseStop(
    'incomplete_batch_history',
    'cannot read primary version file $path at $sha',
    code: 3,
  );
  var r = await git.run([
    'log',
    if (strict) '--no-show-signature',
    '--first-parent',
    '--format=%H',
    '--reverse',
    ref,
    '--',
    spec,
  ]);
  if (r.exitCode != 0) throw _logFailed(r.stderr);
  final shas = trimmed(r.stdout)
      .split(RegExp(r'\s+'))
      .where((s) => s.isNotEmpty)
      .toList();
  final blobs = <List<Uint8List>>[];
  if (VersionGlob.hasGlob(entry.path)) {
    // -m with --first-parent diffs a merge against its first parent on any
    // git (the diff-merges option needs 2.31); the -c pins that on 2.31+,
    // where -m follows log.diffMerges (older git ignores the key)
    r = await git.run([
      '-c',
      'log.diffMerges=first-parent',
      'log',
      if (strict) '--no-show-signature',
      '-z',
      '--first-parent',
      '-m',
      '--no-renames',
      '--name-status',
      '--format=%x01%H',
      '--reverse',
      ref,
      '--',
      spec,
    ]);
    if (r.exitCode != 0) throw _logFailed(r.stderr);
    final glob = VersionGlob(entry.path);
    final present = <String>{};
    final perSha = <String, List<String>>{};
    String? sha;
    final tokens = lossy(r.stdout).split('\x00').iterator;
    while (tokens.moveNext()) {
      final token = tokens.current;
      if (token.startsWith('\x01')) {
        if (sha != null) perSha[sha] = present.toList()..sort();
        sha = token.substring(1);
      } else if (token.trim().isNotEmpty) {
        final name = tokens.moveNext() ? tokens.current : '';
        if (glob.matches(name)) {
          token.trim() == 'D' ? present.remove(name) : present.add(name);
        }
      }
    }
    if (sha != null) perSha[sha] = present.toList()..sort();
    final files = [
      for (final sha in shas)
        perSha[sha] ?? (strict ? unreadable(sha, entry.path) : <String>[]),
    ];
    final got = (await catBlobs(git.root, [
      for (var i = 0; i < shas.length; i++)
        for (final f in files[i]) '${shas[i]}:$f',
    ])).iterator;
    for (var i = 0; i < shas.length; i++) {
      final row = <Uint8List>[];
      for (final path in files[i]) {
        final blob = got.moveNext() ? got.current : null;
        if (blob != null) {
          row.add(blob);
        } else if (strict) {
          unreadable(shas[i], path);
        }
      }
      blobs.add(row);
    }
  } else {
    final got = await catBlobs(git.root, [
      for (final s in shas) '$s:${entry.path}',
    ]);
    for (var i = 0; i < shas.length; i++) {
      final blob = got[i];
      if (strict &&
          blob == null &&
          (await batchTreeEntries(git, shas[i], [entry.path])).isNotEmpty) {
        unreadable(shas[i], entry.path);
      }
      blobs.add([?blob]);
    }
  }
  return [
    for (var i = 0; i < shas.length; i++)
      (
        shas[i],
        strict
            ? _strictPrimary(entry, blobs[i])
            : _single({for (final b in blobs[i]) ..._captures(entry, b)}),
      ),
  ];
}

Future<void> _requireCompleteHistory(ReleaseGit git, String ref) async {
  final shallow = await git.text(['rev-parse', '--is-shallow-repository']);
  if (shallow == 'false') return;
  final root = await git.text([
    'rev-list',
    '--first-parent',
    '--max-parents=0',
    ref,
  ]);
  final record = gitOid.hasMatch(root)
      ? await git.run(['cat-file', 'commit', root])
      : null;
  if (shallow != 'true' ||
      record == null ||
      record.exitCode != 0 ||
      lossy(record.stdout).split('\n\n').first.contains('\nparent ')) {
    throw ReleaseStop(
      'incomplete_batch_history',
      'cannot prove the first-parent history of $ref; fetch complete main history',
    );
  }
}

String? _single(Set<String> values) => values.length == 1 ? values.first : null;

ReleaseStop _logFailed(List<int> stderr) =>
    ReleaseStop('git_failed', 'git log failed: ${trimmed(stderr)}', code: 3);

/// What the primary file's first-parent history says: each distinct value's
/// first appearance (its release commit) and the value that preceded it.
class Releases {
  Releases(this.hist) {
    String? last;
    for (final (sha, value) in hist) {
      if (value == null) continue;
      if (!first.containsKey(value)) {
        first[value] = sha;
        order.add(value);
        before[value] = last;
      }
      last = value;
    }
    current = last;
  }

  /// The history as [primaryHistory] returns it.
  final List<(String, String?)> hist;

  /// Version to the sha of its first appearance.
  final Map<String, String> first = {};

  /// The versions by first appearance.
  final List<String> order = [];

  /// Version to the value read just before its first appearance (null for the
  /// first).
  final Map<String, String?> before = {};

  /// The last value the file read, or null when it never read one.
  late final String? current;
}

/// The release commit of [version]: the first commit on [ref]'s first-parent
/// history whose primary file reads it, or null.
Future<String?> releaseCommit(
  ReleaseGit git,
  List<VersionEntry> entries,
  String ref,
  String version,
) async => Releases(await primaryHistory(git, entries, ref)).first[version];

/// The tag for [version] under the `release.tag` template [template].
String tagFor(String template, String version) =>
    template.replaceAll('{version}', version);

/// The previous release for [version]: the highest lower version with a tag,
/// else the value read just before [version] first appeared; null when there
/// is none. `basis` is `tag` or `history`.
({String version, String sha, String basis})? previousRelease(
  String template,
  Releases rel,
  String version,
  Set<String> tags, {
  VersionScheme scheme = VersionScheme.numeric,
}) {
  final me = scheme.parse(version);
  final previous = me == null
      ? null
      : scheme.highest(
          rel.order.where((v) => tags.contains(tagFor(template, v))),
          below: me,
        );
  if (previous != null) {
    return (version: previous, sha: rel.first[previous]!, basis: 'tag');
  }
  final b = rel.before[version];
  return b == null ? null : (version: b, sha: rel.first[b]!, basis: 'history');
}

/// The versions after the latest tagged one (the highest semver with a tag)
/// in first-appearance order that have no tag; with no tag at all, only the
/// current version. A version whose tag is in [local] but not in [tags] (a tag
/// push that failed) is listed too, whatever the anchor. [latest] is the
/// latest tagged version or null.
({List<String> versions, String? latest}) untaggedSinceLatest(
  String template,
  Releases rel,
  Set<String> tags, {
  Set<String> local = const {},
  VersionScheme scheme = VersionScheme.numeric,
}) {
  bool tagged(String v) => tags.contains(tagFor(template, v));
  final latest = scheme.highest(rel.order.where(tagged));
  final Set<String> want;
  if (latest == null) {
    final current = rel.current;
    want = {
      if (current != null &&
          (scheme == VersionScheme.numeric || scheme.parse(current) != null))
        current,
    };
  } else {
    want = {
      for (final v in rel.order.skip(rel.order.indexOf(latest) + 1))
        if (scheme.parse(v) != null) v,
    };
  }
  want.addAll([
    for (final v in rel.order)
      if (local.contains(tagFor(template, v)) && scheme.parse(v) != null) v,
  ]);
  return (
    versions: [
      for (final v in rel.order)
        if (want.contains(v) && !tagged(v)) v,
    ],
    latest: latest,
  );
}

/// Stops with `older_untagged` when a version older than [version] is not
/// published, so a release never lands before an older one. [published] is
/// the tags on origin, [local] the local ones.
void refuseOlderUntagged(
  String template,
  Releases rel,
  Set<String> published,
  Set<String> local,
  String version, {
  String remote = 'origin',
  VersionScheme scheme = VersionScheme.numeric,
}) {
  final me = scheme.parse(version);
  final older = <String>[];
  if (me != null) {
    for (final u in untaggedSinceLatest(
      template,
      rel,
      published,
      local: local,
      scheme: scheme,
    ).versions) {
      final candidate = scheme.parse(u);
      if (candidate != null && candidate.compareTo(me) < 0) older.add(u);
    }
  }
  if (older.isEmpty) return;
  throw ReleaseStop(
    'older_untagged',
    'older version(s) not published (no tag on $remote): ${older.join(', ')}; '
        'publish ${older.first} (tag ${tagFor(template, older.first)}) before $version',
    extra: {'versions': older},
  );
}

final RegExp _subjectPr = RegExp(
  r'\(#(\d+)\)\s*$|^Merge pull request #(\d+)\b',
);

/// The pull request number a commit subject names: a trailing `(#n)` or
/// `Merge pull request #n`, else null.
int? subjectPr(String subject) {
  final m = _subjectPr.firstMatch(subject);
  return m == null ? null : int.parse(m[1] ?? m[2]!);
}

/// Stops with `rebase_release_commit` unless [sha] is a merge commit or a
/// squash commit (its subject ends `(#n)`): a replayed bump is refused.
Future<void> requireReleaseShape(ReleaseGit git, String sha) async {
  final r = await git.run(['log', '-1', '--format=%P%x00%s', sha]);
  if (r.exitCode != 0) {
    throw ReleaseStop(
      'git_failed',
      'git log failed at $sha: ${trimmed(r.stderr)}',
      code: 3,
    );
  }
  final out = lossy(r.stdout).replaceFirst(RegExp(r'\n+$'), '');
  final cut = out.indexOf('\x00');
  final parents = out
      .substring(0, cut)
      .split(RegExp(r'\s+'))
      .where((p) => p.isNotEmpty);
  final subject = out.substring(cut + 1);
  if (parents.length >= 2 || RegExp(r'\(#\d+\)\s*$').hasMatch(subject)) return;
  throw ReleaseStop(
    'rebase_release_commit',
    "the release commit ${sha.substring(0, 12)} ('$subject') is neither a merge "
        'commit nor a commit whose subject ends in (#<n>): the release commit '
        'must be a merge or squash commit (a rebase merge or a direct push '
        'replays the bump as its own commit)',
    extra: {'commit': sha},
  );
}

/// The configured name, otherwise the first visible branch of `main`, `master`.
/// Local history reads do not use tracking refs.
Future<String> detectMain(
  ReleaseGit git,
  String? mainBranch, {
  String? trackingRemote,
}) async {
  if (mainBranch != null) return mainBranch;
  for (final n in const ['main', 'master']) {
    if (await git.succeeds([
          'show-ref',
          '--verify',
          '--quiet',
          'refs/heads/$n',
        ]) ||
        trackingRemote != null &&
            await git.succeeds([
              'show-ref',
              '--verify',
              '--quiet',
              'refs/remotes/$trackingRemote/$n',
            ])) {
      return n;
    }
  }
  return 'main';
}

Future<String> releaseMainBranch(
  ReleaseGit git,
  ReleaseSettings settings,
  String? requested,
) async {
  final target = await git.bindTarget();
  final main = await detectMain(
    git,
    settings.mainBranch,
    trackingRemote: target?.slug == null ? null : git.remote,
  );
  if (requested != null && requested != main) {
    throw ReleaseStop(
      'release_main_mismatch',
      'release must use main branch $main, not $requested',
      code: 2,
    );
  }
  return main;
}

/// The version the primary file reads at [commit] as a `String`; null when
/// the file is absent there; an [Unreadable] carrying the versions it matched
/// when a file matches other than once or the files disagree.
Future<Object?> primaryAt(
  ReleaseGit git,
  List<VersionEntry> entries,
  String commit,
) async {
  final entry = entries.first;
  final tree = CommitTree(git.root, commit);
  final blobs = await tree.readAll(await tree.files(entry.path));
  if (blobs.isEmpty) return null;
  final values = <String>{};
  var once = true;
  // exactly one match per file, as readVersions requires; the files must then agree
  for (final raw in blobs.values) {
    final found = _captures(entry, raw).toList();
    once = once && found.length == 1;
    values.addAll(found);
  }
  return once && values.length == 1 ? values.first : Unreadable(values);
}

/// The version [commit] is judged against: its parent's, or, while that is
/// unreadable and not on [ref], the version of the nearest first-parent
/// ancestor that is readable or on [ref].
Future<Object?> judgedParent(
  ReleaseGit git,
  List<VersionEntry> entries,
  String commit,
  String ref,
) async {
  var at = '$commit^';
  Object? parent = await git.refExists(at)
      ? await primaryAt(git, entries, at)
      : null;
  while (parent is Unreadable) {
    final sha = await git.text(['rev-parse', at]);
    if (await git.isAncestor(sha, ref) || !await git.refExists('$sha^')) break;
    at = '$sha^';
    parent = await primaryAt(git, entries, at);
  }
  return parent;
}

/// Whether the newest of [commits] (newest first) that changed the primary
/// version raised it. An edit that keeps the version (a manifest's
/// dependencies) is skipped, and a bump reverted later on the branch is no
/// bump. Each commit is judged against [judgedParent]: an unreadable parent on
/// the branch is looked past, so a bump made through an unreadable version
/// counts and a stray line added and then removed does not.
///
/// A commit whose immediate parent is unreadable and on the branch is a change
/// when it matched a version that parent did not; it is a bump when each
/// version it matched is greater than the version it is judged against (than
/// each semver of it, when that is unreadable too), else no bump, and the walk
/// stops. Any other commit: one whose own version is unreadable is no change
/// when that version is among those it matched (or it is unreadable too), else
/// a bump only when it matched at least one version and every one is greater.
/// One judged against an unreadable version (on [ref]) is no change when its
/// version is the greatest semver among those matched, no bump when it is a
/// lower one of them, else a bump when greater than every semver among them
/// (or none).
Future<bool> ownBump(
  ReleaseGit git,
  List<VersionEntry> entries,
  List<String> commits,
  String ref,
  VersionScheme scheme,
) async {
  final parse = scheme.parse;
  bool greater(String a, String b) => parse(a)!.compareTo(parse(b)!) > 0;
  for (final c in commits) {
    final mine = await primaryAt(git, entries, c);
    final parent = await judgedParent(git, entries, c, ref);
    if (await git.refExists('$c^')) {
      final direct = await primaryAt(git, entries, '$c^');
      if (direct is Unreadable &&
          !await git.isAncestor(await git.text(['rev-parse', '$c^']), ref)) {
        final matched = mine is Unreadable
            ? mine.versions
            : {if (mine != null) mine as String};
        if (matched.difference(direct.versions).isNotEmpty) {
          final seen = parent is Unreadable
              ? [for (final v in parent.versions) ?parse(v)]
              : [if (parent != null) ?parse(parent as String)];
          return matched.every((v) {
            final value = parse(v);
            return value != null && seen.every((s) => value.compareTo(s) > 0);
          });
        }
      }
    }
    if (mine is Unreadable) {
      if (parent is Unreadable ||
          (parent != null && mine.versions.contains(parent))) {
        continue;
      }
      if (mine.versions.isEmpty) return false;
      if (parent == null || parse(parent as String) == null) return true;
      return mine.versions.every((v) => parse(v) != null && greater(v, parent));
    }
    if (mine == parent) continue;
    if (mine == null) return false;
    final version = mine as String;
    final value = parse(version);
    if (parent is Unreadable) {
      final seen = [for (final v in parent.versions) ?parse(v)];
      if (parent.versions.contains(version)) {
        if (value != null && seen.any((s) => value.compareTo(s) < 0)) {
          return false; // it kept a lower one of its parent's versions: the higher one, a bump, is dropped
        }
        continue; // it kept the highest of its parent's versions, which is on ref: no change
      }
      return seen.isEmpty ||
          value == null ||
          seen.every((s) => value.compareTo(s) > 0);
    }
    return parent == null ||
        value == null ||
        parse(parent as String) == null ||
        greater(version, parent);
  }
  return false;
}

/// A branch that bumped must be greater than [ref]'s version: stops with
/// `version_not_ahead_of_main` otherwise. [version] is the branch's, read at
/// [tip]. An unreadable version at [ref] passes, as an absent one does; an
/// unreadable merge base counts as bumped only when [version] is not among
/// those it matched.
Future<void> checkAheadOf(
  ReleaseGit git,
  List<VersionEntry> entries,
  String ref,
  String version, {
  String tip = 'HEAD',
  bool batch = false,
  VersionScheme scheme = VersionScheme.numeric,
}) async {
  if (!await git.refExists(ref)) {
    throw ReleaseStop('no_main', "main ref '$ref' does not exist");
  }
  final theirs = await primaryAt(git, entries, ref);
  if (theirs == null || theirs is Unreadable) return;
  final base = await git.run(['merge-base', tip, ref]);
  final baseSha = trimmed(base.stdout);
  final baseVersion = base.exitCode == 0 && baseSha.isNotEmpty
      ? await primaryAt(git, entries, baseSha)
      : null;
  var bumped = baseVersion is Unreadable
      ? !baseVersion.versions.contains(version)
      : baseVersion != version;
  if (!bumped) {
    final r = await git.run([
      'log',
      '--no-merges',
      '--topo-order',
      '--format=%H',
      '$ref..$tip',
      '--',
      _pathspec(entries.first.path),
    ]);
    if (r.exitCode != 0) {
      throw ReleaseStop(
        'git_failed',
        'git log failed: ${trimmed(r.stderr)}',
        code: 3,
      );
    }
    bumped = await ownBump(
      git,
      entries,
      trimmed(r.stdout)
          .split(RegExp(r'\s+'))
          .where((s) => s.isNotEmpty)
          .toList(),
      ref,
      scheme,
    );
  }
  final main = theirs as String;
  if (!bumped) return;
  final branchVersion = scheme.parse(version);
  final mainVersion = scheme.readCurrent(main);
  if (branchVersion == null ||
      mainVersion == null ||
      branchVersion.compareTo(mainVersion) <= 0) {
    final advice = batch
        ? 'Remove the bump from this change; use sw release prepare for a batch'
        : 'Rerun bump --to with a version greater than $main';
    throw ReleaseStop(
      'version_not_ahead_of_main',
      "this branch bumped to $version, which is not greater than $ref's $main: "
          'another change reached $ref first. $advice',
      extra: {'version': version, 'main_version': main, 'main': ref},
    );
  }
}
