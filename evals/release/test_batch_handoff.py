"""The explicit release handoff pushes only the prepared commit and verifies its PR."""
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_batch_release import BatchRepo, fx, git_filter, legacy, write_delegating_fake


class TestHandoff(BatchRepo, legacy.GhFlow):
    branch = 'release/v0.6.0'
    ref = 'refs/heads/' + branch

    def setup_batch(self, *, validate=None, github=True, finish='pr',
                    backend='git', fenced=False, files=None, signed=False, submodule=None,
                    prepare=True, **repo_options):
        self.batch_repo(remote=True, finish=finish, **repo_options)
        if github:
            self.connect()
        if fenced:
            settings = self.work / 'openspec/specwright.yaml'
            text = settings.read_text(encoding='utf-8').replace('  fence: false\n', '  login: KintsugiBot\n')
            fx.write(self.work, 'openspec/specwright.yaml', text)
            self.state['tokens']['OtherBot'] = 'tok-other'
        extra = '' if validate is None else f'pr:\n  validate: {json.dumps(validate)}\n'
        if backend != 'git':
            extra += f'vcs: {backend}\n'
        if extra:
            settings = self.work / 'openspec/specwright.yaml'
            fx.write(self.work, 'openspec/specwright.yaml', settings.read_text(encoding='utf-8') + extra)
        if submodule is not None:
            fx.git(self.work, '-c', 'protocol.file.allow=always',
                   'submodule', 'add', submodule.as_posix(), 'validator')
        if signed:
            key = self.tmp / 'signing-key'
            self.run_backend_keygen(key)
            for name, value in (('gpg.format', 'ssh'), ('user.signingkey', str(key)),
                                ('commit.gpgsign', 'true'), ('log.showSignature', 'true')):
                fx.git(self.work, 'config', name, value)
            fx.set_version(self.work, '0.4.3')
        fx.commit(self.work, 'batch settings', files=files, allow_empty=True)
        fx.push(self.work)
        self.save()
        self.preflight_main = self.sha()
        self.backend_env = self.env()
        if backend == 'jj':
            import jjenv

            self.jj = jjenv.require_jj()
            config = self.tmp / 'jj.toml'
            real_git = shutil.which('git')
            origin = (self.tmp / 'origin.git').as_posix()
            url = f'https://github.com/{legacy.CODE_SLUG}.git'
            transport = self.tmp / 'bin' / ('jj-git.exe' if os.name == 'nt' else 'jj-git')
            # jj passes Git global flags before `push` and uses the URL, not the remote name.
            write_delegating_fake(transport.with_name('jj-git'), f"""
import subprocess, sys
args = sys.argv[1:]
rule = {f'url.{origin}.insteadOf={url}'!r}
sys.exit(subprocess.call([{real_git!r}, '-c', rule, *args]))
""")
            config.write_text(f'git.executable-path = {json.dumps(transport.as_posix())}\n', encoding='utf-8')
            self.backend_env.update(JJ_CONFIG=str(config), JJ_USER=fx.NAME, JJ_EMAIL=fx.EMAIL)
            self.run_backend(self.jj, 'git', 'init', '--colocate')
        elif backend == 'gitbutler':
            import butenv

            but = butenv.require_but()
            self.backend_env['E2E_TEST_APP_DATA_DIR'] = str(self.tmp / 'appdata')
            self.run_backend(but, 'config', 'metrics', 'disable')
            self.run_backend(but, 'status', '--json')
        if not prepare:
            return
        self.candidate = self.prepared(env=self.backend_env)
        return self.candidate

    def run_backend_keygen(self, key):
        result = subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(key)],
                                capture_output=True, encoding='utf-8', timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def run_backend(self, *args):
        result = subprocess.run(args, cwd=self.work, env=self.backend_env, capture_output=True,
                                encoding='utf-8', timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def ship(self, *, env=None, login=None, main=None, commit=None):
        handoff = self.candidate['handoff']
        return self.release('ship', '--version', self.candidate['version'], '--commit', commit or self.candidate['commit'],
                            '--main', main or self.candidate['main'], '--destination', handoff['destination'],
                            '--binding', handoff['binding'],
                            *(['--login', login] if login else []), env=env or self.backend_env)

    def remote_tip(self):
        return fx.git(self.tmp / 'origin.git', 'show-ref', '--verify', '--hash', self.ref, check=False)

    def pull(self, *, head=None, base='main'):
        self.state['repos'][legacy.CODE_SLUG]['pulls'] = [{
            'number': 20, 'state': 'open', 'merged_at': None,
            'html_url': f'https://github.com/{legacy.CODE_SLUG}/pull/20',
            'head': {'ref': self.branch, 'sha': head or self.candidate['commit'],
                     'label': f"{legacy.CODE_SLUG.split('/')[0]}:{self.branch}",
                     'repo': {'full_name': legacy.CODE_SLUG}}, 'base': {'ref': base}, 'body': 'Keep this body.'}]
        self.save()

    def assert_no_other_refs(self):
        repo = self.tmp / 'origin.git'
        self.assertEqual(fx.git(repo, 'rev-parse', 'main'), self.preflight_main)
        self.assertEqual(fx.git(repo, 'tag', '-l'), '')

    def test_release_pr_has_pinned_head(self):
        self.setup_batch()
        fx.git(self.work, 'config', 'push.recurseSubmodules', 'only')
        self.assert_created()

    def test_calendar_ship_checks_the_current_main_version(self):
        self.setup_batch(prepare=False, version='2030.12.2', version_files={'VERSION': r'^(\S+)$'},
                         extra_release='  version_scheme: calver\n')
        self.candidate = self.prepared('2031.01.0', env=self.backend_env)
        self.branch = self.candidate['branch']
        self.ref = 'refs/heads/' + self.branch
        fx.git(self.work, 'switch', 'main')
        fx.squash_merge(self.work, 'malformed-current', '2030.13.2', 17)
        fx.push(self.work)
        fx.git(self.work, 'switch', self.branch)
        code, doc, raw = self.ship()
        self.assertEqual(code, 1, raw)
        self.assertEqual(doc['error'], 'bad_current')
        self.assertFalse(self.remote_tip())
        self.assertEqual(fx.git(self.tmp / 'origin.git', 'tag', '-l'), '')

    def test_edited_draft_handoff_pins_commit(self):
        self.setup_batch(prepare=False)
        draft = self.tmp / 'draft.md'
        body = 'Updated notes.\n\nFixed:\n- A fix without a proposal.\n'
        draft.write_bytes(f'<!-- specwright-batch-main: {self.sha()} -->\n\n{body}'.encode())
        self.candidate = self.prepared('0.6.0', '--notes-file', str(draft), env=self.backend_env)
        self.assert_created()
        committed = subprocess.check_output(
            ['git', 'show', f'{self.remote_tip()}:{self.candidate["notes_path"]}'],
            cwd=self.tmp / 'origin.git')
        self.assertEqual(committed, draft.read_bytes())

    @unittest.skipUnless(shutil.which('ssh-keygen'), 'needs ssh-keygen')
    def test_signed_candidate_can_prepare_and_ship_with_signature_display(self):
        self.setup_batch(signed=True)
        commit = fx.git(self.work, 'cat-file', 'commit', self.candidate['commit'])
        self.assertIn('gpgsig -----BEGIN SSH SIGNATURE-----', commit)
        self.assert_created()

    def assert_created(self):
        self.state['repos'][legacy.CODE_SLUG]['head_commits'] = {self.branch: self.candidate['commit']}
        self.save()
        code, doc, raw = self.ship()
        self.assertEqual(code, 0, raw)
        self.assertEqual((doc['action'], self.remote_tip()), ('created', self.candidate['commit']))
        self.assertEqual(doc['pr']['head_sha'], self.candidate['commit'])
        self.assert_no_other_refs()

    def test_jj_handoff_creates_pr_for_exact_bookmark(self):
        self.setup_batch(backend='jj', validate='git ls-files --error-unmatch VERSION')
        fx.git(self.work, 'config', 'push.recurseSubmodules', 'only')
        self.assert_created()

    def test_gitbutler_handoff_creates_pr_for_exact_branch(self):
        self.setup_batch(backend='gitbutler', validate='git ls-files --error-unmatch VERSION')
        fx.git(self.work, 'config', 'push.recurseSubmodules', 'only')
        self.assert_created()

    def test_gitbutler_applied_nonrelease_commit_blocks_prepare(self):
        import butenv

        self.setup_batch(backend='gitbutler', prepare=False)
        but = butenv.require_but()
        self.run_backend(but, 'branch', 'new', 'feat/other')
        fx.write(self.work, 'unrelated.txt', 'Committed only on the applied branch.\n')
        self.run_backend(but, 'commit', '-b', 'feat/other', '-m', 'Add unrelated file',
                         '--json', 'unrelated.txt')
        self.assertStops(self.prepare(env=self.backend_env), 'workspace', 'unapply')
        self.no_branch()

    def test_other_applied_gitbutler_branch_cannot_make_validation_pass(self):
        import butenv

        self.setup_batch(backend='gitbutler', validate='git ls-files --error-unmatch validation-input.txt')
        but = butenv.require_but()
        self.run_backend(but, 'branch', 'new', 'feat/other')
        fx.write(self.work, 'validation-input.txt', 'Only in the other branch.\n')
        self.run_backend(but, 'commit', '-b', 'feat/other', '-m', 'Add input', '--json', 'validation-input.txt')
        self.pull()
        code, doc, raw = self.ship()
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'release_validation_tree_mismatch', raw)
        self.assertEqual(self.remote_tip(), '')
        self.assert_no_other_refs()

    def test_fenced_handoff_refuses_another_account(self):
        self.setup_batch(fenced=True)
        self.assertEqual(self.candidate['handoff']['run_login'], 'KintsugiBot')
        self.pull()
        code, doc, raw = self.ship(login='OtherBot')
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'release_target_changed', raw)
        self.assertEqual(self.remote_tip(), '')
        code, doc, raw = self.ship(login='KintsugiBot')
        self.assertEqual(code, 0, raw)
        self.assertEqual(doc['pr']['head_sha'], self.candidate['commit'])
        self.assertEqual(self.remote_tip(), self.candidate['commit'])
        self.assert_no_other_refs()

    def test_jj_move_after_observing_bookmark_does_not_push_replacement(self):
        self.setup_batch(backend='jj')
        self.pull()
        write_delegating_fake(self.tmp / 'bin' / 'jj', f"""
import subprocess
from pathlib import Path
real, branch = {self.jj!r}, {self.branch!r}
args = sys.argv[1:]
if 'git' in args and args[args.index('git') + 1:args.index('git') + 2] == ['push']:
    subprocess.run([real, 'new', branch, '-m', 'Replacement release tip'], check=True, timeout=15)
    subprocess.run([real, 'bookmark', 'set', branch, '-r', '@'], check=True, timeout=15)
    Path({str(self.tmp / 'bookmark-moved')!r}).touch()
sys.exit(subprocess.call([real, *args], timeout=30))
""")
        code, doc, raw = self.ship()
        self.assertTrue((self.tmp / 'bookmark-moved').exists(), raw)
        self.assertEqual(code, 0, raw)
        self.assertEqual(doc['pr']['head_sha'], self.candidate['commit'])
        self.assertEqual(self.remote_tip(), self.candidate['commit'])
        self.assert_no_other_refs()

    def test_validation_passes_quoted_path_as_one_argument(self):
        self.setup_batch(validate='git ls-files --error-unmatch "path with spaces.txt"',
                         files={'path with spaces.txt': 'Tracked validation input.\n'})
        self.assert_created()

    @unittest.skipUnless(os.name == 'nt', 'platform: Windows .cmd dispatch')
    def test_validator_cmd_cannot_skip_a_later_failing_check(self):
        self.setup_batch(validate='validator-ok.cmd\nexit /b 23',
                         files={'validator-ok.cmd': '@exit /b 0\n'})
        self.pull()
        code, doc, raw = self.ship()
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'validation_failed', raw)
        self.assertIn('exit 23', doc['message'], raw)
        self.assertEqual(self.remote_tip(), '')
        self.assertFalse(any(call['argv'][:2] == ['pr', 'create'] for call in self.gh_calls()))

    def test_submodule_ignore_cannot_hide_validator_input(self):
        self.assert_submodule_ignore_cannot_hide_validator_input('git')

    def test_jj_ignoring_submodule_cannot_hide_validator_input(self):
        self.assert_submodule_ignore_cannot_hide_validator_input('jj')

    def test_jj_ignoring_submodule_blocks_handoff_without_validation(self):
        self.assert_submodule_ignore_cannot_hide_validator_input('jj', validate=False)

    def test_missing_submodule_checkout_stops_before_validation(self):
        module, _ = self.make_validation_submodule()
        self.setup_batch(validate='exit 91', submodule=module)
        fx.git(self.work, 'submodule', 'deinit', '--', 'validator')
        self.assertEqual(fx.git(self.work, 'status', '--porcelain'), '')
        code, doc, raw = self.ship()
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'release_submodule_unavailable', raw)
        self.assertIn('validator', doc['message'], raw)
        self.assertEqual(self.remote_tip(), '')

    def make_validation_submodule(self):
        module = self.tmp / 'module'
        module.mkdir()
        fx.git(module, 'init', '-b', 'main')
        fx.git(module, 'config', 'user.name', fx.NAME)
        fx.git(module, 'config', 'user.email', fx.EMAIL)
        fx.commit(module, 'Passing when checked out', {'result.txt': 'OK\n'})
        passing = fx.git(module, 'rev-parse', 'HEAD')
        fx.commit(module, 'Fails in prepared commit', {'result.txt': 'FAIL\n'})
        return module, passing

    def assert_submodule_ignore_cannot_hide_validator_input(self, backend, *, validate=True):
        module, passing = self.make_validation_submodule()
        validator = (f'"{sys.executable}" -c "from pathlib import Path; import sys; '
                     "sys.exit(Path('validator/result.txt').read_text().strip() != 'OK')\"")
        self.setup_batch(validate=validator if validate else None, submodule=module, backend=backend)
        fx.git(self.work / 'validator', 'switch', '--detach', passing)
        fx.git(self.work, 'config', 'submodule.validator.ignore', 'all')
        self.assertEqual(fx.git(self.work, 'status', '--porcelain'), '')
        code, doc, raw = self.ship()
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'release_branch_not_ready', raw)
        self.assertEqual(self.remote_tip(), '')
        if backend == 'jj':
            self.run_backend(self.jj, 'new', 'main')
            self.assertStops(self.prepare('0.7.0', env=self.backend_env), 'submodule')
            self.assertEqual(fx.git(self.work, 'show-ref', '--verify',
                                    'refs/heads/release/v0.7.0', check=False), '')

    def test_jj_snapshot_limit_cannot_hide_untracked_validator_input(self):
        validator = (f'"{sys.executable}" -c "from pathlib import Path; import sys; '
                     "sys.exit(not Path('local-only.txt').is_file())\"")
        self.setup_batch(backend='jj', validate=validator)
        config = self.tmp / 'jj.toml'
        with config.open('a', encoding='utf-8') as stream:
            stream.write('snapshot.max-new-file-size = "1KiB"\n')
        fx.write(self.work, 'local-only.txt', 'x' * 2048)
        code, doc, raw = self.ship()
        self.assertNotEqual(code, 0, raw)
        self.assertIn('untracked', doc['message'], raw)
        self.assertIn('local-only.txt', doc['message'], raw)
        self.assertEqual(self.remote_tip(), '')
        self.run_backend(self.jj, 'new', 'main')
        self.assertStops(self.prepare('0.7.0', env=self.backend_env), 'untracked', 'local-only.txt')
        self.assertEqual(fx.git(self.work, 'show-ref', '--verify',
                                'refs/heads/release/v0.7.0', check=False), '')

    def test_stale_fsmonitor_cannot_hide_validator_input(self):
        self.setup_batch(validate='exit 17', files={'validator.txt': 'committed\n'})
        self.hook('stale-fsmonitor', "printf 'idle\\000'")
        fx.git(self.work, 'config', 'core.fsmonitor', '.git/hooks/stale-fsmonitor')
        fx.git(self.work, 'config', 'core.fsmonitorHookVersion', '2')
        fx.git(self.work, 'update-index', '--fsmonitor')
        self.assertEqual(fx.git(self.work, 'status', '--porcelain'), '')
        fx.write(self.work, 'validator.txt', 'local edit\n')
        self.assertEqual(fx.git(self.work, 'status', '--porcelain'), '')
        code, doc, raw = self.ship()
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'release_branch_not_ready', raw)
        self.assertEqual(self.remote_tip(), '')

    def test_flagged_local_edit_cannot_make_validation_pass(self):
        validator = (f'"{sys.executable}" -c "from pathlib import Path; import sys; '
                     "sys.exit(Path('validator.txt').read_text().strip() != 'OK')\"")
        self.setup_batch(validate=validator, files={'validator.txt': 'FAIL\n'})
        for flag in ('assume-unchanged', 'skip-worktree'):
            with self.subTest(flag=flag):
                fx.git(self.work, 'update-index', '--' + flag, '--', 'validator.txt')
                fx.write(self.work, 'validator.txt', 'OK\n')
                self.assertEqual(fx.git(self.work, 'status', '--porcelain'), '')
                try:
                    code, doc, raw = self.ship()
                    self.assertNotEqual(code, 0, raw)
                    self.assertIn('validator.txt', doc['message'], raw)
                    self.assertEqual(self.remote_tip(), '')
                finally:
                    fx.write(self.work, 'validator.txt', 'FAIL\n')
                    fx.git(self.work, 'update-index', '--no-' + flag, '--', 'validator.txt')

    def test_untracked_file_blocks_validation_despite_git_config(self):
        self.setup_batch(validate='exit 17')
        fx.git(self.work, 'config', 'status.showUntrackedFiles', 'no')
        fx.write(self.work, 'local-only.txt', 'Untracked validation input.\n')
        code, doc, raw = self.ship()
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'release_branch_not_ready', raw)
        self.assertEqual(self.remote_tip(), '')
        self.assertFalse(any(call['argv'][:2] == ['pr', 'create'] for call in self.gh_calls()))

    def test_invalid_handoff_stops_before_push(self):
        self.setup_batch(validate='exit 17')
        code, doc, raw = self.ship()
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'validation_failed', raw)
        self.assertEqual(self.remote_tip(), '')
        fx.commit(self.work, 'moved local tip', allow_empty=True)
        code, doc, raw = self.ship()
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'release_branch_moved', raw)
        self.assertEqual(self.remote_tip(), '')
        self.assertFalse(any(call['argv'][:2] == ['pr', 'create'] for call in self.gh_calls()))

    def test_push_uses_captured_commit(self):
        self.setup_batch()
        self.pull()
        env = git_filter(self.tmp, "args and args[0] == 'push' and 'release/v0.6.0' in ' '.join(args)", """
    subprocess.run([real, 'commit', '--allow-empty', '-m', 'replacement'], check=True)
    sys.exit(subprocess.call([real, *args]))""", self.env(), fx.transport_git(self.tmp))
        code, doc, raw = self.ship(env=env)
        self.assertEqual(code, 0, raw)
        self.assertNotEqual(self.sha(), self.candidate['commit'])
        self.assertEqual(self.remote_tip(), self.candidate['commit'])
        self.assert_no_other_refs()

    def test_concurrent_remote_branch_is_not_advanced(self):
        self.setup_batch()
        self.pull()
        remote = self.tmp / 'origin.git'
        env = git_filter(self.tmp, "args and args[0] == 'push' and 'release/v0.6.0' in ' '.join(args)", f"""
    subprocess.run([real, '-C', {str(remote)!r}, 'update-ref', {self.ref!r}, {self.preflight_main!r}],
                   check=True)
    sys.exit(subprocess.call([real, *args]))""", self.env(), fx.transport_git(self.tmp))
        code, _, raw = self.ship(env=env)
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(self.remote_tip(), self.preflight_main)
        self.assertFalse(any(call['argv'][:2] == ['pr', 'create'] for call in self.gh_calls()))
        self.assert_no_other_refs()

    def test_fresh_main_version_blocks_handoff(self):
        self.setup_batch()
        self.pull()
        fx.git(self.work, 'switch', 'main')
        reached = fx.squash_merge(self.work, 'another-release', '0.6.0', 42)
        fx.push(self.work)
        fx.git(self.work, 'switch', self.branch)
        for ref in ('refs/heads/main', 'refs/remotes/origin/main'):
            fx.git(self.work, 'update-ref', ref, self.preflight_main)
        code, doc, raw = self.ship()
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'version_not_ahead_of_main', raw)
        self.assertEqual(doc['main_version'], '0.6.0', raw)
        self.assertEqual(fx.git(self.tmp / 'origin.git', 'rev-parse', 'main'), reached)
        self.assertEqual(self.remote_tip(), '')
        self.assertFalse(any(call['argv'][:2] == ['pr', 'create'] for call in self.gh_calls()))

    def test_remote_change_refuses(self):
        self.setup_batch()
        fx.git(self.work, 'remote', 'set-url', 'origin', 'https://github.com/acme/another.git')
        self.assertStops(self.ship(), 'destination')
        self.assertEqual(self.remote_tip(), '')
        self.assertFalse(any(call['argv'][:2] == ['pr', 'create'] for call in self.gh_calls()))

    def test_create_retry_reuses_branch(self):
        self.setup_batch()
        self.state['fail'] = [{'match': 'pr create', 'stderr': 'connection dropped'}]
        self.save()
        code, doc, raw = self.ship()
        self.assertNotEqual(code, 0, raw)
        self.assertEqual((doc['branch'], doc['commit'], doc['main']),
                         (self.branch, self.candidate['commit'], 'main'))
        self.assertEqual(doc['handoff'], self.candidate['handoff'])
        self.assertEqual(self.remote_tip(), self.candidate['commit'])
        del self.state['fail']
        self.pull()
        env = git_filter(self.tmp, "args and args[0] == 'push'", """
    print('unexpected second push', file=sys.stderr)
    sys.exit(1)""", self.env(), fx.transport_git(self.tmp))
        code, doc, raw = self.ship(env=env)
        self.assertEqual(code, 0, raw)
        self.assertEqual(doc['action'], 'found')
        self.assertEqual(doc['pr']['number'], 20)

    def test_push_readback_failure_reports_unknown_until_retry(self):
        self.setup_batch()
        self.pull()
        remote = self.tmp / 'origin.git'
        failed = self.tmp / 'readback-failed'
        env = git_filter(self.tmp, f"args[:1] == ['push'] or "
                         f"(args[:1] == ['ls-remote'] and args[-1] == {self.ref!r})", f"""
    from pathlib import Path
    failed = Path({str(failed)!r})
    if args[0] == 'push' and failed.exists():
        sys.exit('unexpected second push')
    if args[0] == 'ls-remote' and not failed.exists():
        tip = subprocess.run([real, '-C', {str(remote)!r}, 'rev-parse', '--verify', {self.ref!r}],
                             capture_output=True, timeout=10)
        if tip.returncode == 0:
            failed.touch()
            sys.exit('lost connection after push')
    sys.exit(subprocess.call([real, *args], timeout=15))""", self.env(), fx.transport_git(self.tmp))
        code, doc, raw = self.ship(env=env)
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'remote_branch_unreadable', raw)
        self.assertIsNone(doc['branch_pushed'], raw)
        self.assertEqual(self.remote_tip(), self.candidate['commit'])
        self.assertFalse(any(call['argv'][:2] == ['pr', 'create'] for call in self.gh_calls()))
        code, doc, raw = self.ship(env=env)
        self.assertEqual(code, 0, raw)
        self.assertEqual(doc['action'], 'found')
        self.assert_no_other_refs()

    def test_handoff_token_cannot_be_reused_with_a_new_commit(self):
        self.setup_batch()
        path = self.candidate['notes_path']
        fx.write(self.work, path, (self.work / path).read_text(encoding='utf-8') + 'Replacement body.\n')
        fx.git(self.work, 'commit', '--amend', '--no-edit', '--', path)
        replacement = self.sha()
        self.pull(head=replacement)
        code, doc, raw = self.ship(commit=replacement)
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'release_target_changed', raw)
        self.assertEqual(self.remote_tip(), '')

    def test_handoff_token_cannot_be_reused_with_a_new_base(self):
        self.setup_batch()
        fx.git(self.work, 'branch', '-m', 'main', 'master')
        fx.push(self.work, 'master')
        fx.git(self.work, 'update-ref', '-d', 'refs/remotes/origin/main')
        self.pull(base='master')
        code, doc, raw = self.ship(main='master')
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'release_target_changed', raw)
        self.assertEqual(self.remote_tip(), '')

    def test_checkout_switch_during_fetch_blocks_handoff_retry(self):
        self.setup_batch(validate='git ls-files --error-unmatch other-branch-only.txt')
        fx.push(self.work, self.ref)
        fx.git(self.work, 'switch', '-c', 'feat/other')
        fx.commit(self.work, 'Add another branch input', {'other-branch-only.txt': 'Other branch only.\n'})
        fx.git(self.work, 'switch', self.branch)
        self.state['repos'][legacy.CODE_SLUG]['head_commits'] = {self.branch: self.candidate['commit']}
        self.save()
        env = git_filter(self.tmp, "args and args[0] == 'fetch'", """
    subprocess.run([real, 'switch', 'feat/other'], check=True)
    sys.exit(subprocess.call([real, *args]))""", self.backend_env, fx.transport_git(self.tmp))
        code, doc, raw = self.ship(env=env)
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'release_branch_not_ready', raw)
        self.assertEqual(self.remote_tip(), self.candidate['commit'])
        self.assertFalse(any(call['argv'][:2] == ['pr', 'create'] for call in self.gh_calls()))

    def test_pr_wrong_head_or_base_refused(self):
        self.setup_batch()
        self.pull(head=self.preflight_main)
        code, doc, raw = self.ship()
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'release_pr_mismatch', raw)
        self.pull(base='dev')
        code, doc, raw = self.ship()
        self.assertNotEqual(code, 0, raw)
        self.assertEqual(doc['error'], 'wrong_base', raw)
        self.assertFalse(any(call['argv'][:2] == ['pr', 'create'] for call in self.gh_calls()))

    def test_local_finish_reports_manual_handoff(self):
        self.setup_batch(github=False, finish='local')
        self.assertIsNone(self.candidate['handoff'])
        self.assertEqual(self.remote_tip(), '')
        self.assertEqual(self.gh_calls(), [])


if __name__ == '__main__':
    unittest.main()
