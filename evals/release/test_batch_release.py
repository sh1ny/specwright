"""Batch release workflow against scratch repositories and their remotes."""
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_release as legacy

fx = legacy.fx


class TestMode(legacy.Flow):
    def test_invalid_mode_before_writes(self):
        self.repo(extra_release='  mode: weekly\n')
        before = fx.snapshot(self.work)
        called = self.tmp / 'git-called'
        env = wrap_command(self.tmp, 'git', f"""
from pathlib import Path
Path({str(called)!r}).touch()
sys.exit('release settings must be checked before Git')
""")
        code, doc, raw = self.release('bump', '--to', '0.5.0', env=env)
        self.assertEqual(code, 1, raw)
        self.assertEqual(doc['error'], 'bad_settings', raw)
        self.assertRegex(doc['message'], r'weekly.*per-change.*batch')
        self.assertFalse(called.exists())
        self.assertEqual(fx.snapshot(self.work), before)
        proposal = self.work / 'proposal.md'
        proposal.write_text(legacy.section('A change.', fixed=['A fix.']), encoding='utf-8')
        self.assertEqual(self.release('notes', '--proposal', str(proposal), env=env)[0], 0)
        self.assertFalse(called.exists())

    def test_batch_refuses_bump(self):
        self.repo(extra_release='  mode: batch\n  auto: true\n')
        before = fx.snapshot(self.work)
        self.assertStops(self.release('bump', '--to', '0.5.0'), 'release prepare')
        self.assertEqual(fx.snapshot(self.work), before)

    def test_batch_conflict_names_prepare(self):
        self.repo(extra_release='  mode: batch\n')
        fx.git(self.work, 'switch', '-c', 'feat/duplicate')
        fx.squash_merge(self.work, 'duplicate', '0.5.0', 12)
        fx.git(self.work, 'switch', 'main')
        fx.squash_merge(self.work, 'landed', '0.5.0', 13)
        fx.git(self.work, 'switch', 'feat/duplicate')
        out = self.release('check', '--main', 'main', '--branch', 'feat/duplicate')
        self.assertStops(out, '0.5.0', 'Remove the bump', 'release prepare')
        self.assertEqual(out[1]['error'], 'version_not_ahead_of_main')

    def test_batch_check_can_accept_an_in_flight_higher_bump(self):
        self.repo(extra_release='  mode: batch\n')
        fx.git(self.work, 'switch', '-c', 'feat/higher')
        fx.squash_merge(self.work, 'higher', '0.5.0', 12)
        fx.git(self.work, 'switch', 'main')
        fx.squash_merge(self.work, 'landed', '0.4.1', 13)
        fx.git(self.work, 'switch', 'feat/higher')
        code, doc, raw = self.release('check', '--main', 'main', '--branch', 'feat/higher')
        self.assertEqual(code, 0, raw)
        self.assertEqual(doc['version'], '0.5.0')


def write_delegating_fake(path, source):
    """A real tool can itself be a shim that searches PATH again."""
    return legacy.fakeexe.write_python_fake(path, f"""
import os, sys
guard = {('SPECWRIGHT_EVAL_FAKE_' + path.name.upper().replace('-', '_'))!r}
if guard in os.environ:
    sys.exit('refusing to re-enter fake tool: ' + sys.argv[0])
os.environ[guard] = '1'
def normalized(path):
    return os.path.normcase(os.path.realpath(path))
fake_dir = normalized({str(path.parent)!r})
os.environ['PATH'] = os.pathsep.join(
    item for item in os.environ.get('PATH', '').split(os.pathsep)
    if normalized(item.strip('"')) != fake_dir
)
""" + source)


def wrap_command(root, name, source, env=None):
    bin_dir = root / 'bin'
    bin_dir.mkdir(exist_ok=True)
    write_delegating_fake(bin_dir / name, source)
    run_env = dict(os.environ if env is None else env)
    run_env['PATH'] = os.pathsep.join((str(bin_dir), run_env.get('PATH', '')))
    return run_env


class TestDelegatingFake(legacy.Base):
    def test_tool_shim_resolves_next_executable_without_reentering_fake(self):
        bin_dir = self.tmp / 'bin'
        installed_dir = self.tmp / 'installed'
        bin_dir.mkdir()
        installed_dir.mkdir()
        installed = legacy.fakeexe.write_python_fake(installed_dir / 'jj', "print('installed jj')\n")
        shim = legacy.fakeexe.write_python_fake(self.tmp / 'shim', """
import os, shutil, subprocess, sys
if 'FIXTURE_SHIM_ENTERED' in os.environ:
    sys.exit('fixture shim would recurse')
os.environ['FIXTURE_SHIM_ENTERED'] = '1'
sys.exit(subprocess.call([shutil.which('jj'), *sys.argv[1:]], timeout=5))
""")
        fake = write_delegating_fake(bin_dir / 'jj', f"""
import subprocess
sys.exit(subprocess.call([{str(shim)!r}, *sys.argv[1:]], timeout=8))
""")
        env = dict(os.environ)
        env['PATH'] = os.pathsep.join((str(bin_dir), str(installed.parent), env['PATH']))
        env.pop('FIXTURE_SHIM_ENTERED', None)
        result = subprocess.run([str(fake), '--version'], cwd=self.tmp, env=env,
                                capture_output=True, encoding='utf-8', timeout=12)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.strip(), 'installed jj')

    def test_even_direct_reentry_stops_before_delegation(self):
        bin_dir = self.tmp / 'bin'
        bin_dir.mkdir()
        fake_path = bin_dir / ('jj.exe' if os.name == 'nt' else 'jj')
        fake = write_delegating_fake(bin_dir / 'jj', f"""
import subprocess
if 'FIXTURE_REENTERED' in os.environ:
    sys.exit('recursive fake reached its body')
os.environ['FIXTURE_REENTERED'] = '1'
sys.exit(subprocess.call([{str(fake_path)!r}], timeout=5))
""")
        result = subprocess.run([str(fake)], cwd=self.tmp, capture_output=True,
                                encoding='utf-8', timeout=8)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('refusing to re-enter fake tool', result.stderr)
        self.assertNotIn('recursive fake reached its body', result.stderr)


def git_filter(root, condition, action, env=None, git=None):
    real = str(git or shutil.which('git'))
    return wrap_command(root, 'git', f"""
import subprocess, sys
real = {real!r}
args = sys.argv[1:]
if {condition}:
{action}
sys.exit(subprocess.call([real, *args]))
""", env)

class BatchRepo(legacy.Flow):
    def batch_repo(self, *, remote=False, extra_release='', **options):
        self.repo(extra_release='  mode: batch\n' + extra_release, **options)
        if not remote:
            fx.git(self.work, 'remote', 'remove', 'origin')
        return self.work

    def archive(self, name, notes=None, **extra):
        return fx.commit(self.work, f'archive {name}', legacy.change_files(name, notes, **extra))

    def prepare(self, version='0.6.0', *args, env=None):
        return self.release('prepare', '--to', version, *args, env=env)

    def prepared(self, version='0.6.0', *args, env=None):
        code, doc, raw = self.prepare(version, *args, env=env)
        self.assertEqual(code, 0, raw)
        return doc

    def no_branch(self, version='0.6.0'):
        self.assertEqual(fx.git(self.work, 'branch', '--list', f'release/v{version}'), '')

    def hook(self, name, script):
        path = self.work / '.git/hooks' / name
        path.write_bytes(('#!/bin/sh\n' + script + '\n').encode('utf-8'))
        path.chmod(0o755)


class TestEditBatchNotes(BatchRepo):
    version = '0.6.0'
    notes_path = 'release-notes/v0.6.0.md'

    def snapshot_checkout(self):
        return (self.sha(), fx.git(self.work, 'symbolic-ref', 'HEAD'),
                (self.work / '.git/index').read_bytes(), fx.snapshot(self.work))

    def assert_unprepared(self, before):
        self.no_branch(self.version)
        self.assertEqual(self.snapshot_checkout(), before)

    def draft_header(self):
        return f'<!-- specwright-batch-main: {self.sha()} -->\n\n'

    def test_preview_round_trips_without_candidate_writes(self):
        self.batch_repo()
        self.archive('first', legacy.section('First.', added=['A new option.']))
        # Git status can refresh the tracked file's stat entry even though its
        # contents haven't changed. Preview must not rewrite the index.
        os.utime(self.work / 'VERSION', (946684800, 946684800))
        before = self.snapshot_checkout()
        header = self.draft_header()
        preview = self.prepared(self.version, '--preview')
        self.assertEqual(preview['draft'],
                         header + 'Changes in v0.6.0:\n\nAdded:\n- A new option.\n')
        self.assertTrue(preview['preview'])
        self.assertEqual(preview['prepared_main'], before[0])
        self.assertEqual(preview['warnings'], [])
        self.assertEqual(preview['range']['to'], before[0])
        self.assertFalse({'branch', 'commit', 'handoff'} & preview.keys())
        self.assert_unprepared(before)
        draft = self.tmp / 'draft.md'
        original = preview['draft'].encode()
        draft.write_bytes(original)
        doc = self.prepared(self.version, '--notes-file', str(draft))
        self.assertEqual(doc['notes_path'], self.notes_path)
        committed = subprocess.check_output(
            ['git', 'show', f'{doc["commit"]}:{self.notes_path}'], cwd=self.work)
        self.assertEqual(committed, original)
        self.assertEqual(draft.read_bytes(), original)

    def test_preview_checks_skip_worktree_before_returning_draft(self):
        self.batch_repo()
        fx.commit(self.work, 'Track another file', {'extra.txt': 'keep\n'})
        fx.git(self.work, 'update-index', '--skip-worktree', '--', 'extra.txt')
        before = self.snapshot_checkout()
        out = self.prepare(self.version, '--preview')
        self.assertStops(out, 'extra.txt', 'skip-worktree')
        self.assertNotIn('draft', out[1])
        self.assert_unprepared(before)

    def test_edited_draft_uses_invocation_path_and_normalizes_crlf(self):
        self.batch_repo()
        self.archive('first', legacy.section('First.', fixed=['Internal test only.']))
        fx.commit(self.work, 'Track a different file of the same name', {'draft.md': 'Not the draft.\n'})
        header = self.draft_header()
        body = 'An introduction for café users.\n\nFixed:\n- Fix a bug without a proposal.\n'
        edited = (header + body).replace('\n', '\r\n').encode()
        draft = self.tmp / 'draft.md'
        draft.write_bytes(edited)
        result = fx.swcall.run(
            ['release', '--dir', str(self.work), 'prepare', '--to', self.version,
             '--notes-file', draft.name], project=self.work, cwd=self.tmp, env=fx.sw_env())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        doc = json.loads(result.stdout)
        self.assertEqual(doc['notes'], body)
        self.assertEqual(fx.git(self.work, 'show', f'{doc["commit"]}:VERSION'), self.version)
        committed = subprocess.check_output(
            ['git', 'show', f'{doc["commit"]}:{self.notes_path}'], cwd=self.work)
        self.assertEqual(committed, (header + body).encode())
        self.assertEqual(draft.read_bytes(), edited)

    def test_invalid_or_stale_draft_does_not_prepare(self):
        self.batch_repo()
        stale_header = self.draft_header()
        self.archive('later')
        header = self.draft_header().encode()
        before = self.snapshot_checkout()
        draft = self.tmp / 'draft.md'
        for contents, problem in (
            (b'', '1 byte'),
            (b'<!-- broken -->\n\nBody.\n', 'preparation comment'),
            (b'\xef\xbb\xbf' + header + b'Body.\n', 'preparation comment'),
            (header + b'\xff\n', 'UTF-8'),
            (header + b'Body\x00.\n', 'NUL'),
            (header + b' \n', 'changelog'),
            (header + b'Body.', 'one LF'),
            (header + b'Body.\n\n', 'one LF'),
            (stale_header.encode() + b'Old notes.\n', 'preview'),
        ):
            with self.subTest(problem=problem):
                draft.write_bytes(contents)
                self.assertStops(self.prepare(self.version, '--notes-file', str(draft)), draft.name, problem)
                self.assert_unprepared(before)
        for path in (self.tmp / 'missing.md', self.tmp):
            with self.subTest(path=path):
                self.assertStops(self.prepare(self.version, '--notes-file', str(path)), path.name, 'regular file')
                self.assert_unprepared(before)

    def test_draft_symlink_is_refused(self):
        self.batch_repo()
        real = self.tmp / 'real.md'
        real.write_bytes((self.draft_header() + 'Valid body.\n').encode())
        link = self.tmp / 'link.md'
        try:
            link.symlink_to(real)
        except OSError as error:
            if os.name != 'nt' or error.winerror != 1314:
                raise
            self.skipTest('Windows runner does not allow symlinks')
        before = self.snapshot_checkout()
        self.assertStops(self.prepare(self.version, '--notes-file', str(link)), link.name, 'regular file')
        self.assert_unprepared(before)

    def test_draft_size_limit_includes_header(self):
        self.batch_repo()
        before = self.snapshot_checkout()
        draft = self.tmp / 'draft.md'
        header = self.draft_header().encode()
        limit = 1024 * 1024
        maximum = header + b'x' * (limit - len(header) - 1) + b'\n'
        draft.write_bytes(maximum + b'x')
        self.assertStops(self.prepare(self.version, '--notes-file', str(draft)), draft.name, '1 MiB')
        self.assert_unprepared(before)
        draft.write_bytes(maximum)
        doc = self.prepared(self.version, '--notes-file', str(draft))
        self.assertEqual(fx.git(self.work, 'cat-file', '-s', f'{doc["commit"]}:{self.notes_path}'), str(limit))

    def test_malformed_draft_options_are_usage_errors(self):
        self.batch_repo()
        before = self.snapshot_checkout()
        for args in (
            ('--preview', '--notes-file', 'draft.md'),
            ('--notes-file',),
            ('--notes-file', ''),
            ('--notes-file', '--preview'),
        ):
            with self.subTest(args=args):
                code, doc, raw = self.prepare(self.version, *args)
                self.assertEqual(code, 2, raw)
                self.assertEqual(doc['error'], 'usage', raw)
                self.assertIn('--notes-file', doc['message'], raw)
                self.assert_unprepared(before)


class TestPrepare(BatchRepo):
    def test_exact_commit_without_a_remote(self):
        self.assert_candidate(remote=False)

    def test_exact_commit(self):
        self.assert_candidate(remote=True)

    def assert_candidate(self, *, remote):
        self.batch_repo(remote=remote)
        base = self.archive('first', legacy.section('First.', added=['A new option.']))
        origin = fx.git(self.tmp / 'origin.git', 'rev-parse', 'main')
        doc = self.prepared()
        branch, commit = doc['branch'], doc['commit']
        self.assertEqual((branch, self.sha(branch), self.sha('main')), ('release/v0.6.0', commit, base))
        self.assertEqual(fx.git(self.work, 'rev-list', '--parents', '-1', commit), f'{commit} {base}')
        self.assertEqual(fx.git(self.work, 'show', '-s', '--format=%s', commit), 'chore(release): v0.6.0')
        self.assertEqual(set(fx.git(self.work, 'diff', '--name-only', base, commit).splitlines()),
                         {*legacy.VERSION_FILES, 'release-notes/v0.6.0.md'})
        self.assertEqual(fx.git(self.work, 'show', f'{commit}:VERSION'), '0.6.0')
        self.assertEqual(doc['notes_path'], 'release-notes/v0.6.0.md')
        self.assertEqual((self.work / doc['notes_path']).read_bytes(),
                         f'<!-- specwright-batch-main: {base} -->\n\nChanges in v0.6.0:\n\nAdded:\n- A new option.\n'.encode())
        bare = self.tmp / 'origin.git'
        self.assertEqual(fx.git(bare, 'for-each-ref', '--format=%(refname) %(objectname)'),
                         f'refs/heads/main {origin}')
        self.assertEqual(fx.git(self.work, 'tag', '-l'), '')

    def test_invalid_checkout_and_target(self):
        self.batch_repo()
        base = self.sha()
        fx.git(self.work, 'config', 'status.showUntrackedFiles', 'no')
        fx.write(self.work, 'untracked', 'dirty')
        self.assertStops(self.prepare(), 'clean')
        self.no_branch()
        (self.work / 'untracked').unlink()
        fx.git(self.work, 'switch', '--detach', base)
        self.assertStops(self.prepare(), 'main')
        fx.git(self.work, 'switch', 'main')
        self.assertStops(self.prepare('0.4.2'), 'greater')
        fx.git(self.work, 'branch', 'release/v0.6.0')
        self.assertStops(self.prepare(), 'release/v0.6.0')
        fx.git(self.work, 'branch', '-d', 'release/v0.6.0')
        fx.commit(self.work, 'existing notes', {'release-notes/v0.6.0.md': 'Do not overwrite.\n'})
        self.assertStops(self.prepare(), 'release-notes/v0.6.0.md')
        self.no_branch()

    def test_hidden_tracked_edit_refuses_before_release_branch(self):
        self.batch_repo()
        fx.commit(self.work, 'Track validator input', {'validator.txt': 'committed\n'})
        fx.git(self.work, 'update-index', '--assume-unchanged', '--', 'validator.txt')
        fx.write(self.work, 'validator.txt', 'local edit\n')
        self.assertEqual(fx.git(self.work, 'status', '--porcelain'), '')
        self.assertStops(self.prepare(), 'validator.txt', 'assume-unchanged')
        self.no_branch()

    def test_existing_notes_omitted_by_sparse_checkout_refuses(self):
        self.batch_repo()
        path = 'release-notes/v0.6.0.md'
        fx.commit(self.work, 'reserve the notes path', {path: 'Do not overwrite.\n'})
        fx.git(self.work, 'sparse-checkout', 'set', 'openspec', 'skills')
        self.assertFalse((self.work / path).exists())
        self.assertEqual(fx.git(self.work, 'status', '--porcelain'), '')
        self.assertStops(self.prepare(), path)
        self.no_branch()
        self.assertFalse((self.work / path).exists())

    def test_missing_sparse_version_glob_match_refuses_before_branch(self):
        self.batch_repo()
        missing = 'skills/specwright-debug/SKILL.md'
        fx.git(self.work, 'update-index', '--skip-worktree', '--', missing)
        (self.work / missing).unlink()
        self.assertEqual(fx.git(self.work, 'status', '--porcelain'), '')
        before = fx.snapshot(self.work)
        self.assertStops(self.prepare(), missing)
        self.no_branch()
        self.assertEqual(fx.snapshot(self.work), before)

    def test_version_must_exceed_published(self):
        self.batch_repo()
        fx.squash_merge(self.work, 'higher', '0.7.0', 10)
        self.tag('v0.7.0')
        fx.squash_merge(self.work, 'lower', '0.5.0', 11)
        self.assertStops(self.prepare(), '0.7.0')
        self.no_branch()

    def test_version_preflight(self):
        self.batch_repo()
        fx.commit(self.work, 'bad manifest', {'README.md': fx.readme_text('0.4.1')})
        self.assertStops(self.prepare(), 'README.md')
        self.no_branch()

    def test_failed_commit_leaves_branch(self):
        self.batch_repo()
        base = self.sha()
        self.hook('pre-commit', 'echo "Cannot record the candidate" >&2; exit 1')
        self.assertStops(self.prepare(), 'release/v0.6.0', 'Cannot record the candidate')
        self.assertEqual(self.sha('release/v0.6.0'), base)

    def test_wrong_parent_refused(self):
        self.batch_repo()
        base = self.sha()
        self.hook('post-checkout', 'git -c core.hooksPath=/dev/null commit --allow-empty -m "unexpected parent"')
        self.assertStops(self.prepare(), 'release/v0.6.0')
        self.assertEqual(self.sha('main'), base)

    def test_backend_commit_with_extra_parent_is_left_but_not_reported_ready(self):
        self.batch_repo()
        first = self.sha()
        base = self.archive('prior-main')
        self.hook('post-commit', f"""
old=$(git rev-parse HEAD) || exit 1
tree=$(git rev-parse 'HEAD^{{tree}}') || exit 1
new=$(git commit-tree "$tree" -p {base} -p {first} -m 'chore(release): v0.6.0') || exit 1
git update-ref HEAD "$new" "$old"
""")
        out = self.prepare()
        self.assertStops(out, 'release/v0.6.0', 'expected commit')
        doc = out[1]
        self.assertEqual((doc.get('error'), doc.get('operation')),
                         ('candidate_mismatch', 'verifying the release commit'))
        commit = self.sha('release/v0.6.0')
        self.assertEqual(fx.git(self.work, 'rev-list', '--parents', '-1', commit),
                         f'{commit} {base} {first}')
        self.assertEqual(self.sha('main'), base)

    def test_hook_edits_candidate_refused(self):
        self.batch_repo()
        self.hook('pre-commit', "printf '\\nExtra text\\n' >>README.md; git add -- README.md")
        self.assertStops(self.prepare(), 'release/v0.6.0', 'README.md')
        self.assertIn('Extra text', fx.git(self.work, 'show', 'release/v0.6.0:README.md'))

    def test_hook_changes_version_mode_refused(self):
        self.batch_repo()
        self.hook('pre-commit', 'git update-index --chmod=+x README.md')
        self.assertStops(self.prepare(), 'release/v0.6.0', 'README.md')
        self.assertTrue(fx.git(self.work, 'ls-tree', 'release/v0.6.0', 'README.md').startswith('100755 '))

    def test_hook_adds_gitlink_hidden_by_diff_config(self):
        self.batch_repo()
        base = self.sha()
        fx.git(self.work, 'config', 'diff.ignoreSubmodules', 'all')
        self.hook('pre-commit', f'git update-index --add --cacheinfo 160000,{base},vendor')
        out = self.prepare()
        self.assertStops(out, 'release/v0.6.0', 'vendor')
        self.assertEqual(out[1]['error'], 'candidate_mismatch')
        self.assertTrue(fx.git(self.work, 'ls-tree', 'release/v0.6.0', 'vendor').startswith('160000 '))
        self.assertEqual(self.sha('main'), base)

    def test_unreadable_committed_path_names_retained_branch(self):
        self.batch_repo()
        base = self.sha()
        env = git_filter(self.tmp, "args[:2] == ['diff', '--name-only'] and '-z' in args", r"""
    sys.stdout.buffer.write(b'vendor-\xff\0')
    sys.exit(0)""")
        code, doc, raw = self.prepare(env=env)
        self.assertEqual(code, 1, raw)
        self.assertEqual((doc['error'], doc['branch'], doc['operation']),
                         ('candidate_mismatch', 'release/v0.6.0', 'verifying the release commit'), raw)
        self.assertNotEqual(self.sha('refs/heads/release/v0.6.0'), base)
        self.assertEqual(self.sha('main'), base)

    def test_hook_commits_notes_as_symlink_refused(self):
        self.batch_repo()
        path = 'release-notes/v0.6.0.md'
        self.hook('pre-commit', f"oid=$(git rev-parse ':{path}') || exit 1\n"
                               f'git update-index --cacheinfo "120000,$oid,{path}"')
        code, doc, raw = self.prepare()
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc.get('branch'), 'release/v0.6.0', raw)
        self.assertIn(path, doc['message'], raw)
        mode, _, oid = fx.git(self.work, 'ls-tree', 'release/v0.6.0', path).split('\t')[0].split()
        self.assertEqual(mode, '120000')
        self.assertEqual(fx.git(self.work, 'hash-object', '--no-filters', path), oid)

    def test_checkout_hook_failure(self):
        self.batch_repo()
        base, before = self.sha(), fx.snapshot(self.work)
        self.hook('post-checkout', 'echo "checkout hook refused" >&2; exit 1')
        self.assertStops(self.prepare(), 'release/v0.6.0', 'checkout hook refused')
        self.assertEqual(self.sha('release/v0.6.0'), base)
        self.assertEqual(fx.snapshot(self.work), before)

    def test_same_stamp_source_install_enables_prepare(self):
        self.batch_repo()
        self.archive('included')
        stamp = self.work / fx.swcall.STAMP
        stamped = stamp.read_bytes()
        built = Path(fx.swcall.argv([])[0])
        home = self.tmp / 'install-home'
        target = home / '.specwright/bin' / stamped.decode().strip() / (
            'sw.exe' if os.name == 'nt' else 'sw')
        target.parent.mkdir(parents=True)
        env = dict(os.environ, SPECWRIGHT_HOME=str(home))
        version = fx.swcall.version()
        legacy.fakeexe.write_python_fake(target.with_name('sw'), f"""
import json, sys
if sys.argv[1:] == ['version', '--json']:
    print(json.dumps({{'version': {version!r}, 'interface': 3}}))
elif sys.argv[1:3] == ['release', 'prepare']:
    sys.exit('unknown release subcommand: prepare')
else:
    sys.exit('unexpected command')
""")

        def run(executable, *args):
            return subprocess.run([str(executable), *args], cwd=self.work, env=env,
                                  capture_output=True, encoding='utf-8', timeout=75)

        before = fx.snapshot(self.work)
        self.assertEqual(json.loads(run(target, 'version', '--json').stdout)['version'], version)
        unavailable = run(target, 'release', 'prepare', '--to', '0.6.0')
        self.assertNotEqual(unavailable.returncode, 0, unavailable.stdout)
        self.assertIn('unknown release subcommand: prepare', unavailable.stderr)
        self.assertEqual(fx.snapshot(self.work), before)
        self.no_branch()

        exclude = self.work / '.git/info/exclude'
        with exclude.open('a', encoding='utf-8') as f:
            f.write('\n/.omp/\n/openspec/schemas/\n/openspec/.specwright/\n')
        source = str(legacy.ROOT)
        install = run(built, 'update', 'sw-install', '--build', str(built), '--download', source)
        self.assertEqual(install.returncode, 0, install.stdout + install.stderr)
        args = ('--code', '.', '--skills', '.omp/skills', '--agents', 'omp=.omp/agents',
                '--download', source, '--ref', 'batch-source')
        for phase in ('plan', 'stage', 'swap', 'finish'):
            done = run(target, 'update', phase, *args)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        installed_skill = self.work / '.omp/skills/specwright-release/SKILL.md'
        source_skill = legacy.ROOT / 'skills/specwright-release/SKILL.md'
        self.assertEqual(installed_skill.read_bytes(), source_skill.read_bytes())
        self.assertEqual(fx.git(self.work, 'status', '--porcelain'), '')
        self.assertEqual({p: (self.work / p).read_bytes() for p in legacy.VERSION_FILES},
                         {p: before[p] for p in legacy.VERSION_FILES})
        self.assertEqual(stamp.read_bytes(), stamped)

        ready = run(target, 'release', 'prepare', '--to', '0.6.0')
        self.assertEqual(ready.returncode, 0, ready.stdout + ready.stderr)
        doc = json.loads(ready.stdout)
        self.assertEqual(self.sha('release/v0.6.0'), doc['commit'])
        self.assertIn('- included', doc['notes'])
        self.assertEqual(stamp.read_bytes(), stamped)


class TestRange(BatchRepo):
    def test_batch_ignores_historical_tags_from_another_scheme(self):
        self.batch_repo(version='9000.1.0', version_files={'VERSION': r'^(\S+)$'},
                        extra_release='  version_scheme: calver\n')
        self.archive('before-change-of-scheme')
        self.tag('v9000.1.0')
        fx.squash_merge(self.work, 'adopt-calendar', '2030.12.2', 17)
        doc = self.prepared('2031.01.0')
        self.assertIn('- before-change-of-scheme', doc['notes'])
        self.assertEqual(doc['tag'], 'v2031.01.0')

    def test_batch_semver_tag_precedence_breaks_ties_by_history(self):
        self.batch_repo(version='1.4.0+build.1', version_files={'VERSION': r'^(\S+)$'},
                        extra_release='  version_scheme: semver\n')
        self.tag('v1.4.0+build.1')
        fx.squash_merge(self.work, 'older-tag', '1.4.0+build.2', 17)
        self.tag('v1.4.0+build.2')
        self.archive('after-latest-tag')
        doc = self.prepared('1.5.0-rc.1+build.3')
        self.assertNotIn('- older-tag', doc['notes'])
        self.assertIn('- after-latest-tag', doc['notes'])
        self.assertEqual(doc['tag'], 'v1.5.0-rc.1+build.3')
        self.assertEqual(doc['notes_path'], 'release-notes/v1.5.0-rc.1+build.3.md')

    def test_incompatible_current_version_stops_batch_prepare(self):
        self.batch_repo(version='1.4.0', version_files={'VERSION': r'^(\S+)$'},
                        extra_release='  version_scheme: calver\n')
        before = fx.snapshot(self.work)
        out = self.prepare('2031.01.0')
        self.assertEqual(out[0], 1, out[2])
        self.assertEqual(out[1]['error'], 'bad_current')
        self.no_branch('2031.01.0')
        self.assertEqual(fx.snapshot(self.work), before)

    def test_crosses_untagged_versions(self):
        self.batch_repo()
        self.archive('old')
        fx.squash_merge(self.work, 'tagged', '0.4.3', 10)
        self.tag('v0.4.3')
        fx.set_version(self.work, '0.5.0')
        fx.commit(self.work, 'Release one change (#11)', legacy.change_files(
            'never-tagged', legacy.section('Summary for the old single change.', added=['Add the first option.']),
            legacy.native_bump_task('0.5.0')))
        fx.squash_merge(self.work, 'also-untagged', '0.5.1', 12)
        self.archive('last-in-batch')
        doc = self.prepared()
        notes = doc['notes']
        self.assertTrue(notes.startswith('Changes in v0.6.0:\n\n'), notes)
        self.assertNotIn('Summary for the old single change.', notes)
        rows = ['- Add the first option. (#11)', '- also-untagged', '- last-in-batch']
        offsets = [notes.index(row) for row in rows]
        self.assertEqual(offsets, sorted(offsets))
        self.assertNotIn('- tagged', notes)
        self.assertEqual(fx.git(self.work, 'tag', '-l'), 'v0.4.3')

    @unittest.skipIf(os.name == 'nt', 'platform: Windows filenames cannot contain quotes')
    def test_nested_prefix_preserves_git_quoted_paths_and_order(self):
        self.batch_repo()
        prefix = 'physical roots/plan"quoted\nroot/openspec'
        for name, number in [('z-first', 41), ('a-second', 42)]:
            fx.commit(self.work, f'Archive {name} (#{number})', {
                path.replace('openspec/', prefix + '/', 1): body
                for path, body in fx.archive_files(name, why=f'Why for {name}.').items()
            })
        notes = self.prepared('0.6.0', '--prefix', prefix)['notes']
        self.assertLess(notes.index('- z-first'), notes.index('- a-second'), notes)
        self.assertIn('Why for z-first.', notes)
        self.assertIn('Why for a-second.', notes)
        self.assertIn('#41', notes)
        self.assertIn('#42', notes)

    def test_merge_archive_keeps_order_and_pr_when_merge_diffs_are_off(self):
        self.batch_repo()
        fx.git(self.work, 'config', 'log.diffMerges', 'off')
        fx.git(self.work, 'switch', '-c', 'feat/archiving')
        self.archive('z-merged')
        fx.git(self.work, 'switch', 'main')
        fx.git(self.work, 'merge', '--no-ff', '-m', 'Merge archive (#51)', 'feat/archiving')
        fx.commit(self.work, 'Archive later (#52)', fx.archive_files('a-later'))
        notes = self.prepared()['notes']
        self.assertLess(notes.index('- z-merged'), notes.index('- a-later'), notes)
        merged_line = next(line for line in notes.splitlines() if line.startswith('- z-merged'))
        self.assertIn('#51', merged_line)
        self.assertNotIn('#52', merged_line)

    def test_first_batch(self):
        self.batch_repo()
        self.archive('before-bump')
        fx.squash_merge(self.work, 'after-bump', '0.5.0', 11)
        self.assertIn('- before-bump', self.prepared()['notes'])

    def test_lightweight_boundary(self):
        for with_notes in (True, False):
            with self.subTest(with_notes=with_notes):
                self.work = fx.make_repo(self.tmp / str(with_notes), extra_release='  mode: batch\n')
                fx.git(self.work, 'remote', 'remove', 'origin')
                base = self.archive('already-mentioned')
                self.archive('between-prepare-and-merge')
                files = {'release-notes/v0.5.0.md': f'<!-- specwright-batch-main: {base} -->\n\nPrevious body.\n'} if with_notes else None
                fx.squash_merge(self.work, 'version-commit', '0.5.0', 10, extra_files=files)
                self.tag('v0.5.0')
                self.archive('next-archive')
                notes = self.prepared()['notes']
                self.assertIn('- next-archive', notes)
                self.assertNotIn('- already-mentioned', notes)
                self.assertEqual('- between-prepare-and-merge' in notes, with_notes)

    def test_invalid_boundary(self):
        self.batch_repo()
        fx.squash_merge(self.work, 'bad-notes', '0.5.0', 10, extra_files={
            'release-notes/v0.5.0.md': '<!-- specwright-batch-main: missing -->\n\nBody.\n'})
        self.tag('v0.5.0')
        self.assertStops(self.prepare(), 'release-notes/v0.5.0.md')
        self.no_branch()

    def test_well_formed_boundary_on_second_parent_refuses(self):
        self.batch_repo()
        fx.git(self.work, 'switch', '-c', 'feat/side')
        side = self.archive('side')
        fx.git(self.work, 'switch', 'main')
        fx.git(self.work, 'merge', '--no-ff', '--no-commit', 'feat/side')
        fx.set_version(self.work, '0.5.0')
        path = 'release-notes/v0.5.0.md'
        fx.commit(self.work, 'Merge previous release', {
            path: f'<!-- specwright-batch-main: {side} -->\n\nPrevious notes.\n',
        })
        self.tag('v0.5.0')
        self.assertStops(self.prepare(), path, 'first-parent')
        self.no_branch()

    def test_unreadable_boundary(self):
        self.batch_repo()
        base = self.sha()
        fx.squash_merge(self.work, 'prior-batch', '0.5.0', 10, extra_files={
            'release-notes/v0.5.0.md': f'<!-- specwright-batch-main: {base} -->\n\nBody.\n'})
        self.tag('v0.5.0')
        blob = self.sha('HEAD:release-notes/v0.5.0.md')
        loose = self.work / '.git/objects' / blob[:2] / blob[2:]
        loose.chmod(0o600)
        loose.unlink()
        code, doc, raw = self.prepare()
        self.assertNotEqual(code, 0, raw)
        self.assertIn('release-notes/v0.5.0.md', doc['message'])
        self.no_branch()

    def test_unreadable_primary_history_refused(self):
        self.batch_repo()
        fx.squash_merge(self.work, 'previously-released', '0.5.0', 10)
        self.tag('v0.5.0')
        blob = self.sha('v0.5.0:VERSION')
        fx.squash_merge(self.work, 'unpublished', '0.5.1', 11)
        loose = self.work / '.git/objects' / blob[:2] / blob[2:]
        loose.chmod(0o600)
        loose.unlink()
        before = fx.snapshot(self.work)
        code, doc, raw = self.prepare()
        self.assertNotEqual(code, 0, raw)
        self.assertIn('VERSION', doc['message'], raw)
        self.no_branch()
        self.assertEqual(fx.snapshot(self.work), before)

    def test_local_tag_failure(self):
        self.batch_repo()
        env = git_filter(self.tmp, "args[:2] == ['tag', '-l']", """
    print('cannot read tag inventory', file=sys.stderr)
    sys.exit(1)""")
        code, doc, raw = self.prepare(env=env)
        self.assertEqual(code, 3, raw)
        self.assertIn('cannot read tag inventory', doc['message'])
        self.no_branch()

    def test_local_tag_columns_cannot_hide_release_boundary(self):
        self.batch_repo()
        self.tag('v0.4.2')
        self.archive('already-released')
        fx.squash_merge(self.work, 'second-release', '0.5.0', 12)
        self.tag('v0.5.0')
        self.archive('new-archive')
        fx.git(self.work, 'config', 'column.tag', 'always')
        doc = self.prepared()
        self.assertEqual(doc['previous']['tag'], 'v0.5.0')
        self.assertIn('- new-archive', doc['notes'])
        self.assertNotIn('- already-released', doc['notes'])

    def test_shallow_history_refused(self):
        self.batch_repo(remote=True)
        self.archive('old')
        self.archive('new')
        fx.push(self.work)
        clone = self.tmp / 'shallow'
        fx.git(self.tmp, 'clone', '--depth=1', (self.tmp / 'origin.git').as_uri(), str(clone))
        fx.git(clone, 'remote', 'remove', 'origin')
        fx.stamp_version(clone)
        self.work = clone
        code, doc, raw = self.release('untagged', '--local')
        self.assertEqual(code, 0, raw)
        self.assertEqual([row['version'] for row in doc['untagged']], ['0.4.2'])
        self.assertStops(self.prepare(), 'history')
        self.no_branch()

    def test_unusable_remote_anchor(self):
        self.batch_repo(remote=True)
        fx.squash_merge(self.work, 'landed', '0.5.0', 11)
        self.tag('v0.5.0', 'HEAD^')
        fx.push(self.work, 'refs/tags/v0.5.0')
        self.assertStops(self.prepare(), 'v0.5.0')
        self.no_branch()

    def test_remote_only_tags_set_boundary(self):
        self.batch_repo(remote=True)
        self.archive('old')
        fx.squash_merge(self.work, 'tagged', '0.4.3', 10)
        self.tag('v0.4.3')
        fx.push(self.work, 'refs/tags/v0.4.3')
        fx.git(self.work, 'tag', '-d', 'v0.4.3')
        fx.squash_merge(self.work, 'local-tag-only', '0.5.0', 11)
        self.tag('v0.5.0')
        notes = self.prepared()['notes']
        self.assertIn('- local-tag-only', notes)
        self.assertNotIn('- old', notes)

    def test_off_main_tag(self):
        self.batch_repo()
        self.archive('old')
        self.tag('v0.4.2', 'HEAD^')
        fx.git(self.work, 'switch', '-c', 'feat/not-main')
        fx.squash_merge(self.work, 'off-main', '7.0.0', 10)
        self.tag('v7.0.0')
        fx.git(self.work, 'switch', 'main')
        notes = self.prepared()['notes']
        self.assertIn('- old', notes)
        self.assertNotIn('- off-main', notes)

    def test_highest_main_semver(self):
        self.batch_repo()
        fx.squash_merge(self.work, 'higher', '0.5.0', 10)
        self.tag('v0.5.0')
        fx.squash_merge(self.work, 'lower', '0.4.3', 11)
        self.tag('v0.4.3')
        self.assertIn('- lower', self.prepared()['notes'])

    def test_branch_only_archive(self):
        self.batch_repo()
        fx.git(self.work, 'switch', '-c', 'feat/not-merged')
        self.archive('not-merged')
        fx.git(self.work, 'switch', 'main')
        self.archive('merged')
        notes = self.prepared()['notes']
        self.assertIn('- merged', notes)
        self.assertNotIn('- not-merged', notes)

    def test_batch_layout(self):
        self.batch_repo()
        self.archive('fallback')
        self.archive('add', legacy.section('Do not use as batch summary.', added=['New option.']))
        self.archive('fix', legacy.section('Another summary.', fixed=['Fix crash.']))
        self.archive('oversized', legacy.section('Ignored.', changed=['Ignored.']), pad=6500)
        doc = self.prepared()
        self.assertEqual(doc['notes'], 'Changes in v0.6.0:\n\nAdded:\n- New option.\n\nFixed:\n- Fix crash.'
                         '\n\nChanges:\n- fallback: Why of fallback.\n- oversized\n')
        self.assertEqual([w['change'] for w in doc['warnings']], ['oversized'])

    def test_every_fallback_appears_under_changes(self):
        self.batch_repo()
        self.archive('invalid', legacy.section('Invalid.', added=['x' * 501]))
        self.archive('oversized', legacy.section('Oversized.', added=['Ignore this.']), pad=6500)
        doc = self.prepared()
        self.assertEqual(doc['notes'], 'Changes in v0.6.0:\n\nChanges:\n'
                         '- invalid: Why of invalid.\n- oversized\n')
        self.assertEqual([warning['change'] for warning in doc['warnings']], ['invalid', 'oversized'])

    def test_unreadable_proposal_cannot_fall_back_to_its_name(self):
        self.batch_repo()
        self.archive('lost', legacy.section('Not a fallback.', added=['Do not lose this.']))
        path = f'openspec/changes/archive/{fx.DATE}-lost/proposal.md'
        self.remove_blob(self.work, path)
        code, doc, raw = self.prepare()
        self.assertNotEqual(code, 0, raw)
        self.assertIn(path, doc['message'], raw)
        self.no_branch()

    @staticmethod
    def remove_blob(repo, path):
        oid = fx.git(repo, 'rev-parse', f'HEAD:{path}')
        loose = repo / '.git/objects' / oid[:2] / oid[2:]
        loose.chmod(0o600)
        loose.unlink()

    def test_store_range(self):
        self.batch_repo(finish='local')
        store = fx.make_store(self.tmp, [('add-x', 'Merged code.', False),
                                         ('plans', 'Planning only.', True),
                                         ('pending', 'Not on main.', False)])
        fx.commit(self.work, 'merge: add-x', allow_empty=True)
        fx.commit(self.work, 'merge: plans', allow_empty=True)
        store_before = fx.snapshot(store)
        doc = self.prepared('0.6.0', '--store', str(store))
        self.assertIn('Merged code.', doc['notes'])
        self.assertNotIn('Planning only.', doc['notes'])
        self.assertNotIn('Not on main.', doc['notes'])
        self.assertEqual(fx.snapshot(store), store_before)

    def test_non_github_pr_mode_prepares_store_notes_for_manual_merge(self):
        self.batch_repo(remote=True)
        store = fx.make_store(self.tmp, [('released', 'Include this.', False),
                                         ('not-merged', 'Do not include this.', False),
                                         ('archive-marker', 'Not merge evidence.', False)])
        fx.commit(self.work, 'merge: released', allow_empty=True)
        fx.commit(self.work, 'merge: archive-marker\n\nSpecwright-Archive: archive-marker', allow_empty=True)
        doc = self.prepared('0.6.0', '--store', str(store))
        self.assertIn('Include this.', doc['notes'])
        self.assertNotIn('Do not include this.', doc['notes'])
        self.assertNotIn('Not merge evidence.', doc['notes'])
        self.assertIsNone(doc['handoff'])

    def test_unreadable_store_marker_cannot_admit_planning_only_change(self):
        self.batch_repo(finish='local')
        store = fx.make_store(self.tmp, [('plans', 'Planning only.', True)])
        fx.commit(self.work, 'merge: plans', allow_empty=True)
        path = f'openspec/changes/archive/{fx.DATE}-plans/specwright-change.yaml'
        self.remove_blob(store, path)
        code, doc, raw = self.prepare('0.6.0', '--store', str(store))
        self.assertNotEqual(code, 0, raw)
        self.assertIn(path, doc['message'], raw)
        self.no_branch()

    def test_late_store_archive_excluded(self):
        self.batch_repo(finish='local')
        store = fx.make_store(self.tmp)
        fx.commit(self.work, 'merge: late', allow_empty=True)
        first = self.prepared('0.5.0', '--store', str(store))
        self.assertNotIn('Late archive.', first['notes'])
        fx.git(self.work, 'switch', 'main')
        fx.git(self.work, 'merge', '--ff-only', first['branch'])
        self.tag('v0.5.0')
        fx.archive_in_store(store, 'late', 'Late archive.')
        doc = self.prepared('0.6.0', '--store', str(store))
        self.assertNotIn('Late archive.', doc['notes'])

    def test_explicit_store_main_uses_selected_tracking_ref(self):
        self.batch_repo(finish='local')
        store = fx.make_store(self.tmp, [('published', 'Already on store main.', False)])
        fx.git(store, 'remote', 'add', 'origin', '../store-origin.git')
        fx.git(store, 'update-ref', 'refs/remotes/origin/main', 'HEAD')
        fx.archive_in_store(store, 'unpublished', 'Only on the local branch.')
        for name in ('published', 'unpublished'):
            fx.commit(self.work, f'merge: {name}', allow_empty=True)
        doc = self.prepared('0.6.0', '--store', str(store), '--store-main', 'main')
        self.assertIn('Already on store main.', doc['notes'])
        self.assertNotIn('Only on the local branch.', doc['notes'])

    def test_store_main_default_override_and_selected_remote(self):
        self.batch_repo(finish='local', remote=True)
        fx.git(self.work, 'remote', 'rename', 'origin', 'publishing')
        settings = self.work / 'openspec/specwright.yaml'
        original = settings.read_text(encoding='utf-8')
        fx.commit(self.work, 'select code remote', {'openspec/specwright.yaml': original + 'remote: publishing\n'})
        store = fx.make_store(self.tmp, [('origin-archive', 'Default origin tracking archive.', False)])
        origin_head = fx.git(store, 'rev-parse', 'HEAD')
        fx.git(store, 'remote', 'add', 'origin', '../store-origin.git')
        fx.git(store, 'update-ref', 'refs/remotes/origin/main', origin_head)
        fx.git(store, 'switch', '-c', 'master')
        fx.archive_in_store(store, 'master-archive', 'Explicit master tracking archive.')
        master_head = fx.git(store, 'rev-parse', 'HEAD')
        fx.git(store, 'switch', '-c', 'published-main', origin_head)
        fx.archive_in_store(store, 'plans-archive', 'Refreshed plans main archive.')
        plans_head = fx.git(store, 'rev-parse', 'HEAD')
        bare = self.tmp / 'plans.git'
        fx.git(self.tmp, 'init', '-q', '--bare', str(bare))
        fx.git(store, 'remote', 'add', 'plans', str(bare))
        fx.git(store, 'push', '-q', 'plans', 'published-main:refs/heads/main', 'master:refs/heads/master')
        fx.git(store, 'update-ref', 'refs/remotes/plans/main', origin_head)
        fx.git(store, 'switch', 'main')
        fx.archive_in_store(store, 'local-main', 'Local main must not be used.')
        local_main = fx.git(store, 'rev-parse', 'HEAD')
        fx.git(store, 'switch', 'master')
        fx.archive_in_store(store, 'local-only', 'Local master must not be used.')
        local_master = fx.git(store, 'rev-parse', 'HEAD')
        for name in ('origin-archive', 'master-archive', 'plans-archive', 'local-only', 'local-main'):
            fx.commit(self.work, f'merge: {name}', allow_empty=True)

        default = self.prepared('0.6.0', '--store', str(store))['notes']
        self.assertIn('Default origin tracking archive.', default)
        self.assertNotIn('Refreshed plans main archive.', default)
        self.assertNotIn('Local main must not be used.', default)

        fx.git(self.work, 'switch', 'main')
        fx.commit(self.work, 'select store remote', {
            'openspec/specwright.yaml': original + 'remote: publishing\nplanning_store:\n  remote: plans\n',
        })
        fx.git(store, 'fetch', '--no-tags', '--refmap=', 'plans', '+refs/heads/main:refs/remotes/plans/main')
        self.assertEqual(fx.git(store, 'rev-parse', 'plans/main'), plans_head)
        self.assertEqual(fx.git(store, 'rev-parse', 'plans/master'), master_head)
        self.assertEqual(fx.git(store, 'rev-parse', 'origin/main'), origin_head)
        self.assertEqual(fx.git(store, 'rev-parse', 'main'), local_main)
        self.assertEqual(fx.git(store, 'rev-parse', 'master'), local_master)
        configured = self.prepared('0.6.1', '--store', str(store))['notes']
        self.assertIn('Refreshed plans main archive.', configured)
        self.assertNotIn('Explicit master tracking archive.', configured)

        fx.git(self.work, 'switch', 'main')
        explicit = self.prepared('0.6.2', '--store', str(store), '--store-main', 'master')['notes']
        self.assertIn('Explicit master tracking archive.', explicit)
        self.assertNotIn('Refreshed plans main archive.', explicit)
        self.assertNotIn('Local master must not be used.', explicit)

    def test_out_of_range_store_marker_is_not_read(self):
        self.batch_repo(finish='local')
        store = fx.make_store(self.tmp, [('current', 'New code.', False),
                                         ('previous', 'Already shipped.', False)])
        path = f'openspec/changes/archive/{fx.DATE}-previous/specwright-change.yaml'
        fx.commit(store, 'oversized unrelated marker', {path: 'x' * (64 * 1024 + 1)})
        fx.commit(self.work, 'merge: previous', allow_empty=True)
        fx.squash_merge(self.work, 'previous-release', '0.5.0', 12)
        self.tag('v0.5.0')
        fx.commit(self.work, 'merge: current', allow_empty=True)
        doc = self.prepared('0.6.0', '--store', str(store))
        self.assertIn('New code.', doc['notes'])
        self.assertNotIn('Already shipped.', doc['notes'])


class TestStoreDiscovery(BatchRepo, legacy.GhFlow):
    def test_store_discovery_failure(self):
        self.batch_repo(remote=True)
        self.connect()
        fx.commit(self.work, 'select GitHub')
        fx.push(self.work)
        store = fx.make_store(self.tmp, [('add-x', 'X reason.', False)])
        self.state['fail'] = [{'match': 'api .*pulls', 'stderr': 'gh: connection reset'}]
        self.save()
        code, doc, raw = self.prepare('0.6.0', '--store', str(store), env=self.env())
        self.assertEqual(code, 3, raw)
        self.assertEqual(doc['error'], 'pr_discovery_failed', raw)
        self.no_branch()

    def test_off_main_merge_object_is_not_required(self):
        self.batch_repo(remote=True)
        self.connect()
        current = fx.commit(self.work, 'Merge current code', allow_empty=True)
        fx.push(self.work)
        store = fx.make_store(self.tmp, [('rewritten', 'Old code.', False),
                                         ('current', 'New code.', False)])
        off_main = 'a' * 40
        self.assertEqual(fx.git(self.work, 'cat-file', '-t', off_main, check=False), '')
        legacy.TestStoreNotes.pull(self, 41, 'rewritten', off_main)
        legacy.TestStoreNotes.pull(self, 42, 'current', current)
        self.save()
        doc = self.prepared('0.6.0', '--store', str(store), env=self.env())
        self.assertIn('New code.', doc['notes'])
        self.assertNotIn('Old code.', doc['notes'])

    def test_shallow_side_history_cannot_drop_eligible_archive(self):
        self.batch_repo(remote=True)
        self.connect()
        fx.git(self.work, 'switch', '-c', 'feat/side')
        eligible = fx.commit(self.work, 'Eligible code merge', allow_empty=True)
        side = fx.commit(self.work, 'Shallow side boundary', allow_empty=True)
        fx.git(self.work, 'switch', 'main')
        fx.git(self.work, 'merge', '--no-ff', 'feat/side')
        fx.push(self.work)
        fx.write(self.work, '.git/shallow', side + '\n')
        self.assertEqual(fx.git(self.work, 'rev-parse', '--is-shallow-repository'), 'true')
        self.assertNotIn(side, fx.git(self.work, 'rev-list', '--first-parent', 'main').splitlines())
        self.assertNotIn(eligible, fx.git(self.work, 'rev-list', 'main').splitlines())
        store = fx.make_store(self.tmp, [('side', 'Eligible archive.', False)])
        legacy.TestStoreNotes.pull(self, 42, 'side', eligible)
        self.save()
        code, doc, raw = self.prepare('0.6.0', '--store', str(store), env=self.env())
        self.assertEqual(code, 3, raw)
        self.assertEqual(doc['error'], 'incomplete_batch_history', raw)
        self.assertIn('shallow', doc['message'], raw)
        self.no_branch()

    def assert_ancestry_failure_stops(self, *, at_previous):
        self.batch_repo(remote=True)
        self.connect()
        previous = fx.squash_merge(self.work, 'published', '0.5.0', 40)
        self.tag('v0.5.0')
        head = fx.commit(self.work, 'Advance main', allow_empty=True)
        fx.push(self.work)
        fx.push(self.work, 'refs/tags/v0.5.0')
        name = 'already-released' if at_previous else 'eligible'
        commit = previous if at_previous else head
        store = fx.make_store(self.tmp, [(name, 'Planning evidence.', False)])
        legacy.TestStoreNotes.pull(self, 42, name, commit)
        self.save()
        env = git_filter(self.tmp, f"args == ['rev-list', {f'{previous}..{head}'!r}]", """
    print('ancestry object unreadable', file=sys.stderr)
    sys.exit(128)""", self.env(), fx.transport_git(self.tmp))
        code, doc, raw = self.prepare('0.6.0', '--store', str(store), env=env)
        self.assertEqual(code, 3, raw)
        self.assertIn('ancestry object unreadable', doc['message'], raw)
        self.no_branch()

    def test_unreadable_store_merge_range_stops(self):
        self.assert_ancestry_failure_stops(at_previous=False)

    def test_unreadable_store_merge_range_cannot_drop_a_prior_pr(self):
        self.assert_ancestry_failure_stops(at_previous=True)


class TestBackends(BatchRepo):
    def test_jj_draft_commands_do_not_snapshot_dirty_checkout(self):
        import jjenv

        jj = jjenv.require_jj()
        self.batch_repo()
        settings = self.work / 'openspec/specwright.yaml'
        fx.commit(self.work, 'select jj', {'openspec/specwright.yaml':
                  settings.read_text(encoding='utf-8') + 'vcs: jj\n',
                  'tracked.txt': 'original\n'})
        config = self.tmp / 'jj.toml'
        config.write_text('', encoding='utf-8')
        env = {**os.environ, 'JJ_CONFIG': str(config), 'JJ_USER': fx.NAME, 'JJ_EMAIL': fx.EMAIL}

        def run_jj(*args):
            return subprocess.check_output([jj, *args], cwd=self.work, env=env)

        def operation():
            return run_jj('--ignore-working-copy', 'op', 'log', '--no-graph', '-n', '1', '-T', 'id')

        run_jj('git', 'init', '--colocate')
        base = self.sha('main')
        draft = self.tmp / 'draft.md'
        draft.write_bytes(f'<!-- specwright-batch-main: {base} -->\n\nEdited notes.\n'.encode())
        index = self.work / '.git/index'
        tracked = self.work / 'tracked.txt'
        for i, args in enumerate((('--preview',), ('--notes-file', str(draft)))):
            with self.subTest(args=args):
                contents = f'not yet snapshotted {i}\n'.encode()
                tracked.write_bytes(contents)
                op, index_bytes, head = operation(), index.read_bytes(), self.sha()
                self.assertStops(self.prepare('0.6.0', *args, env=env), 'checkout')
                self.assertEqual(operation(), op)
                self.assertEqual(index.read_bytes(), index_bytes)
                self.assertEqual(self.sha(), head)
                self.assertEqual(tracked.read_bytes(), contents)
                self.no_branch()
        tracked.write_bytes(b'original\n')
        op, index_bytes, head = operation(), index.read_bytes(), self.sha()
        self.assertIn('draft', self.prepared('0.6.0', '--preview', env=env))
        self.assertEqual((operation(), index.read_bytes(), self.sha()), (op, index_bytes, head))
        self.no_branch()

    def test_jj_advance_failure(self):
        import jjenv

        jj = jjenv.require_jj()
        self.batch_repo()
        settings = self.work / 'openspec/specwright.yaml'
        fx.commit(self.work, 'select jj', {'openspec/specwright.yaml':
                  settings.read_text(encoding='utf-8') + 'vcs: jj\n'})
        base = self.sha()
        config = self.tmp / 'jj.toml'
        config.write_text('', encoding='utf-8')
        env = {**os.environ, 'JJ_CONFIG': str(config), 'JJ_USER': fx.NAME, 'JJ_EMAIL': fx.EMAIL}
        subprocess.run([jj, 'git', 'init', '--colocate'], cwd=self.work, env=env, check=True,
                       capture_output=True, text=True)
        self.assertTrue(os.path.isabs(jj), jj)
        env = wrap_command(self.tmp, 'jj', f"""
import os, subprocess, sys
args = sys.argv[1:]
if args[:3] == ['bookmark', 'set', 'release/v0.6.0']:
    print('cannot advance release bookmark', file=sys.stderr)
    sys.exit(1)
sys.exit(subprocess.call([{jj!r}, *args]))
""", env)
        self.assertStops(self.prepare(env=env), 'release/v0.6.0', 'cannot advance release bookmark')
        self.assertEqual(self.sha('release/v0.6.0'), base)

    def test_gitbutler_checks_target_and_assignment(self):
        self.batch_repo()
        settings = self.work / 'openspec/specwright.yaml'
        fx.commit(self.work, 'select GitButler', {'openspec/specwright.yaml':
                  settings.read_text(encoding='utf-8') + 'vcs: gitbutler\n'})
        (self.work / '.git/gitbutler').mkdir()
        fx.git(self.work, 'config', 'gitbutler.project.targetRef', 'refs/heads/main')
        current, prior = self.sha('main'), self.sha('main^')
        for target, assignments in ((prior, []), (current, [{'filePath': 'VERSION'}])):
            with self.subTest(target=target):
                state = {'mergeBase': {'commitId': target}, 'stacks': [{
                    'branches': [{'name': 'feat/foreign'}], 'assignedChanges': assignments}]}
                env = wrap_command(self.tmp, 'but', f"""
import sys
match = sys.argv[1:]
if match == ['--version']:
    print('but 0.23.1')
elif match == ['status', '--json']:
    print({json.dumps(state)!r})
else:
    print('unexpected GitButler write', file=sys.stderr)
    sys.exit(1)
""")
                self.assertStops(self.prepare(env=env), 'clean checkout at current main')
                self.no_branch()



if __name__ == '__main__':
    unittest.main()
