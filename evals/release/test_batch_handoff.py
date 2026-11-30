"""The explicit release handoff pushes only the prepared commit and verifies its PR."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_batch_release import BatchRepo, fx, git_filter, legacy


class TestHandoff(BatchRepo, legacy.GhFlow):
    branch = 'release/v0.6.0'
    ref = 'refs/heads/' + branch

    def setup_batch(self, *, validate=None, github=True, finish='pr'):
        self.batch_repo(remote=True, finish=finish)
        if github:
            self.connect()
        if validate is not None:
            settings = self.work / 'openspec/specwright.yaml'
            fx.write(self.work, 'openspec/specwright.yaml', settings.read_text(encoding='utf-8') +
                     'pr:\n  validate: ' + fx.yaml_quote(validate) + '\n')
        fx.commit(self.work, 'batch settings', allow_empty=True)
        fx.push(self.work)
        self.save()
        self.preflight_main = self.sha()
        self.candidate = self.prepared(env=self.env())
        return self.candidate

    def ship(self, *, env=None):
        handoff = self.candidate['handoff']
        return self.release('ship', '--version', '0.6.0', '--commit', self.candidate['commit'],
                            '--main', self.candidate['main'], '--destination', handoff['destination'],
                            '--binding', handoff['binding'], env=env or self.env())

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
        self.state['repos'][legacy.CODE_SLUG]['head_commits'] = {self.branch: self.candidate['commit']}
        self.save()
        code, doc, raw = self.ship()
        self.assertEqual(code, 0, raw)
        self.assertEqual((doc['action'], self.remote_tip()), ('created', self.candidate['commit']))
        self.assertEqual(doc['pr']['head_sha'], self.candidate['commit'])
        self.assert_no_other_refs()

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
