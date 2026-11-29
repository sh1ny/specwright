"""Command-boundary transport checks; no GitHub network is used."""
import json
import os
import shutil
import shlex
import signal
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'vcs'))
import sentinels
import fakeexe  # sentinels puts evals/ on sys.path
import runner_proc
import oracle_capture
import test_workflow_parity as wp


class WorkflowTransport(wp.WorkflowParity):
    def native_document(self, args, cwd=None):
        result = self.side(args, cwd or self.tmp)
        self.assertTrue(result['stdout'], result)
        return result, json.loads(result['stdout'])

    def deadline_peer(self):
        """Only the peer holds the socket. Refusal or EOF releases it on driver
        loss, even without a POSIX marker; the fake Git parent reaps its child."""
        script = self.tmp / 'deadline-peer.py'
        script.write_text('''import os
import socket
import subprocess
import sys
from pathlib import Path

if sys.argv[1:] == ['--spawn']:
    raise SystemExit(subprocess.call([sys.executable, __file__]))
if before := os.environ.get('WF_AUTH_AT_READ'):
    log = Path(os.environ['FAKE_GH_LOG'])
    Path(before).write_bytes(log.read_bytes() if log.exists() else b'')
port = int(Path(os.environ['WF_TRANSPORT_PORT']).read_text())
with socket.create_connection(('127.0.0.1', port)) as peer:
    peer.recv(1)
''', encoding='utf-8')
        return ' '.join(map(shlex.quote, (wp.parity.fixtures.posix(sys.executable), script.as_posix())))

    def transport_with_deadline_probe(self, args, mode):
        dart = shutil.which('dart')
        self.assertIsNotNone(dart, 'run the transport eval with mise exec')
        cli = wp.parity.ROOT / 'cli'
        driver = cli / 'test/pr/transport_deadline_driver.dart'
        sw = Path(wp.swcall.argv([])[0]).resolve()
        scratch = self.tmp / ('transport-' + mode)
        scratch.mkdir()
        env = self.env('me', SPECWRIGHT_HOME=str(self.home), GIT_CONFIG_GLOBAL=os.devnull,
                       GIT_CONFIG_NOSYSTEM='1', WF_TRANSPORT_PORT=str(scratch / 'port'),
                       WF_LOCAL_PROBE=mode, FAKE_GH_LOG=str(scratch / 'gh.jsonl'))
        if mode == 'bounded':
            env['WF_AUTH_AT_READ'] = str(scratch / 'auth-at-read.jsonl')
        env = {name: value for name, value in env.items() if not name.startswith('SPECWRIGHT_NET_')}
        suite_spawns = env.get('SPECWRIGHT_TEST_SPAWN_DIR')
        joins_suite = os.name != 'nt' and suite_spawns
        spawn_dir = Path(suite_spawns) if suite_spawns else scratch / 'spawns'
        spawn_dir.mkdir(exist_ok=True)
        env['SPECWRIGHT_TEST_SPAWN_DIR'] = str(spawn_dir)
        prior = set(spawn_dir.iterdir())
        cmd = [dart, f'--packages={cli / ".dart_tool/package_config.json"}', str(driver), mode, str(sw), *args]
        out, err = scratch / 'stdout', scratch / 'stderr'
        with out.open('wb') as stdout, err.open('wb') as stderr:
            process = runner_proc.spawn(cmd, cwd=self.tmp, env=env, stdout=stdout, stderr=stderr,
                                        start_new_session=not joins_suite)
            try:
                status = process.wait(timeout=180)
            except BaseException:
                if joins_suite:
                    process.kill()
                else:
                    runner_proc.kill(process)
                process.wait()
                if os.name != 'nt':
                    for path in set(spawn_dir.iterdir()) - prior:
                        if path.name.isdigit():
                            try:
                                os.killpg(int(path.name), signal.SIGKILL)
                            except OSError:
                                pass  # The detached group may already have exited.
                raise
            finally:
                runner_proc.close_job(process)
        result = {'code': status, 'stdout': out.read_bytes(), 'stderr': err.read_bytes()}
        self.assertNotEqual(status, 2, result)
        self.assertTrue(result['stdout'], result)
        return result, json.loads(result['stdout']), scratch / 'auth-at-read.jsonl'

    def assert_credentials_at_read(self, log, *directories):
        token_call = ['auth', 'token', '--hostname', 'github.com', '--user', 'me']
        identity_call = ['api', '--hostname', 'github.com', 'user', '--jq', '.login']
        calls = wp.parity.calls_of(log, lambda call: call)
        observed = [(Path(call['cwd']).resolve(), call['argv'], call['env']['GH_TOKEN'])
                    for call in calls if call['argv'] in (token_call, identity_call)]
        token = self.st()['tokens']['me']
        self.assertEqual(observed, [
            item
            for directory in directories
            for item in [(Path(directory).resolve(), token_call, None),
                         (Path(directory).resolve(), identity_call, token)]
        ])

    def test_internal_scripts_are_not_launched(self):
        code, store = self.merged_pair()
        # The shared sentinels: failing python/python3 first on PATH (the fake gh and Git shims follow).
        shared = sentinels.install(self.tmp / 'failing-python', self.tmp / 'launched-python')
        sentinel_log = shared.log
        self.extra_env.update(shared.env)
        self.extra_env['PATH'] = os.pathsep.join([str(shared.bin), str(self.tmp / 'bin'), os.environ.get('PATH', '')])
        shared.probe(self, self.env('me'))
        self.mutate(lambda st: st['repos'][self.SLUG].update(pulls=[]))
        result, doc = self.native_document(['cleanup-plan', '--code', code, '--store', store, '--branch', 'feat/x'])
        self.assertEqual(result['code'], 0, doc)
        self.assertEqual(doc['code']['commands'][-1]['cmd'], ['git', 'branch', '-d', 'feat/x'])
        self.assertNotIn(b'unexpected-interpreter', result['stderr'])
        self.assertFalse(sentinel_log.exists())

        def restore_code_pr(st):
            pull = wp.copy.deepcopy(st['repos']['o/plans']['pulls'][0])
            pull['html_url'] = f'https://github.com/{self.SLUG}/pull/{pull["number"]}'
            pull['head']['repo']['full_name'] = self.SLUG
            st['repos'][self.SLUG]['pulls'] = [pull]
        self.mutate(restore_code_pr)
        self.select_backend(code, store, 'jj')
        result, doc = self.native_document(['cleanup-plan', '--code', code, '--store', store, '--branch', 'feat/x'])
        self.assertEqual(result['code'], 0, doc)
        self.assertEqual(doc['code']['commands'][0]['cmd'][3:5], ['vcs', 'switch'])
        self.assertFalse(sentinel_log.exists())

        self.git(code, 'commit', '--allow-empty', '-m', 'fix\n\nFeedback-Round: 1')
        self.extra_env['WF_SHA'] = self.git(code, 'rev-parse', 'HEAD')
        reads = self.tmp / 'fenced-git-reads'
        self.extra_env['WF_READ_LOG'] = reads.as_posix()
        real = shutil.which('git').replace('\\', '/')
        tool = self.tmp / 'bin' / 'git'
        tool.write_text('#!/bin/sh\nif [ "$1" = ls-remote ]; then\n'
                        'here=$PWD; if command -v cygpath >/dev/null 2>&1; then here=$(cygpath -m "$PWD"); fi\n'
                        'printf "%s\\n" "$here" >> "$WF_READ_LOG"\n'
                        'printf "%s\\n" "$WF_SHA"; exit 0\nfi\nexec '+shlex.quote(real)+' "$@"\n',
                        encoding='utf-8', newline='\n')
        tool.chmod(0o755)
        fakeexe.add_launcher(tool, exe=True)  # sw starts it by PATHEXT name on Windows (D9)
        result, doc = self.native_rounds(code)
        self.assertEqual(result['code'], 0, doc)
        self.assertEqual(doc['rounds'], 1)
        self.assertEqual(doc['remote_unreadable'], [])
        self.assertEqual(Path(reads.read_text().strip()).resolve(), Path(code).resolve())
        self.assertTrue(any(call['argv'][:2] == ['auth', 'token'] and
                            '--hostname' in call['argv'] and
                            Path(call['cwd']).resolve() == Path(code).resolve()
                            for call in result['raw_calls']))
        self.assertFalse(sentinel_log.exists())

    def printed_plan(self, code, store):
        result, doc = self.native_document(['cleanup-plan', '--code', code, '--store', store, '--branch', 'feat/x'])
        self.assertEqual(result['code'], 0, doc)
        return doc

    def assert_names_running_sw(self, argv, code):
        """The command starts with the running sw's absolute path and `--project <code>`."""
        self.assertTrue(Path(argv[0]).is_absolute(), argv)
        self.assertEqual(Path(argv[0]).resolve(), Path(os.environ['SPECWRIGHT_SW']).resolve(), argv)
        self.assertEqual(argv[1], '--project', argv)
        self.assertEqual(Path(argv[2]).resolve(), Path(code).resolve(), argv)

    def test_cleanup_plan_names_running_sw(self):
        code, store = self.merged_pair()
        plan = self.printed_plan(code, store)
        for side, login in [('code', 'me'), ('store', 'other')]:
            commands = plan[side]['commands']
            self.assertEqual(commands[0]['cmd'], ['git', 'checkout', 'main'])
            pull, check = commands[1]['cmd'], commands[2]['cmd']
            self.assert_names_running_sw(pull, code)
            self.assertEqual(pull[3:], ['vcs', 'pull', '--repo', plan[side]['dir'], '--role', side,
                                       '--code', plan['code']['dir'], '--branch', 'main', '--login', login])
            self.assert_names_running_sw(check, code)
            self.assertEqual(check[3:5], ['pr', 'branch-check'])
            for entry in commands:
                self.assertFalse([x for x in entry['cmd'] if x == 'bash' or x.endswith(('.sh', '.py'))], entry)
        self.select_backend(code, store, 'jj')  # the vcs plans name the running sw as well
        plan = self.printed_plan(code, store)
        for argv in (plan['code']['commands'][0]['cmd'], plan['code']['commands'][1]['cmd'], plan['code']['delete']):
            self.assert_names_running_sw(argv, code)
            self.assertEqual(argv[3], 'vcs', argv)
            self.assertFalse([x for x in argv if x == 'bash' or x.endswith('.sh')], argv)

    def test_store_cleanup_names_code_project(self):
        code, store = self.merged_pair()
        plan = self.printed_plan(code, store)
        self.assertEqual(Path(plan['store']['dir']).resolve(), Path(store).resolve())
        for entry in plan['store']['commands'][1:]:
            self.assert_names_running_sw(entry['cmd'], code)
            self.assertNotEqual(Path(entry['cmd'][2]).resolve(), Path(store).resolve(), 'the project is the code checkout')
            self.assertEqual(Path(entry['cwd']).resolve(), Path(store).resolve(), 'the command runs in the store')
        self.assertEqual(plan['store']['commands'][1]['cmd'][3:],
                         ['vcs', 'pull', '--repo', plan['store']['dir'], '--role', 'store',
                          '--code', plan['code']['dir'], '--branch', 'main', '--login', 'other'])

    def test_printed_cleanup_runs_from_store(self):
        code, store = self.merged_pair()
        plan = self.printed_plan(code, store)
        (Path(store) / 'openspec' / '.specwright' / 'VERSION').unlink()
        checkout, _, check = plan['store']['commands']
        env = self.env('me', SPECWRIGHT_HOME=str(self.home), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        done = subprocess.run(checkout['cmd'], cwd=checkout['cwd'], env=env, capture_output=True, timeout=120)
        self.assertEqual(done.returncode, 0, (done.stdout, done.stderr))
        done = subprocess.run(check['cmd'], cwd=check['cwd'], env=env, capture_output=True, timeout=120)
        self.assertEqual(done.returncode, 0, (done.stdout, done.stderr))
        doc = json.loads(done.stdout)
        self.assertNotEqual(doc.get('error'), 'sw_mismatch', doc)
        self.assertTrue(doc['delete'], doc)

    def pass_snapshot(self, name, head):
        pull = self._pull()
        pull['head']['sha'] = head
        self.mutate(lambda st: st['repos'][self.SLUG].update(pulls=[pull]))
        snapshot = self.tmp / name
        snapshot.write_text(json.dumps({'viewer': 'me', 'threads': [], 'number': pull['number'],
                                        'url': pull['html_url'], 'head_oid': head}), encoding='utf-8')
        return snapshot

    def test_ambient_github_pass_preserves_git_response_bounds(self):
        code, _ = self.setup_remote(github=True)
        (Path(code) / self.SETTINGS).write_text('github:\n  fence: false\n', encoding='utf-8')
        self.git(code, 'add', 'openspec/specwright.yaml')
        self.git(code, 'commit', '-m', 'settings before the pass')
        intent = self.tmp / 'unfenced-intent.json'
        intent.write_text(json.dumps({'branch': 'feat/x', 'round': 1,
            'prs': {'code': {'repo': self.SLUG, 'number': 7}}, 'findings': [{
                'id': 'F1', 'item': 'T1', 'source': 'code', 'destination': 'code', 'root_id': 11,
                'edits': [{'file': 'fix.txt', 'contains': ['done']}],
                'disposition': {'react': None, 'resolve': False}, 'revision': {'rev': 'old'}}]}), encoding='utf-8')
        common = ['--code', code, '--code-repo', self.SLUG, '--change', 'unfenced-limits']
        result, written = self.native_document(['pass', 'write', *common, '--intent', intent])
        self.assertEqual(result['code'], 0, written)
        record = Path(written['path'])
        before = record.read_bytes()
        (Path(code) / 'fix.txt').write_text('done\n', encoding='utf-8')
        self.git(code, 'add', 'fix.txt')
        self.git(code, 'commit', '-m', 'fix\n\nFeedback-Round: 1')
        head = self.git(code, 'rev-parse', 'HEAD')
        snapshot = self.pass_snapshot('unfenced-snapshot.json', head)
        reached = self.tmp / 'unfenced-read'
        real = shutil.which('git')
        fakeexe.write_python_fake(self.tmp / 'bin' / 'git', f'''
import os, subprocess, sys
from pathlib import Path
args = sys.argv[1:]
if args[:1] == [os.environ['WF_LIMIT_PHASE']]:
    Path(os.environ['WF_REACHED']).write_text(args[0] + '|' + str(Path.cwd()), encoding='utf-8')
    print('x' * 8192)
    sys.exit(0)
if args[:1] == ['ls-remote']:
    print(os.environ['WF_REMOTE_SHA'])
    sys.exit(0)
sys.exit(subprocess.call([{real!r}, *args]))
''')
        cwd = code
        for phase in ['ls-remote', 'fetch']:
            with self.subTest(phase=phase):
                reached.unlink(missing_ok=True)
                self.extra_env.update(WF_LIMIT_PHASE=phase, WF_REACHED=reached.as_posix(),
                                      WF_REMOTE_SHA='b'*40 if phase == 'fetch' else head, SPECWRIGHT_NET_MAX_BYTES='4096')
                result, doc = self.native_document(['pass', 'plan', *common, '--owner', written['owner'],
                                                   '--snapshot', f'code={snapshot}'], cwd=cwd)
                self.assertTrue(reached.exists(), result)
                operation, directory = reached.read_text().strip().split('|')
                self.assertEqual(operation, phase)
                self.assertEqual(Path(directory).resolve(), Path(code).resolve())
                self.assertEqual((result['code'], doc.get('error'), doc.get('unknown')), (3, 'response_too_large', True), doc)
                self.assertEqual(record.read_bytes(), before)
                self.assertEqual(self.git(code, 'rev-parse', 'HEAD'), head)
        self.extra_env.update(WF_LIMIT_PHASE='ls-remote')
        result, doc = self.native_document(['rounds', '--code', code, '--branch', 'feat/x'], cwd=cwd)
        self.assertEqual(result['code'], 0, doc)
        self.assertEqual(doc['remote_unreadable'], ['code'])

    def test_non_github_pass_refuses_claimed_pr_without_opening_network(self):
        code, _ = self.setup_remote()
        head = self.git(code, 'rev-parse', 'HEAD')
        snapshot = self.pass_snapshot('off-host-snapshot.json', head)
        intent = self.tmp / 'off-host-intent.json'
        intent.write_text(json.dumps({'branch': 'feat/x', 'round': 1,
            'prs': {'code': {'repo': self.SLUG, 'number': 7}}, 'findings': [{
                'id': 'F1', 'item': 'T1', 'source': 'code', 'destination': 'code', 'root_id': 11,
                'edits': [{'file': 'fix.txt', 'contains': ['done']}],
                'disposition': {}, 'revision': {'rev': 'old'}}]}), encoding='utf-8')
        common = ['--code', code, '--code-repo', self.SLUG, '--change', 'off-host']
        _, written = self.native_document(['pass', 'write', *common, '--intent', intent])
        reached = self.tmp / 'off-host-reads'
        self.extra_env['WF_ENV_FILE'] = reached.as_posix()
        result, doc = self.native_document(['pass', 'plan', *common, '--owner', written['owner'],
                                           '--snapshot', f'code={snapshot}'])
        self.assertEqual((result['code'], doc.get('error')), (2, 'snapshot_target_mismatch'), doc)
        self.assertEqual(result['calls'], [])
        self.assertFalse(reached.exists(), 'the stale target must not reach git ls-remote')

    def test_direct_vcs_failures_retain_wrapper_mapping(self):
        code, store = self.merged_pair()
        self.select_backend(code, store, 'gitbutler')
        self.mutate(lambda st: st['repos'][self.SLUG]['pulls'][0].update(merge_commit_sha='bad-proof'))
        result, doc = self.native_document(['cleanup-plan', '--code', code, '--store', store, '--branch', 'feat/x'])
        self.assertEqual(result['code'], 1, result)
        self.assertEqual(doc['error'], 'usage')
        self.assertIn('--merged-commit', doc['message'])

    def test_unbounded_vcs_calls_remain_unbounded(self):
        code, store = self.merged_pair()
        peer = self.deadline_peer()
        real = shlex.quote(shutil.which('git').replace('\\', '/'))
        fakeexe.write_fake(self.tmp / 'bin' / 'git',
                           '#!/bin/sh\nif [ "$WF_LOCAL_PROBE" = git ] && [ "$1" = status ]; then\n'
                           f'  {peer} || exit $?\nfi\nexec {real} "$@"\n', exe=True)
        self.mutate(lambda st: st['repos'][self.SLUG].update(pulls=[]))
        args = ['cleanup-plan', '--code', code, '--store', store, '--branch', 'feat/x']
        result, doc, _ = self.transport_with_deadline_probe(args, 'git')
        self.assertEqual((result['code'], doc['ok']), (0, True), result)
        self.select_backend(code, store, 'jj')
        jj = self.tmp / 'bin' / 'jj'
        # In the Dart source driver, use an exe so the unbounded launcher does
        # not need to start the current VM as its Windows batch-file helper.
        fakeexe.write_fake(jj, '#!/bin/sh\ncase "$1" in\n'
                           '  --version) echo "jj 0.46.0";;\n'
                           f'  root) {peer} && printf "%s\\n" {shlex.quote(code)};;\n'
                           '  *) exit 91;;\nesac\n', exe=True)
        def restore_code_pr(st):
            pull = wp.copy.deepcopy(st['repos']['o/plans']['pulls'][0])
            pull['html_url'] = f'https://github.com/{self.SLUG}/pull/{pull["number"]}'
            pull['head']['repo']['full_name'] = self.SLUG
            st['repos'][self.SLUG]['pulls'] = [pull]
        self.mutate(restore_code_pr)
        result, doc, _ = self.transport_with_deadline_probe(args, 'jj')
        self.assertEqual((result['code'], doc['ok']), (0, True), result)

    def test_nested_vcs_fetch_runs_the_fence_in_process(self):
        code, store = self.pair_repos()
        self.select_backend(code, store, 'jj', role='store', logins=False)
        (Path(store) / 'openspec' / '.specwright' / 'VERSION').unlink()
        real = shutil.which('git').replace('\\', '/')
        fetch = self.tmp / 'fetch-calls'
        shim = self.tmp / 'bin' / 'git'
        shim.write_text('#!/bin/sh\nif [ "$1" = fetch ]; then\n'
            ' target="$PWD"; if command -v cygpath >/dev/null 2>&1; then target=$(cygpath -m "$PWD"); fi\n'
            ' printf "%s|%s\\n" "$target" "${GH_TOKEN-unset}" >> "$WF_FETCH_LOG"\n'
            ' printf "%s\\n" "$WF_SHA" > "$WF_FETCH_HEAD"; exit 0\nfi\nexec '+shlex.quote(real)+' "$@"\n', encoding='utf-8')
        shim.chmod(0o755)
        fakeexe.add_launcher(shim, exe=True)  # sw starts it by PATHEXT name on Windows (D9)
        sentinel = sentinels.install(self.tmp / 'fetch-bin', self.tmp / 'fetch-sentinel-log')
        self.extra_env.update(sentinel.env, WF_FETCH_LOG=fetch.as_posix(),
            WF_SHA=self.git(store, 'rev-parse', 'HEAD'), WF_FETCH_HEAD=str(Path(store) / '.git' / 'FETCH_HEAD'))
        sentinel.probe(self, self.env('me'))
        for login in [None, 'other']:
            with self.subTest(login=login):
                fetch.unlink(missing_ok=True)
                args = ['branch-check', '--dir', store, '--branch', 'feat/x', '--main', 'main',
                        '--code', 'code', '--role', 'store']
                if login:
                    args += ['--login', login]
                result, doc = self.native_document(args, cwd=self.tmp)
                self.assertEqual(result['code'], 0, doc)
                self.assertNotEqual(doc.get('error'), 'sw_missing', doc)
                self.assertTrue(doc['delete'], doc)
                self.assertEqual(sentinel.recorded(), [])
                target, token = fetch.read_text().strip().split('|')
                self.assertEqual(Path(target).resolve(), Path(store).resolve())
                self.assertEqual(token, 'tok-other' if login else 'tok-me')

    def test_fenced_read_uses_one_deadline(self):
        code, store = self.setup_remote(github=True, hold=f'{self.deadline_peer()} --spawn')
        self.git(code, 'add', 'openspec/specwright.yaml')
        self.git(code, 'commit', '-m', 'settings before the pass')
        intent = self.tmp / "intent.json"
        intent.write_text(json.dumps({"branch": "feat/x", "round": 1,
            "prs": {"code": {"repo": self.SLUG, "number": 7}}, "findings": [{
                "id": "F1", "item": "T1", "source": "code", "destination": "code", "root_id": 11,
                "edits": [{"file": "fix.txt", "contains": ["done"]}],
                "disposition": {"react": None, "resolve": False}, "revision": {"rev": "old"}}]}), encoding="utf-8")
        common = ['--code', code, '--store', store, '--code-repo', self.SLUG, '--change', 'deadline']
        written = self.side(['pass', 'write', *common, '--intent', intent], self.tmp)
        self.assertEqual(written['code'], 0, written)
        (Path(code) / 'fix.txt').write_text('done\n', encoding='utf-8')
        self.git(code, 'add', 'fix.txt')
        self.git(code, 'commit', '-m', 'fix\n\nFeedback-Round: 1')
        snapshot = self.pass_snapshot('snapshot.json', self.git(code, 'rev-parse', 'HEAD'))
        result, doc, before = self.transport_with_deadline_probe(
            ['pass', 'plan', *common, '--owner', json.loads(written['stdout'])['owner'],
             '--snapshot', f'code={snapshot}'], 'bounded')
        self.assertEqual(result['code'], 3, result)
        self.assertEqual((doc['error'], doc['unknown']), ('deadline_exceeded', True), result)
        self.assertIn('git ls-remote', doc['message'])
        self.assert_credentials_at_read(before, self.tmp, code)

    def setup_remote(self, github=False, hold=None):
        code, store = self.pair_repos()
        if not github:
            self.git(code, 'remote', 'set-url', 'origin', str(self.tmp / 'local.git'))
        sha = self.git(code, 'commit', '--allow-empty', '-m', 'fix\n\nFeedback-Round: 1')
        sha = self.git(code, 'rev-parse', 'HEAD')
        real = shutil.which('git').replace('\\', '/')
        tool = self.tmp / 'bin' / 'git'
        read = f'  exec {hold}\n' if hold else '  printf "%s\\n" "${WF_SHA}"; exit 0\n'
        tool.write_text('#!/bin/bash\n'
            'if [ "$1" = ls-remote ]; then\n'
            '  if [ -n "${WF_ENV_FILE:-}" ]; then printf "%s|%s|%s" "${GH_TOKEN-unset}" "${GIT_SSH_COMMAND-unset}" "${GH_HOST-unset}" > "$WF_ENV_FILE"; fi\n'
            f'{read}'
            'fi\n'
            f'exec "{real}" "$@"\n', encoding='utf-8', newline='\n')
        tool.chmod(0o755)
        fakeexe.add_launcher(tool, exe=True)  # sw starts it by PATHEXT name on Windows (D9)
        self.extra_env.update(WF_SHA=sha)
        return code, store

    def native_rounds(self, code, store=None):
        args = ['rounds', '--code', code, '--branch', 'feat/x']
        if store:
            args += ['--store', store]
        result = self.side(args, self.tmp)
        return result, json.loads(result['stdout'])

    @unittest.skipUnless(sys.platform.startswith('linux'), 'platform: a file name that is not UTF-8 needs a Linux file system')
    def test_non_utf8_path_argument_is_refused(self):
        code, _ = self.setup_remote(github=True)
        raw = os.fsencode(code) + b'-\xff'
        os.mkdir(raw)
        e = self.env('me', SPECWRIGHT_HOME=str(self.home), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        before = len(wp.parity.calls_of(self.gh_log, lambda c: c))
        r = wp.swcall.run(['pr', 'rounds', '--code', raw, '--branch', 'feat/x'], cwd=self.tmp, env=e, timeout=120, text=False)
        self.assertNotEqual(r.returncode, 0, (r.stdout, r.stderr))
        self.assertEqual(r.stdout, b'')
        self.assertEqual(len(wp.parity.calls_of(self.gh_log, lambda c: c)), before, 'a credential lookup or a fenced tool ran')
        # the control: the same fixture with a valid argument does reach the tool
        control = wp.swcall.run(['pr', 'rounds', '--code', code, '--branch', 'feat/x'], cwd=self.tmp, env=e, timeout=120, text=False)
        self.assertEqual(control.returncode, 0, (control.stdout, control.stderr))
        self.assertGreater(len(wp.parity.calls_of(self.gh_log, lambda c: c)), before, 'the valid call never reached gh')

    def test_rounds_reports_an_outer_read_deadline_as_unreadable(self):
        code, _ = self.setup_remote(hold=self.deadline_peer())
        result, doc, before = self.transport_with_deadline_probe(
            ['rounds', '--code', code, '--branch', 'feat/x'], 'bounded')
        self.assertEqual(result['code'], 0, result)
        self.assertEqual((doc['ok'], doc['remote_unreadable'], doc['rounds'], doc['unpushed']),
                         (True, ['code'], 1, {}), result)
        self.assert_credentials_at_read(before, self.tmp)

    def test_nested_fence_lookup_limit_retains_refusal_mapping(self):
        code, _ = self.setup_remote(github=True)
        self.extra_env['SPECWRIGHT_NET_MAX_BYTES'] = '1024'
        self.mutate(lambda st: st.update(flood=[{'match': 'auth token --help', 'bytes': 4096}]))
        result, doc = self.native_rounds(code)
        self.assertEqual(result['code'], 3, result)
        self.assertEqual(doc['error'], 'fence_refused')
        self.assertNotIn('tok-me', json.dumps(doc))

    def test_another_repository_is_checked_under_its_own_identity(self):
        code, store = self.setup_remote()
        self.git(store, 'commit', '--allow-empty', '-m', 'fix\n\nFeedback-Round: 1')
        result, doc = self.native_rounds(code, store)
        self.assertEqual(result['code'], 0, result)
        calls = result['raw_calls']
        inside = [c for c in calls if c['argv'][:2] == ['auth', 'token'] and
                  Path(c['cwd']).resolve() == Path(store).resolve()]
        self.assertTrue(inside)
        self.assertEqual({c['argv'][-1] for c in inside if '--user' in c['argv']}, {'other'})

    def test_non_github_transport_restores_the_original_environment(self):
        code, _ = self.setup_remote()
        out = self.tmp / 'original-env'
        self.extra_env.update(WF_ENV_FILE=out.as_posix(),
            AS_SH_ORIG_SET=' GIT_SSH_COMMAND GH_HOST',
            AS_SH_ORIG_GIT_SSH_COMMAND='user ssh', AS_SH_ORIG_GH_HOST='enterprise.example',
            GIT_SSH_COMMAND='blocked by fence')
        result, doc = self.native_rounds(code)
        self.assertEqual(result['code'], 0, result)
        self.assertEqual(out.read_text(), 'unset|user ssh|enterprise.example')

    def test_command_arguments_remain_exact(self):
        branch = 'feat/$x;é[quoted]'
        d = self.run_pair('discover', '--repo', self.SLUG, '--branch', branch, code=0)
        self.assertEqual(d['branch'], branch)
        # The same call again with a failing recording `bash` first on PATH: the native side starts no shell, so the recorder
        # never runs and the arguments reach gh unchanged.
        recorder_dir = self.tmp / 'failing-bash'
        recorder_dir.mkdir()
        log = self.tmp / 'failing-bash-log'
        for name in ('bash', 'sh'):  # bare-bash: not started (recorder names)
            fakeexe.write_fake(recorder_dir / name,
                               '#!/bin/sh\nprintf "%s\\n" ' + name + ' >> "$SW_SHELL_LOG"\nexit 1\n')
        self.extra_env.update(SW_SHELL_LOG=log.as_posix(),
                              PATH=os.pathsep.join([str(recorder_dir), str(self.tmp / 'bin'), os.environ.get('PATH', '')]))
        # the recorder must record, or the empty log below would hold for the wrong reason
        probe = subprocess.run([str(recorder_dir / ('bash.cmd' if os.name == 'nt' else 'bash'))],
                               env=self.env('me'), capture_output=True, timeout=30)
        self.assertEqual(probe.returncode, 1, probe)
        self.assertEqual(log.read_text(encoding='utf-8').splitlines(), ['bash'])  # bare-bash: not started (the recorder log)
        log.unlink()
        before = self.gh_state.read_bytes()
        native =self.side(['discover', '--repo', self.SLUG, '--branch', branch], None)
        self.gh_state.write_bytes(before)
        self.assertEqual(native['code'], 0, native)
        self.assertEqual(json.loads(native['stdout'])['branch'], branch)
        self.assertFalse(log.exists(), 'a shell ran: ' + log.read_text(encoding='utf-8') if log.exists() else '')

    def test_absolute_gitbutler_metadata_path_keeps_fetch_refmap_empty(self):
        code, _ = self.setup_remote()
        metadata = self.tmp / 'outside-code' / 'gitbutler'
        metadata.mkdir(parents=True)
        fetch_args = self.tmp / 'fetch-args'
        tool = self.tmp / 'bin' / 'git'
        text = tool.read_text(encoding='utf-8')
        text = text.replace('if [ "$1" = ls-remote ]; then',
            'if [ "$1" = rev-parse ] && [ "${2:-}" = --git-path ] && [ "${3:-}" = gitbutler ]; then\n'
            '  printf "%s\\n" "$WF_GITBUTLER"; exit 0\n'
            'fi\n'
            'if [ "$1" = fetch ]; then\n'
            '  printf "%s\\0" "$@" > "$WF_FETCH_ARGS"; exit 1\n'
            'fi\n'
            'if [ "$1" = ls-remote ]; then')
        tool.write_text(text, encoding='utf-8', newline='\n')
        self.extra_env.update(WF_GITBUTLER=metadata.as_posix(),
                              WF_FETCH_ARGS=fetch_args.as_posix(), WF_SHA='b'*40)
        args = ['rounds', '--code', code, '--branch', 'feat/x']
        native = self.side(args, self.tmp)
        self.assertTrue(fetch_args.exists(), native)
        native_fetch = fetch_args.read_bytes()
        # the record of the frozen run: the same document and the same fetch (the arguments it received were not recorded)
        oracle = oracle_capture.recorded(self)[0]
        paths, canon = oracle_capture.Paths(self), oracle_capture.canon
        self.assertEqual(native['code'], oracle['exit'])
        self.assertEqual(canon(paths.node(self.normal(native)[0])), canon(self.shape(oracle['stdout'], False)))
        self.assertEqual(native_fetch.split(b'\0')[:-1],
                         [b'fetch', b'-q', b'--refmap=', b'origin', b'refs/heads/feat/x'])


for _name in dir(wp.WorkflowParity):
    if _name.startswith('test_') and _name not in WorkflowTransport.__dict__:
        setattr(WorkflowTransport, _name, None)
