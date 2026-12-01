"""Publish reviewed batch notes and retain the tag object across partial writes."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_batch_release import BatchRepo, fx, git_filter, legacy


class TestPublishBatch(BatchRepo, legacy.GhFlow):
    VERSION = '0.5.0'
    TAG = 'v0.5.0'
    NOTES_PATH = 'release-notes/v0.5.0.md'
    BODY = 'Changes in v0.5.0:\n\nAdded:\n- Café mode.\n'

    def project(self, *, remote=True, github=True, **options):
        self.batch_repo(remote=remote, **options)
        if github:
            self.connect()
            fx.commit(self.work, 'select GitHub')
            fx.push(self.work)
        self.save()
        return self.sha()

    def candidate(self, *, github=True, remote=True, notes=True, **options):
        main = self.project(github=github, remote=remote, **options)
        return self.write_candidate(main, notes=notes, github=github)

    def write_candidate(self, main, *, notes=True, github=False):
        files = {self.NOTES_PATH: f'<!-- specwright-batch-main: {main} -->\n\n{self.BODY}'} if notes else {}
        fx.set_version(self.work, self.VERSION)
        sha = fx.commit(self.work, 'chore(release): v0.5.0', files)
        if github:
            fx.push(self.work)
        return sha

    def publish(self, version=VERSION, *, env=None):
        return self.release('publish', '--version', version, env=env or self.env())

    def published(self, version=VERSION, *, env=None):
        code, doc, raw = self.publish(version, env=env)
        self.assertEqual(code, 0, raw)
        return doc

    def seed_tag(self, message, *, push=False):
        msg = self.tmp / 'tag-message.txt'
        msg.write_bytes(message.encode('utf-8'))
        fx.git(self.work, 'tag', '-a', '--cleanup=verbatim', '-F', str(msg), self.TAG)
        if push:
            fx.push(self.work, 'refs/tags/' + self.TAG)
        return self.sha(self.TAG)

    def tag_body(self, object_id):
        return subprocess.check_output(['git', 'cat-file', 'tag', object_id], cwd=self.work).split(b'\n\n', 1)[1]

    def release_body(self):
        return json.loads(self.gh_state.read_text(encoding='utf-8'))['repos'][legacy.CODE_SLUG]['releases'][self.TAG]['body']

    def release_record(self, body=BODY, *, draft=False):
        return {'tag_name': self.TAG, 'name': self.TAG, 'body': body, 'draft': draft}

    def remote_release(self):
        repo = json.loads(self.gh_state.read_text(encoding='utf-8'))['repos'][legacy.CODE_SLUG]
        return repo.get('releases', {}).get(self.TAG)

    def release_verbs(self):
        return [call['argv'][1] for call in self.gh_calls() if call['argv'][0] == 'release']

    def existing_github_release(self, record):
        self.candidate()
        self.seed_tag(self.BODY, push=True)
        self.state['repos'][legacy.CODE_SLUG]['releases'] = {self.TAG: record}
        self.save()

    def configure_recovery(self, record, *, cutoff=False, unreadable=False, api_conflict=False):
        # The first lookup sees no release. A competing publisher's write
        # becomes visible when this publisher attempts its own create.
        patch = {}
        if record is not None:
            held = json.loads(json.dumps(self.state['repos']))
            held[legacy.CODE_SLUG]['releases'] = {self.TAG: record}
            patch['repos'] = held
        if unreadable:
            patch['fail'] = [{'match': '^release view ', 'stderr': 'connection reset'}]
        if api_conflict:
            patch['fail'] = [{
                'match': '^release create ',
                'stderr': 'HTTP 422: Validation Failed (https://api.github.com/repos/acme/code/releases)\n'
                          'Release.tag_name already_exists',
            }]
        self.state['tick'] = {'match': '^release create ', 'skip': 0, 'patch': patch}
        self.state['flood'] = [{'match': '^release create ', 'bytes': 24576}] if cutoff else []
        self.save()
        return {**self.env(), 'SPECWRIGHT_NET_MAX_BYTES': '8192'}

    def test_merged_candidate(self):
        base = self.project(github=False)
        fx.git(self.work, 'switch', '-c', 'release/v0.5.0')
        self.write_candidate(base)
        fx.git(self.work, 'switch', 'main')
        fx.git(self.work, 'merge', '--no-ff', '-m', 'Merge release v0.5.0', 'release/v0.5.0')
        merge = self.sha()
        self.archive('later')
        doc = self.published()
        self.assertEqual(doc['release_commit'], merge)
        self.assertEqual(self.sha('v0.5.0^{commit}'), merge)
        self.assertEqual(self.tag_body(self.sha('v0.5.0')), self.BODY.encode('utf-8'))

    def test_publish_uses_exact_edited_draft_body(self):
        main = self.project()
        draft = self.tmp / 'draft.md'
        edited = 'Café release.\n\nFixed:\n- Include a fix without an archive.\n'
        draft.write_bytes(f'<!-- specwright-batch-main: {main} -->\n\n{edited}'.encode())
        prepared = self.prepared(self.VERSION, '--notes-file', str(draft), env=self.env())
        fx.git(self.work, 'switch', 'main')
        fx.git(self.work, 'merge', '--ff-only', prepared['branch'])
        # A later edit must not change the body bound to the first version commit.
        fx.commit(self.work, 'Later change', {self.NOTES_PATH:
                  f'<!-- specwright-batch-main: {main} -->\n\nDifferent notes.\n'})
        fx.push(self.work)
        code, status, raw = self.release('status', '--version', self.VERSION, env=self.env())
        self.assertEqual(code, 0, raw)
        self.assertEqual((status['release_commit'], status['notes']), (prepared['commit'], edited))
        published = self.published()
        self.assertEqual((published['release_commit'], published['github_release']),
                         (prepared['commit'], 'created'))
        self.assertEqual(self.tag_body(self.sha(self.TAG)), edited.encode())
        self.assertEqual(self.release_body(), edited)

    def test_first_valid_version_commit_excludes_duplicate_captures(self):
        base = self.project(github=False)
        fx.commit(self.work, 'Accidentally duplicate a version', {'VERSION': '0.5.0\n0.5.0\n'})
        corrected = self.write_candidate(base)
        self.assertEqual(self.published()['release_commit'], corrected)
        self.assertEqual(self.sha('v0.5.0^{commit}'), corrected)

    def test_unmerged_candidate(self):
        base = self.project(github=False)
        fx.git(self.work, 'switch', '-c', 'release/v0.5.0')
        self.write_candidate(base)
        self.assertStops(self.publish(), 'must be on main')
        self.assertEqual(fx.git(self.work, 'tag', '-l'), '')

    def test_shallow_tip_cannot_pass_as_release_commit(self):
        self.candidate(github=False)
        later = self.archive('later')
        fx.push(self.work)
        origin = self.tmp / 'origin.git'
        clone = self.tmp / 'shallow'
        fx.git(self.tmp, 'clone', '--depth=1', origin.as_uri(), str(clone))
        fx.stamp_version(clone)
        self.work = clone
        self.assertEqual(self.sha(), later)
        for command in ('status', 'publish'):
            with self.subTest(command=command):
                code, doc, raw = self.release(command, '--version', self.VERSION, env=self.env())
                self.assertNotEqual(code, 0, raw)
                self.assertEqual(doc['error'], 'incomplete_batch_history', raw)
        self.assertEqual(fx.git(clone, 'tag', '-l'), '')
        self.assertEqual(fx.git(origin, 'tag', '-l'), '')

    def test_direct_local_candidate(self):
        commit = self.candidate(github=False, merge_method='rebase')
        self.assertEqual(self.published()['release_commit'], commit)

    def test_non_github_remote(self):
        commit = self.candidate(github=False)
        doc = self.published()
        self.assertEqual(doc['github_release'], 'not_github')
        self.assertEqual(fx.git(self.tmp / 'origin.git', 'rev-parse', 'v0.5.0^{commit}'), commit)
        self.assertEqual(self.gh_calls(), [])

    def test_recursive_push_setting_cannot_skip_batch_tag(self):
        commit = self.candidate(github=False)
        fx.git(self.work, 'config', 'push.recurseSubmodules', 'only')
        self.assertEqual(self.published()['tag_remote'], 'pushed')
        self.assertEqual(fx.git(self.tmp / 'origin.git', 'rev-parse', f'{self.TAG}^{{commit}}'), commit)

    def test_missing_remote(self):
        self.candidate(github=False, remote=False)
        self.assertStops(self.publish(), 'origin', 'remote')
        self.assertEqual(fx.git(self.work, 'tag', '-l'), '')

    def test_missing_notes(self):
        self.candidate(github=False, remote=False, notes=False)
        fx.git(self.work, 'switch', '-c', 'feat/unmerged-notes')
        fx.commit(self.work, 'notes only off main', {self.NOTES_PATH:
                  f'<!-- specwright-batch-main: {self.sha()} -->\n\nText.\n'})
        self.assertStops(self.publish(), self.NOTES_PATH)
        self.assertStops(self.release('status', '--version', self.VERSION), self.NOTES_PATH)
        self.assertEqual(fx.git(self.work, 'tag', '-l'), '')

    def test_version_mismatch(self):
        base = self.project(github=False, remote=False)
        fx.set_version(self.work, self.VERSION)
        fx.commit(self.work, 'version files disagree', {'README.md': fx.readme_text('0.4.2'), self.NOTES_PATH:
                  f'<!-- specwright-batch-main: {base} -->\n\nText.\n'})
        self.assertStops(self.publish(), 'README.md', '0.4.2', '0.5.0')
        self.assertEqual(fx.git(self.work, 'tag', '-l'), '')

    def test_invalid_notes(self):
        base = self.project(github=False, remote=False)
        meta = f'<!-- specwright-batch-main: {base} -->\n\n'.encode()
        for index, payload in enumerate((b'', meta, meta + b'\xff\n', meta + b'Bad\x00note.\n',
                                         meta + b'Ends in two.\n\n', meta + b'x' * (1024 * 1024) + b'\n')):
            version = f'0.5.{index}'
            with self.subTest(version=version):
                fx.set_version(self.work, version)
                path = f'release-notes/v{version}.md'
                (self.work / path).parent.mkdir(exist_ok=True)
                (self.work / path).write_bytes(payload)
                fx.commit(self.work, 'commit unusable notes')
                out = self.publish(version)
                self.assertStops(out, path)
                self.assertEqual(out[1]['error'], 'invalid_batch_notes')
        self.assertEqual(fx.git(self.work, 'tag', '-l'), '')

    def test_bom_before_notes_header_is_rejected(self):
        base = self.project(github=False)
        fx.set_version(self.work, self.VERSION)
        fx.commit(self.work, 'chore(release): v0.5.0', {
            self.NOTES_PATH: f'\ufeff<!-- specwright-batch-main: {base} -->\n\n{self.BODY}',
        })
        self.assertStops(self.publish(), self.NOTES_PATH)
        self.assertEqual(fx.git(self.work, 'tag', '-l'), '')
        self.assertEqual(fx.git(self.tmp / 'origin.git', 'tag', '-l'), '')

    def test_annotation_conflict(self):
        self.candidate(github=False)
        oid = self.seed_tag('Unreviewed annotation.\n')
        out = self.publish()
        self.assertStops(out, self.TAG, self.NOTES_PATH)
        self.assertEqual(self.sha(self.TAG), oid)
        self.assertEqual(fx.git(self.tmp / 'origin.git', 'tag', '-l'), '')
        fx.push(self.work, 'refs/tags/' + self.TAG)
        fx.git(self.work, 'tag', '-d', self.TAG)
        self.assertStops(self.publish(), self.TAG, self.NOTES_PATH)
        self.assertEqual(fx.git(self.work, 'tag', '-l'), '')
        self.assertEqual(fx.git(self.tmp / 'origin.git', 'rev-parse', self.TAG), oid)
        self.assertEqual(fx.git(self.work, 'for-each-ref', 'refs/specwright/release'), '')

    def test_wrong_tag_target(self):
        self.candidate(github=False)
        self.tag(self.TAG, 'HEAD^')
        self.assertStops(self.publish(), self.sha('HEAD^'), self.sha())
        self.assertEqual(fx.git(self.tmp / 'origin.git', 'tag', '-l'), '')

    def test_body_byte_exact(self):
        self.candidate()
        doc = self.published()
        self.assertEqual((doc['github_release'], doc['notes']), ('created', self.BODY))
        self.assertEqual(self.tag_body(self.sha(self.TAG)), self.BODY.encode('utf-8'))
        self.assertEqual(self.release_body(), self.BODY)

    def test_resume_uses_matching_annotation(self):
        self.candidate()
        oid = self.seed_tag(self.BODY, push=True)
        fx.git(self.work, 'tag', '-d', self.TAG)
        env = git_filter(self.tmp, "args and args[0] == 'push'", """
    print('should not push an existing tag', file=sys.stderr)
    sys.exit(1)""", self.env(), fx.transport_git(self.tmp))
        doc = self.published(env=env)
        self.assertEqual((doc['tag_local'], doc['tag_remote']), ('fetched', 'existing'))
        self.assertEqual(self.sha(self.TAG), oid)
        self.assertEqual(self.release_body(), self.BODY)

    def test_retry_after_release_creation_fails_keeps_the_pushed_tag(self):
        commit = self.candidate()
        self.state['fail'] = [{'match': '^release create ', 'once': True}]
        self.save()
        code, doc, raw = self.publish()
        self.assertEqual((code, doc['error']), (3, 'release_create_failed'), raw)
        origin = self.tmp / 'origin.git'
        pushed = fx.git(origin, 'rev-parse', self.TAG)
        self.assertEqual(fx.git(origin, 'rev-parse', f'{self.TAG}^{{commit}}'), commit)
        self.assertEqual(self.tag_body(pushed), self.BODY.encode('utf-8'))
        self.assertNotIn(self.TAG, json.loads(self.gh_state.read_text(encoding='utf-8'))
                         ['repos'][legacy.CODE_SLUG].get('releases', {}))

        result = self.published(self.VERSION)
        self.assertEqual((result['tag_remote'], result['github_release']), ('existing', 'created'))
        self.assertEqual(fx.git(origin, 'rev-parse', self.TAG), pushed)
        self.assertEqual(self.release_body(), self.BODY)

    def test_resume_accepts_matching_published_release(self):
        existing = self.release_record()
        self.existing_github_release(existing)
        self.assertEqual(self.published()['github_release'], 'existing')
        self.assertEqual(self.release_verbs(), ['view'])
        self.assertEqual(self.remote_release(), existing)

    def test_resume_refuses_existing_draft(self):
        existing = self.release_record(draft=True)
        self.existing_github_release(existing)
        code, doc, raw = self.publish()
        self.assertEqual((code, doc.get('error')), (1, 'release_is_draft'), raw)
        self.assertIn(self.TAG, doc['message'])
        self.assertEqual(self.release_verbs(), ['view'])
        self.assertEqual(self.remote_release(), existing)

    def test_resume_refuses_different_release_body(self):
        existing = self.release_record(self.BODY[:-1])
        self.existing_github_release(existing)
        code, doc, raw = self.publish()
        self.assertEqual((code, doc.get('error')), (1, 'release_notes_mismatch'), raw)
        self.assertIn(self.TAG, doc['message'])
        self.assertEqual(self.release_verbs(), ['view'])
        self.assertEqual(self.remote_release(), existing)

    def test_create_recovery_checks_existing_release(self):
        self.candidate()
        self.seed_tag(self.BODY, push=True)
        for cutoff in (False, True):
            for existing, error in (
                (self.release_record(draft=True), 'release_is_draft'),
                (self.release_record('Different notes.\n'), 'release_notes_mismatch'),
                (self.release_record(), None),
            ):
                with self.subTest(cutoff=cutoff, error=error):
                    start = len(self.release_verbs())
                    code, doc, raw = self.publish(env=self.configure_recovery(existing, cutoff=cutoff))
                    if error is None:
                        self.assertEqual(code, 0, raw)
                        self.assertEqual(doc['github_release'], 'created' if cutoff else 'existing')
                    else:
                        self.assertEqual((code, doc.get('error')), (1, error), raw)
                    self.assertEqual(self.release_verbs()[start:], ['view', 'create', 'view'])
                    self.assertEqual(self.remote_release(), existing)

    def test_create_recovers_from_duplicate_tag_api_error(self):
        self.candidate()
        self.seed_tag(self.BODY, push=True)
        existing = self.release_record()
        self.assertEqual(self.published(env=self.configure_recovery(existing, api_conflict=True))['github_release'],
                         'existing')
        self.assertEqual(self.release_verbs(), ['view', 'create', 'view'])
        self.assertEqual(self.remote_release(), existing)

    def test_cut_off_create_distinguishes_absent_and_unreadable_release(self):
        self.candidate()
        self.seed_tag(self.BODY, push=True)
        for existing, unreadable, expected_state in (
            (None, False, None),
            (None, True, 'unknown'),
            (self.release_record(draft=None), False, 'unknown'),
        ):
            with self.subTest(existing=existing, unreadable=unreadable):
                start = len(self.release_verbs())
                env = self.configure_recovery(existing, cutoff=True, unreadable=unreadable)
                code, doc, raw = self.publish(env=env)
                self.assertEqual((code, doc.get('error'), doc.get('state')),
                                 (3, 'response_too_large', expected_state), raw)
                self.assertEqual(self.release_verbs()[start:], ['view', 'create', 'view'])
                self.assertEqual(self.remote_release(), existing)

    def test_status_uses_committed_notes(self):
        commit = self.candidate(github=False, remote=False)
        fx.write(self.work, self.NOTES_PATH, 'Uncommitted edit.\n')
        code, doc, raw = self.release('status', '--version', self.VERSION)
        self.assertEqual(code, 0, raw)
        self.assertEqual((doc['release_commit'], doc['notes_path'], doc['notes']), (commit, self.NOTES_PATH, self.BODY))
        self.assertNotIn('range', doc)
        self.assertNotIn('warnings', doc)

    def test_unpublished_versions_do_not_block(self):
        main = self.project(github=False)
        self.tag('v0.4.2')
        fx.push(self.work, 'refs/tags/v0.4.2')
        fx.squash_merge(self.work, 'never-published', '0.4.8', 12)
        candidate = self.write_candidate(main)
        doc = self.published()
        self.assertEqual(doc['release_commit'], candidate)
        self.assertEqual(fx.git(self.tmp / 'origin.git', 'tag', '-l').splitlines(), ['v0.4.2', self.TAG])

    def move_local_tag(self, *, cutoff):
        self.candidate()
        verified = self.seed_tag(self.BODY)
        def update():
            return ("    subprocess.run([real, 'tag', '-f', '-a', '-m', 'Wrong notes', 'v0.5.0'],\n"
                    "                   check=True, stdout=subprocess.DEVNULL)\n")
        push = '    code = subprocess.call([real, *args])\n    if code: sys.exit(code)\n'
        flood = "    sys.stdout.buffer.write(b'x' * 24576)\n    sys.stdout.flush()\n"
        action = (push + update() + flood if cutoff else update() + push) + '    sys.exit(0)'
        env = git_filter(self.tmp, "args and args[0] == 'push' and any(x.endswith(':refs/tags/v0.5.0') for x in args)",
                         action, self.env(), fx.transport_git(self.tmp))
        if cutoff:
            env['SPECWRIGHT_NET_MAX_BYTES'] = '8192'
        self.published(env=env)
        self.assertNotEqual(self.sha(self.TAG), verified)
        self.assertEqual(fx.git(self.tmp / 'origin.git', 'rev-parse', self.TAG), verified)
        self.assertEqual(self.release_body(), self.BODY)

    def test_push_uses_verified_tag(self):
        self.move_local_tag(cutoff=False)

    def test_cutoff_uses_verified_tag(self):
        self.move_local_tag(cutoff=True)

    def test_late_archive_appears_once(self):
        self.project(github=False)
        self.archive('first')
        first = self.prepared(self.VERSION)
        fx.git(self.work, 'switch', 'main')
        self.archive('late')
        fx.git(self.work, 'merge', '--no-ff', '-m', 'Merge first batch', first['branch'])
        self.assertNotIn('- late', self.published()['notes'])
        second = self.prepared('0.6.0')
        self.assertIn('- late', second['notes'])
        self.assertNotIn('- first', second['notes'])
        fx.git(self.work, 'switch', 'main')
        fx.git(self.work, 'merge', '--no-ff', '-m', 'Merge second batch', second['branch'])
        self.assertIn('- late', self.published('0.6.0')['notes'])
        self.assertNotIn('- late', self.prepared('0.7.0')['notes'])


if __name__ == '__main__':
    unittest.main()
