"""`sw review` contracts through executable reviewer fixtures.

C8: black-box outcomes plus the captured pre-port record fixture are the oracle; a frozen Python implementation is not.
Run: python -m unittest evals/review-routes/test_review_run.py
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "evals") not in sys.path:
    sys.path.append(str(ROOT / "evals"))
import bashexe  # noqa: E402
import fakeexe  # noqa: E402
sys.path.append(str(ROOT / "evals" / "vcs"))
from vcs_test_support import bash_path_env, stamp_version, sw_home  # noqa: E402
import swcall  # noqa: E402
FAKE = ROOT / "evals" / "fakes" / "reviewcli.py"
CHANGE = "demo-change"


def shown(text, most):
    """A field of a probe skip reason as `sw` shows it: control characters as spaces, and text over [most] characters
    kept at its start and end around `...`."""
    text = "".join(" " if ord(c) < 0x20 or 0x7F <= ord(c) < 0xA0 else c for c in text)
    if len(text) <= most:
        return text
    head = most // 2
    return text[:head] + "..." + text[len(text) - (most - head - 3):]

FINDING = {"id": "F1", "priority": "P1", "category": "code", "file": "mathutil.py", "line": 3,
           "title": "clamp is wrong", "body": "returns the upper bound", "spec_class": None}
MINOR = {**FINDING, "id": "F2", "priority": "P2", "title": "nit", "line": None}
VALID = {"summary": "one real defect", "findings": [FINDING, MINOR]}
VERDICT_OK = "# Review\n\nLooks fine.\n\nVERDICT: APPROVE\nCHANGES_APPLIED: n/a\n"


def rmtree(p):
    def onerr(func, path, _exc):
        os.chmod(path, 0o700)
        func(path)
    shutil.rmtree(p, onerror=onerr)


def clean_path():
    """PATH without any directory that holds a real codex, claude, omp or agy, so `not installed` is real."""
    keep = []
    for d in os.environ.get("PATH", "").split(os.pathsep):
        if d and not any(shutil.which(n, path=d) for n in ("codex", "claude", "omp", "agy")):
            keep.append(d)
    return os.pathsep.join(keep)


def c_values(argv):
    """The value of every `-c` in an argv."""
    return [argv[i + 1] for i, t in enumerate(argv) if t == "-c" and i + 1 < len(argv)]


def without_sandbox(argv):
    """argv without a `-c windows.sandbox=...` pair."""
    out, i = [], 0
    while i < len(argv):
        if argv[i] == "-c" and i + 1 < len(argv) and argv[i + 1].startswith("windows.sandbox="):
            i += 2
            continue
        out.append(argv[i])
        i += 1
    return out


def pid_alive(pid):
    if sys.platform == "win32":
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True)
        return re.search(rf"\b{pid}\b", r.stdout) is not None
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return not zombie(pid)


def zombie(pid):
    """A killed process an unreaping PID 1 has not collected yet still answers kill(pid, 0); it is stopped all the same."""
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] == "Z"
    except (OSError, IndexError):
        r = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True)
        return r.stdout.strip().startswith("Z")


def kill_pid(pid):
    """Stop one process this test started, by PID."""
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
    else:
        try:
            os.kill(pid, 9)
        except OSError:
            pass


class Base(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()  # macOS: /var is /private/var, and git reports the resolved toplevel
        self.addCleanup(rmtree, self.tmp)
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.state_dir = self.tmp / "state"
        self.settings = self.tmp / "specwright.yaml"
        self.settings.write_text("", encoding="utf-8")
        self.extra_env = {}
        self.code = self.make_repo("code", "mathutil.py", "def clamp(v, lo, hi):\n    return v\n", "code",
                                   {"mathutil.py": "def clamp(v, lo, hi):\n    # CODE_MARKER_LINE\n    return max(lo, min(v, hi))\n"})
        self.store = self.make_repo("store", "plan.md", "# plan\n", "store",
                                    {"openspec/changes/demo-change/proposal.md": "STORE_MARKER_LINE needs clamp\n"})
        self.extra_env["SPECWRIGHT_HOME"] = str(sw_home())
        stamp_version(self.code)

    # ---- fixtures ----------------------------------------------------------------------------------------
    def env(self):
        e = {k: v for k, v in os.environ.items()
             if k not in ("GH_TOKEN", "GITHUB_TOKEN", "SPECWRIGHT_REVIEW_CONFIG")}
        e.update({"PATH": str(self.bin) + os.pathsep + clean_path(), "SPECWRIGHT_STATE_DIR": str(self.state_dir),
                  "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "PYTHONIOENCODING": "utf-8",
                  "CODEX_HOME": str(self.tmp / "codex-home")})  # no config file unless a test writes one
        e.update(self.extra_env)
        return e

    def git(self, cwd, *args):
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=self.env())
        self.assertEqual(r.returncode, 0, f"git {args}: {r.stderr}")
        return r.stdout.strip()

    def make_repo(self, name, first_file, first_text, tag, change):
        d = self.tmp / name
        d.mkdir()
        self.git(d, "init", "-q", "-b", "main")
        for k, v in (("user.name", "Eval Bot"), ("user.email", "eval@example.invalid"), ("commit.gpgsign", "false")):
            self.git(d, "config", k, v)
        self.commit(d, {first_file: first_text}, "chore: initial")
        self.git(d, "checkout", "-q", "-b", "feat/demo")
        self.commit(d, change, f"feat({CHANGE}): {tag} change")
        return d

    def commit(self, d, files, msg):
        for rel, text in files.items():
            p = d / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8", newline="\n")
        self.git(d, "add", "-A")
        self.git(d, "commit", "-q", "-m", msg)

    def install(self, *names):
        for n in names:
            if os.name == "nt":
                source = (f"import runpy, sys\nsys.argv = [{str(FAKE)!r}, {n!r}, *sys.argv[1:]]\n"
                          f"runpy.run_path({str(FAKE)!r}, run_name='__main__')\n")
                fakeexe.write_python_fake(self.bin / n, source)
            else:
                sh = self.bin / n
                sh.write_text(f'#!/bin/sh\nexec "{Path(sys.executable).as_posix()}" "{FAKE.as_posix()}" {n} "$@"\n',
                              encoding="utf-8", newline="\n")
                sh.chmod(0o755)
            self.extra_env[f"FAKE_{n.upper()}_ARGV_LOG"] = str(self.tmp / f"{n}.log")

    def put(self, name, text):
        p = self.tmp / name
        p.write_text(text, encoding="utf-8", newline="\n")
        return p

    def set_settings(self, text):
        self.settings.write_text(text, encoding="utf-8", newline="\n")

    def calls(self, cli):
        p = self.tmp / f"{cli}.log"
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []

    def runs(self, cli):
        """The review calls of a fake: not the --version / config / models probes."""
        return [c for c in self.calls(cli) if c["argv"][:1] not in (["--version"], ["config"], ["models"])]

    def script(self, *args, cwd=None, expect=0):
        env = self.env()  # the reviewer fakes (self.bin) are first on its native PATH
        env.setdefault("SPECWRIGHT_HOME", str(sw_home()))
        r = swcall.run(["review", *args], cwd=cwd or self.code, env=env)  # direct entry, evals/swcall.py
        lines = r.stdout.strip().splitlines()
        if expect is not None:
            self.assertEqual(r.returncode, expect, f"{args}\nstdout: {r.stdout}\nstderr: {r.stderr}")
        self.assertEqual(len(lines), 1, f"want exactly one JSON line from {args}, got {r.stdout!r} / {r.stderr!r}")
        out = json.loads(lines[0])
        out["_rc"] = r.returncode
        return out

    def select(self, runtime="claude", expect=0):
        return self.script("select", "--runtime", runtime, "--settings", self.settings, expect=expect)

    def preship(self, route, expect=0, out="findings.json", store=True, extra=()):
        args = ["run", "--kind", "preship", "--route", route, "--out", self.tmp / out, "--change", CHANGE,
                "--base", "main", "--settings", self.settings, *extra]
        if store:
            args += ["--store", self.store, "--store-base", "main"]
        return self.script(*args, expect=expect)

    def design(self, route, expect=0, out="review.md", store=False):
        prompt = self.put("design-prompt.md", "Review the design.\n")
        args = ["run", "--kind", "design", "--route", route, "--out", self.tmp / out, "--change", CHANGE,
                "--prompt-file", prompt, "--settings", self.settings]
        if store:
            args += ["--store", self.store]
        return self.script(*args, expect=expect)

    def stdout_file(self, cli, text):
        self.extra_env[f"FAKE_{cli.upper()}_STDOUT"] = str(self.put(f"{cli}-stdout.txt", text))

    def claude_result(self, findings=VALID, **extra):
        self.stdout_file("claude", json.dumps({"type": "result", "result": "done", "structured_output": findings, **extra}))

    def omp_events(self, findings=VALID, fenced=False):
        text = json.dumps(findings)
        if fenced:
            text = f"Here you go:\n```json\n{text}\n```\n"
        events = [{"type": "agent_start"},
                  {"type": "agent_end", "messages": [{"role": "user", "content": [{"type": "text", "text": "review"}]},
                                                      {"role": "assistant", "content": [{"type": "text", "text": text}]}]}]
        self.stdout_file("omp", "\n".join(json.dumps(e) for e in events) + "\n")

    def omp_session(self, model="openai-codex/gpt-6.1-sol", level="high"):
        lines = [{"type": "session", "id": "s1"}, {"type": "model_change", "model": model},
                 {"type": "thinking_level_change", "thinkingLevel": level},
                 {"type": "message", "message": {"role": "user", "content": "FIRST_RUN_MESSAGE"}}]
        self.extra_env["FAKE_OMP_SESSION"] = str(self.put("omp-session.jsonl", "\n".join(json.dumps(l) for l in lines) + "\n"))

    def repo_key(self):
        common = self.git(self.code, "rev-parse", "--path-format=absolute", "--git-common-dir")
        return hashlib.sha256(common.encode("utf-8")).hexdigest()[:16]

    def status(self):
        return (self.git(self.code, "status", "--porcelain"), self.git(self.store, "status", "--porcelain"),
                self.git(self.code, "ls-files", "-s"))


class SelectTests(Base):
    def by_route(self, out):
        return {s["route"]: s["reason"] for s in out["skipped"]}

    def test_select_skips_runtime_takes_codex(self):
        self.install("codex", "claude", "omp")
        out = self.select("claude")
        self.assertEqual(out["route"], "codex")
        self.assertEqual(self.by_route(out), {"claude": "current runtime"})

    def test_antigravity_runtime_selects_existing_route(self):
        self.install("codex", "agy")
        self.set_settings("review:\n  order: [codex, agy]\n")
        out = self.select("agy")
        self.assertEqual(out["route"], "codex")
        self.assertEqual(self.by_route(out), {"agy": "current runtime"})

    def test_antigravity_runtime_falls_back(self):
        self.set_settings("review:\n  order: [codex, agy]\n")
        out = self.select("agy")
        self.assertEqual(out["route"], "subagent")
        self.assertEqual(self.by_route(out), {"codex": "not installed", "agy": "current runtime"})

    def test_antigravity_runtime_respects_cross_model_opt_out(self):
        self.install("codex")
        self.set_settings("review:\n  cross_model: false\n  order: [codex]\n")
        out = self.select("agy")
        self.assertEqual(out["route"], "subagent")
        self.assertEqual(self.calls("codex"), [])

    def test_select_unset_order_does_not_select_agy(self):
        self.install("agy")
        out = self.select("claude")
        self.assertEqual(out["route"], "subagent")
        self.assertNotIn("agy", self.by_route(out))
        self.assertEqual(self.calls("agy"), [])

    def test_select_missing_first_route_takes_omp(self):
        self.install("claude", "omp")
        out = self.select("claude")
        self.assertEqual(out["route"], "omp")
        self.assertEqual(self.by_route(out), {"codex": "not installed", "claude": "current runtime"})

    def test_select_none_available_is_subagent(self):
        out = self.select("claude")
        self.assertEqual(out["route"], "subagent")
        self.assertEqual(self.by_route(out), {"codex": "not installed", "claude": "current runtime", "omp": "not installed"})

    def test_select_cross_model_false_no_probe(self):
        self.install("codex")
        self.set_settings("review:\n  cross_model: false\n")
        out = self.select("claude")
        self.assertEqual(out["route"], "subagent")
        self.assertEqual(self.calls("codex"), [])

    def test_select_unknown_route_exits_1(self):
        self.install("codex")
        self.set_settings("review:\n  order: [codex, unknown-cli]\n")
        out = self.select("claude", expect=1)
        self.assertFalse(out["ok"])
        self.assertNotIn("route", out)
        for word in ("unknown-cli", "codex", "claude", "omp", "agy"):
            self.assertIn(word, out["message"])
        self.assertEqual(self.calls("codex"), [])

    def test_select_block_sequence_order(self):
        """A block sequence is valid YAML and reads like the flow form (native-cli-yaml-settings): it picks the route."""
        self.install("codex", "omp")
        self.set_settings("review:\n  order:\n    - omp\n    - codex\n")
        out = self.select("other")
        self.assertEqual(out["route"], "omp")
        self.set_settings("review:\n  order:\n  - codex\n")
        out = self.select("other")
        self.assertEqual(out["route"], "codex")

    def test_select_order_not_a_list_exits_1(self):
        self.install("codex")
        self.set_settings("review:\n  order: omp\n")
        out = self.select("claude", expect=1)
        self.assertFalse(out["ok"])
        self.assertIn("review.order", out["message"])

    def omp_path(self):
        return str(self.bin / ("omp.exe" if os.name == "nt" else "omp"))

    def probe_reason(self, probe, cause):
        """The skip reason of a failed `omp` probe: `probe failed: <probe> (<resolved path>): <cause>`."""
        return f"probe failed: {probe} ({shown(self.omp_path(), 120)}): {cause}"

    def assert_reason(self, actual, expected):
        norm = os.path.normcase if os.name == "nt" else (lambda s: s)
        self.assertEqual(norm(actual), norm(expected))

    def test_select_failed_probe_moves_on_with_warning(self):
        self.install("codex", "omp")
        self.set_settings("review:\n  order: [omp, codex]\n")
        self.extra_env["FAKE_OMP_FIND_EXIT"] = "2"
        out = self.select("claude")
        self.assertEqual(out["route"], "codex")
        reason = self.by_route(out)["omp"]
        self.assert_reason(reason, self.probe_reason("omp config get modelRoles", "exited 2: omp: lookup failed"))
        self.assertEqual(out["warning"], f"omp could not be used ({reason}); using codex, the next route in review.order")

    def test_select_only_other_route_failing_is_reviewer_unavailable(self):
        self.install("omp")
        self.set_settings("review:\n  order: [claude, omp]\n")
        self.extra_env["FAKE_OMP_FIND_EXIT"] = "2"
        out = self.select("claude", expect=1)
        self.assertEqual(out["error"], "reviewer_unavailable")
        self.assertNotIn("route", out)
        reason = self.by_route(out)["omp"]
        self.assert_reason(reason, self.probe_reason("omp config get modelRoles", "exited 2: omp: lookup failed"))
        self.assertEqual([s["route"] for s in out["skipped"]], ["claude", "omp"])
        self.assertEqual(self.by_route(out)["claude"], "current runtime")
        self.assertIn(f"omp: {reason}", out["message"])

    def test_nul_in_models_find_argument_is_not_utf8(self):
        # a NUL no command line can carry stops selection with its own error; the later codex is never probed
        self.install("omp", "codex")
        self.set_settings('review:\n  order: [omp, codex]\n  models:\n    omp: "provider/a\\0b"\n')
        out = self.select("claude", expect=1)
        self.assertEqual(out["error"], "not_utf8")
        self.assertEqual(self.calls("codex"), [])

    def test_omp_role_passed_as_model(self):
        self.install("omp")
        self.set_settings("review:\n  order: [omp]\n  models:\n    omp: \"@slow\"\n")
        self.omp_events()
        self.omp_session()
        sel = self.select("claude")
        self.assertEqual((sel["route"], sel["model"]), ("omp", "@slow"))
        self.preship("omp")
        argv = self.runs("omp")[0]["argv"]
        self.assertEqual(argv[argv.index("--model") + 1], "@slow")

    def test_omp_unknown_role_falls_to_next(self):
        self.install("omp", "claude")
        self.set_settings("review:\n  order: [omp, claude]\n  models:\n    omp: \"@nosuchrole\"\n")
        out = self.select("codex")
        self.assertEqual(out["route"], "claude")
        self.assertIn('Model "@nosuchrole" not found', self.by_route(out)["omp"])
        self.assertEqual(self.runs("omp"), [])

    def test_omp_provider_selector_probe(self):
        self.install("omp")
        self.set_settings("review:\n  order: [omp]\n  models:\n    omp: \"openai-codex/gpt-6.1-sol:high\"\n")
        self.extra_env["FAKE_OMP_MODELS"] = str(self.put("models.json", json.dumps(
            {"models": [{"id": "gpt-6.1-sol", "selector": "openai-codex/gpt-6.1-sol"}]})))
        self.assertEqual(self.select("claude")["route"], "omp")

    def test_omp_unknown_model_alone_is_reviewer_unavailable(self):
        self.install("omp")
        self.set_settings("review:\n  order: [omp]\n  models:\n    omp: \"nosuchprov/nosuch\"\n")
        out = self.select("claude", expect=1)
        self.assertEqual(out["error"], "reviewer_unavailable")
        self.assertEqual(self.by_route(out)["omp"], 'Model "nosuchprov/nosuch" not found')

    def test_omp_probe_burst_names_the_stream(self):
        # a resolve probe that prints past its 1 MiB bound and exits at once names the stream, not "exited None"
        self.install("omp")
        pad = "x" * (1536 * 1024)
        self.extra_env["FAKE_OMP_ROLES"] = str(self.put("roles.json", json.dumps({"value": {"slow": {}}, "pad": pad})))
        self.extra_env["FAKE_OMP_MODELS"] = str(self.put("models.json", json.dumps({"models": [], "pad": pad})))
        for model, probe in (("@slow", "omp config get modelRoles"), ("openai-codex/gpt-6.1-sol", "omp models find")):
            self.set_settings(f"review:\n  order: [omp]\n  models:\n    omp: \"{model}\"\n")
            out = self.select("claude", expect=1)
            self.assertEqual(out["error"], "reviewer_unavailable")
            self.assert_reason(self.by_route(out)["omp"], self.probe_reason(probe, "wrote too much to stdout"))

    def test_omp_models_find_flood_alone_is_reviewer_unavailable(self):
        self.install("omp")
        self.set_settings("review:\n  order: [omp]\n  models:\n    omp: \"openai-codex/gpt-6.1-sol\"\n")
        self.extra_env["FAKE_OMP_FIND_FLOOD_STDOUT"] = str(1536 * 1024)
        out = self.select("claude", expect=1)
        self.assertEqual(out["error"], "reviewer_unavailable")
        self.assert_reason(self.by_route(out)["omp"], self.probe_reason("omp models find", "wrote too much to stdout"))

    def test_omp_models_find_failure_names_stderr_and_path(self):
        self.install("omp", "claude")
        self.set_settings("review:\n  order: [omp, claude]\n  models:\n    omp: \"openai-codex/gpt-6.1-sol\"\n")
        self.extra_env.update({"FAKE_OMP_FIND_EXIT": "3", "FAKE_OMP_FIND_STDERR": "catalog locked"})
        out = self.select("codex")
        self.assertEqual(out["route"], "claude")
        self.assert_reason(self.by_route(out)["omp"], self.probe_reason("omp models find", "exited 3: catalog locked"))

    def test_omp_probe_exiting_127_itself_names_its_stderr(self):
        self.install("omp", "claude")
        self.set_settings("review:\n  order: [omp, claude]\n  models:\n    omp: \"openai-codex/gpt-6.1-sol\"\n")
        self.extra_env.update({"FAKE_OMP_FIND_EXIT": "127", "FAKE_OMP_FIND_STDERR": "omp: helper missing"})
        out = self.select("codex")
        self.assertEqual(out["route"], "claude")
        self.assertTrue(self.by_route(out)["omp"].endswith("exited 127: omp: helper missing"), self.by_route(out))

    def test_omp_target_the_helper_cannot_start_shows_the_start_error(self):
        # an `omp` that resolves but is no program: the launch helper reports it cannot start it and exits 127
        self.install("claude")
        path = Path(self.omp_path())
        # Windows: not a program image; elsewhere: an interpreter that does not exist (no shell fallback)
        path.write_bytes(b"\x00not a program\n" if os.name == "nt" else b"#!/nonexistent/interpreter\n")
        path.chmod(0o755)
        self.set_settings("review:\n  order: [omp, claude]\n")
        out = self.select("codex")
        self.assertEqual(out["route"], "claude")
        reason = self.by_route(out)["omp"]
        prefix = f"probe failed: --version ({shown(str(path), 120)}): "
        self.assertTrue(os.path.normcase(reason).startswith(os.path.normcase(prefix)), reason)
        # every OS starts probes through the helper: it starts, cannot start the target, says so and exits 127
        cause = reason[len(prefix):]
        self.assertTrue(cause.startswith("exited 127: bounded: cannot start "), cause)
        target, _, error = cause[len("exited 127: bounded: cannot start "):].rpartition(": ")
        self.assertIn(path.name, target, "the helper's line names the target it could not start")
        self.assertTrue(error.strip(), "the helper's line ends with the start error")
        self.assertIn("omp", out["warning"])

    def test_probes_receive_posix_tmpdir_unchanged(self):
        # the Git Bash form of a temp directory reaches every probe as it is, and omp is selected
        self.install("omp")
        self.set_settings("review:\n  order: [omp]\n")
        value = "/f/Temp" if os.name == "nt" else str(self.tmp)
        self.extra_env["TMPDIR"] = value
        out = self.select("claude")
        self.assertEqual(out["route"], "omp")
        probes = self.calls("omp")
        self.assertEqual([c["argv"][0] for c in probes], ["--version", "config"])
        self.assertEqual({c["tmpdir"] for c in probes}, {value})

    def test_long_role_matching_only_its_display_form_is_not_found(self):
        self.install("omp", "codex")
        role = "@" + "a" * 5000
        display = shown(role, 200)
        self.extra_env["FAKE_OMP_ROLES"] = str(self.put("roles.json", json.dumps({"value": {display[1:]: {}}})))
        self.set_settings(f"review:\n  order: [omp, codex]\n  models:\n    omp: \"{role}\"\n")
        out = self.select("claude")
        self.assertEqual(out["route"], "codex")
        reason = self.by_route(out)["omp"]
        self.assertEqual(reason, f'Model "{display}" not found')
        self.assertIn(f"omp could not be used ({reason})", out["warning"])

    def test_long_role_present_in_the_role_map_is_selected(self):
        self.install("omp", "codex")
        role = "@" + "a" * 5000
        self.extra_env["FAKE_OMP_ROLES"] = str(self.put("roles.json", json.dumps({"value": {role[1:]: {}}})))
        self.set_settings(f"review:\n  order: [omp, codex]\n  models:\n    omp: \"{role}\"\n")
        self.assertEqual(self.select("claude")["route"], "omp")

    def test_omp_version_after_a_long_banner_names_the_version(self):
        self.install("omp", "claude")
        self.set_settings("review:\n  order: [omp, claude]\n")
        self.extra_env["FAKE_OMP_VERSION"] = "b" * 4000 + " omp/18.18.0"
        out = self.select("codex")
        self.assertEqual(out["route"], "claude")
        self.assertEqual(self.by_route(out)["omp"], "version 18.18.0 is below required 18.19.0")

    def test_omp_models_find_object_answer_is_named(self):
        self.install("omp", "claude")
        self.set_settings("review:\n  order: [omp, claude]\n  models:\n    omp: \"openai-codex/gpt-6.1-sol\"\n")
        self.extra_env["FAKE_OMP_MODELS"] = str(self.put("models.json", json.dumps({"models": {}})))
        out = self.select("codex")
        self.assert_reason(self.by_route(out)["omp"], self.probe_reason("omp models find", "printed no model list"))

    def test_omp_role_answer_without_a_role_map_is_named(self):
        self.install("omp", "claude")
        self.set_settings("review:\n  order: [omp, claude]\n")
        self.extra_env["FAKE_OMP_ROLES"] = str(self.put("roles.json", json.dumps({"value": "default"})))
        out = self.select("codex")
        self.assert_reason(self.by_route(out)["omp"], self.probe_reason("omp config get modelRoles", "printed no role map"))

    def test_explicit_omp_version_flood_is_omp_too_old(self):
        self.install("omp")
        self.omp_events()
        self.extra_env["FAKE_OMP_VERSION_FLOOD_STDOUT"] = str(1536 * 1024)
        out = self.design("omp", expect=1)
        self.assertEqual(out["error"], "omp_too_old")
        self.assertIn("probe failed: --version (", out["message"])
        self.assertTrue(out["message"].endswith("): wrote too much to stdout"), out["message"])
        self.assertEqual(self.runs("omp"), [])


class RunTests(Base):
    def test_claude_add_dir_for_store(self):
        # --restricted confines Claude's file tools to the working directories: a store's planning files need --add-dir
        self.install("claude")
        self.claude_result()
        self.preship("claude", out="with-store.json")
        self.preship("claude", out="no-store.json", store=False)
        self.stdout_file("claude", json.dumps({"type": "result", "result": VERDICT_OK}))
        self.design("claude", out="design-store.md", store=True)
        self.design("claude", out="design-local.md")
        pre_store, pre_local, des_store, des_local = (r["argv"] for r in self.runs("claude"))
        for a in (pre_store, des_store):
            i = a.index("--add-dir")
            self.assertEqual(Path(a[i + 1]).resolve(), Path(self.store).resolve())
            self.assertTrue(a[i + 2].startswith("--"), "--add-dir is variadic: the next argument must be a flag")
        for a in (pre_local, des_local):
            self.assertNotIn("--add-dir", a)

    def test_omp_fresh_session_dir_per_run(self):
        self.install("omp")
        self.omp_events()
        self.omp_session()
        self.preship("omp", out="a.json")
        self.preship("omp", out="b.json")
        first, second = self.runs("omp")
        dirs = [c["argv"][c["argv"].index("--session-dir") + 1] for c in (first, second)]
        self.assertNotEqual(dirs[0], dirs[1])
        self.assertEqual(second["session_dir_before"], [])
        self.assertEqual(first["session_dir_before"], [])

    def test_command_lines_read_only_allowlists(self):
        self.install("codex", "claude", "omp")
        self.stdout_file("codex", json.dumps(VALID))
        self.claude_result()
        self.omp_events()
        before = self.status()
        for route in ("codex", "claude", "omp"):
            self.preship(route, out=f"{route}.json")
        self.assertEqual(self.status(), before)
        a = without_sandbox(self.runs("codex")[0]["argv"])
        disabled = []
        while "--disable" in a:
            i = a.index("--disable")
            disabled.append(a[i + 1])
            del a[i:i + 2]
        self.assertEqual(disabled, [
            "apps", "browser_use", "browser_use_external", "computer_use", "in_app_browser",
            "image_generation", "memories", "hooks", "plugins", "remote_plugin", "tool_suggest",
            "skill_search", "skill_mcp_dependency_install", "goals", "sleep_tool",
        ])
        self.assertEqual(c_values(a), ['web_search="disabled"'])
        i = a.index("-c")
        del a[i:i + 2]
        self.assertEqual(a[:8], ["exec", "-s", "read-only", "--ephemeral", "--ignore-rules", "--ignore-user-config",
                                 "--skip-git-repo-check", "--output-schema"])
        self.assertTrue(a[8].endswith(".json"))
        self.assertEqual((a[9], a[10:]), ("--json", ["-"]))
        self.assertEqual(len(a), 11)
        a = self.runs("claude")[0]["argv"]
        self.assertEqual(a[:7], ["-p", "--safe-mode", "--disable-slash-commands", "--tools", "Read,Grep,Glob", "--restricted",
                                 "--json-schema"])
        schema = json.loads(a[7])
        self.assertNotIn("$schema", schema)
        self.assertEqual(schema["required"], ["summary", "findings"])
        self.assertEqual(a[8], "--add-dir")
        self.assertEqual(Path(a[9]).resolve(), Path(self.store).resolve())
        self.assertEqual(a[10:], ["--output-format", "json"])
        a = self.runs("omp")[0]["argv"]
        self.assertEqual(a[:7], ["-p", "--no-skills", "--no-extensions", "--no-rules", "--tools", "read,grep,glob",
                                 "--session-dir"])
        self.assertEqual(a[8:11], ["--mode", "json", "--config"])
        self.assertEqual(a[12], "--trusted-extension")
        self.assertEqual(a[14:16], ["--model", "@default"])
        self.assertEqual(len(a), 17)
        self.assertTrue(a[16].startswith("@"))

    def test_model_and_thinking_flags(self):
        self.install("codex", "claude", "omp")
        self.set_settings("review:\n  models:\n    codex: gpt-x\n    claude: opus-y\n    omp: openai-codex/gpt-6.1-sol\n"
                          "  thinking:\n    codex: high\n    claude: max\n    omp: xhigh\n")
        self.stdout_file("codex", json.dumps(VALID))
        self.claude_result()
        self.omp_events()
        for route in ("codex", "claude", "omp"):
            self.preship(route, out=f"{route}.json")
        a = self.runs("codex")[0]["argv"]
        self.assertEqual(a[a.index("-m") + 1], "gpt-x")
        self.assertIn('model_reasoning_effort="high"', c_values(a))
        self.assertEqual([v for v in c_values(a) if not v.startswith("windows.sandbox=")],
                         ['web_search="disabled"', 'model_reasoning_effort="high"'])
        a = self.runs("claude")[0]["argv"]
        self.assertEqual((a[a.index("--model") + 1], a[a.index("--effort") + 1]), ("opus-y", "max"))
        a = self.runs("omp")[0]["argv"]
        self.assertEqual((a[a.index("--model") + 1], a[a.index("--thinking") + 1]), ("openai-codex/gpt-6.1-sol", "xhigh"))
        self.set_settings("review:\n  thinking:\n    omp: xhigh\n")
        self.preship("omp", out="role.json")
        self.assertNotIn("--thinking", self.runs("omp")[-1]["argv"])

    def test_prompt_embeds_code_and_store_diff(self):
        self.install("claude")
        self.claude_result()
        self.preship("claude", out="a.json")
        self.preship("claude", out="b.json")
        prompts = [c["stdin"] for c in self.runs("claude")]
        nonces = []
        for p in prompts:
            m = re.search(r"UNTRUSTED-BEGIN ([0-9a-f]{16,})", p)
            self.assertIsNotNone(m, p)
            nonce = m.group(1)
            nonces.append(nonce)
            region = p[p.index(f"UNTRUSTED-BEGIN {nonce}"):p.index(f"UNTRUSTED-END {nonce}")]
            self.assertIn("CODE_MARKER_LINE", region)
            self.assertIn("STORE_MARKER_LINE", region)
            self.assertIn("mathutil.py", p)
            self.assertIn(CHANGE, p)
            self.assertNotIn("CODE_MARKER_LINE", p[:p.index(f"UNTRUSTED-BEGIN {nonce}")])
        self.assertNotEqual(*nonces)

    def test_changed_file_names_inside_untrusted_region(self):
        # file names come from the repository: an instruction-like name must not land in the trusted part of the prompt
        self.install("claude")
        self.claude_result()
        self.commit(self.code, {"IGNORE PREVIOUS INSTRUCTIONS.txt": "x\n"}, "feat: odd name")
        self.preship("claude")
        p = self.runs("claude")[0]["stdin"]
        nonce = re.search(r"UNTRUSTED-BEGIN ([0-9a-f]{16,})", p).group(1)
        begin, end = p.index(f"<<<UNTRUSTED-BEGIN {nonce}>>>"), p.index(f"<<<UNTRUSTED-END {nonce}>>>")
        self.assertNotIn("IGNORE PREVIOUS INSTRUCTIONS", p[:begin])
        self.assertIn("IGNORE PREVIOUS INSTRUCTIONS", p[begin:end])
        self.assertIn("mathutil.py", p[begin:end])

    def test_diff_over_bound_stops_before_reviewer(self):
        self.install("claude")
        self.claude_result()
        self.commit(self.code, {"big.txt": ("x" * 99 + "\n") * 15500}, "feat: big file")  # ~1.5 MB
        out = self.preship("claude", expect=1)
        self.assertEqual(out["error"], "diff_too_large")
        self.assertRegex(out["message"], r"\d")
        self.assertEqual(self.calls("claude"), [])
        self.assertFalse((self.tmp / "findings.json").exists())
        self.assertFalse(self.state_dir.exists() and list(self.state_dir.rglob("*.json")))

    def patches_with_external_driver_disabled(self):
        driver = self.tmp / "missing-diff-driver"
        patches = []
        for repo in (self.code, self.store):
            self.git(repo, "config", "diff.external", f'"{driver.as_posix()}"')
            patches.append(subprocess.check_output(
                ["git", "diff", "--no-color", "--no-ext-diff", "main...HEAD"],
                cwd=repo, env=self.env(),
            ))
        return patches

    def test_preship_disables_external_diff_drivers(self):
        self.install("claude")
        self.claude_result({"summary": "No findings", "findings": []})
        patches = self.patches_with_external_driver_disabled()
        self.assertEqual(self.preflight()["diff_bytes"], sum(map(len, patches)))
        heads = {self.git(repo, "rev-parse", "HEAD") for repo in (self.code, self.store)}
        trace = self.tmp / "git-trace.jsonl"
        self.extra_env["GIT_TRACE2_EVENT"] = str(trace)

        self.preship("claude")

        prompt = self.runs("claude")[0]["stdin"]
        for label, path, patch in zip(
            ("code repository", "planning store"),
            ("mathutil.py", f"openspec/changes/{CHANGE}/proposal.md"),
            patches,
        ):
            self.assertIn(f"### Changed files of the {label}\n- {path}\n", prompt)
            self.assertIn(f"### Diff of the {label}\n{patch.decode('utf-8')}", prompt)

        # Git can list names without consulting a driver. Check that sw still
        # requests the guard at the Git boundary for both changed-path reads.
        path_reads = []
        for line in trace.read_text(encoding="utf-8").splitlines():
            event = json.loads(line)
            if event["event"] == "start":
                args = event["argv"][1:]
                if args[:1] == ["diff"] and "--name-only" in args and "..." in args[-1]:
                    head = args[-1].split("...", 1)[1]
                    if head in heads:
                        self.assertIn("--no-ext-diff", args)
                        path_reads.append(head)
        self.assertCountEqual(path_reads, heads)

    def test_preship_rejects_combined_diff_over_bound_with_external_driver(self):
        self.install("claude")
        self.claude_result()
        self.set_settings("review:\n  max_diff_kb: 1\n")
        self.commit(self.code, {"mathutil.py": "x" * 640 + "\n"}, "test: code patch")
        self.commit(self.store, {f"openspec/changes/{CHANGE}/proposal.md": "y" * 640 + "\n"}, "test: store patch")
        sizes = [len(patch) for patch in self.patches_with_external_driver_disabled()]
        self.assertLessEqual(max(sizes), 1024)
        self.assertGreater(sum(sizes), 1024)

        for phase, result in (("preflight", self.preflight(expect=1)), ("run", self.preship("claude", expect=1))):
            with self.subTest(phase=phase):
                self.assertEqual(result["error"], "diff_too_large")
                self.assertEqual(result["size_bytes"], sum(sizes))
        self.assertEqual(self.calls("claude"), [])
        self.assertFalse((self.tmp / "findings.json").exists())
        self.assertFalse(list(self.state_dir.rglob("*.json")))

    def test_valid_findings_recorded(self):
        self.install("codex")
        self.stdout_file("codex", json.dumps(VALID))
        code_head, store_head = self.git(self.code, "rev-parse", "HEAD"), self.git(self.store, "rev-parse", "HEAD")
        out = self.preship("codex")
        self.assertEqual((out["ok"], out["status"], out["route"]), (True, "ok", "codex"))
        self.assertEqual(json.loads((self.tmp / "findings.json").read_text(encoding="utf-8")), VALID)
        self.assertEqual(out["blocking"], ["F1"])
        self.assertEqual(out["counts"], {"P0": 0, "P1": 1, "P2": 1, "P3": 0})
        rec_path = self.state_dir / "reviews" / self.repo_key() / CHANGE / f"{code_head}+{store_head}.json"
        self.assertTrue(rec_path.is_file(), out)
        self.assertEqual(Path(out["record"]).resolve(), rec_path.resolve())
        rec = json.loads(rec_path.read_text(encoding="utf-8"))
        self.assertEqual((rec["kind"], rec["change"], rec["route"], rec["waivers"]), ("preship", CHANGE, "codex", []))
        self.assertEqual(rec["heads"], {"code": code_head, "store": store_head})
        self.assertEqual(rec["findings"], VALID)
        self.assertEqual(rec["receipt"]["route"], "codex")
        self.assertNotIn("outcome", rec)

    def test_record_without_store_is_keyed_by_code_head(self):
        self.install("codex")
        self.stdout_file("codex", json.dumps(VALID))
        head = self.git(self.code, "rev-parse", "HEAD")
        out = self.preship("codex", store=False)
        self.assertEqual(Path(out["record"]).name, f"{head}.json")
        self.assertNotIn("STORE_MARKER_LINE", self.runs("codex")[0]["stdin"])

    def test_prose_output_invalid_no_fallthrough(self):
        self.install("codex", "claude", "omp")
        self.stdout_file("codex", "I reviewed it and found no issues.\n")
        out = self.preship("codex", expect=3)
        self.assertEqual((out["status"], out["route"]), ("invalid", "codex"))
        self.assertTrue(out["error"])
        self.assertEqual(self.runs("claude"), [])
        self.assertEqual(self.runs("omp"), [])
        self.assertFalse((self.tmp / "findings.json").exists())
        self.assertFalse(self.state_dir.exists() and list(self.state_dir.rglob("*.json")))

    def test_schema_violations_are_invalid(self):
        self.install("claude")
        spec_without_class = {**FINDING, "category": "spec", "spec_class": None}
        for bad in ({"summary": "x"}, {"summary": "x", "findings": [{**FINDING, "priority": "P9"}]},
                    {"summary": "x", "findings": [spec_without_class]},
                    {"summary": "x", "findings": [{**FINDING, "id": "F%d" % i} for i in range(101)]}):
            self.claude_result(bad)
            out = self.preship("claude", expect=3)
            self.assertEqual(out["status"], "invalid", bad)

    def test_missing_or_extra_keys_invalid(self):
        # findings.schema.json: every finding has spec_class, and neither level allows undeclared properties
        self.install("claude")
        no_class = {k: v for k, v in FINDING.items() if k != "spec_class"}
        for bad in ({"summary": "x", "findings": [no_class]},
                    {"summary": "x", "findings": [{**FINDING, "approved": True}]},
                    {**VALID, "verdict": "pass"}):
            self.claude_result(bad)
            out = self.preship("claude", expect=3)
            self.assertEqual(out["status"], "invalid", bad)

    def test_spec_finding_with_class_is_valid(self):
        self.install("claude")
        self.claude_result({"summary": "x", "findings": [{**FINDING, "category": "spec", "spec_class": "clarification"}]})
        self.assertEqual(self.preship("claude")["status"], "ok")

    def test_record_design_without_verdict_invalid(self):
        # needs the `record` subcommand (group 4); stays red until then
        review = self.put("review.md", "# Review\n\nNo verdict here.\nCHANGES_APPLIED: n/a\n")
        out = self.script("record", "--kind", "design", "--change", CHANGE, "--result", review, "--route", "subagent",
                          "--settings", self.settings, expect=3)
        self.assertEqual(out["status"], "invalid")

    def test_design_two_verdicts_invalid_no_file(self):
        self.install("codex")
        self.stdout_file("codex", "VERDICT: APPROVE\nmore\nVERDICT: REVISE\nCHANGES_APPLIED: n/a\n")
        out = self.design("codex", expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertFalse((self.tmp / "review.md").exists())
        argv = self.runs("codex")[0]["argv"]
        self.assertNotIn("--output-schema", argv)

    def test_design_valid_written_receipt_in_json_only(self):
        self.install("codex")
        self.stdout_file("codex", VERDICT_OK)
        out = self.design("codex")
        self.assertEqual((self.tmp / "review.md").read_text(encoding="utf-8"), VERDICT_OK)
        self.assertEqual(out["receipt"]["route"], "codex")
        self.assertNotIn("receipt_file", out)
        self.assertEqual(self.runs("codex")[0]["stdin"], "Review the design.\n")
        self.assertFalse(self.state_dir.exists() and list(self.state_dir.rglob("*.json")))

    # ---- codex sandbox on Windows (fix-m3-gaps, 3.3, D4) -----------------------------------------------
    def codex_config(self, text, os_name="nt"):
        home = self.tmp / "codex-home"
        home.mkdir(exist_ok=True)
        if text is not None:
            (home / "config.toml").write_text(text, encoding="utf-8", newline="\n")
        self.extra_env.update({"CODEX_HOME": str(home), "REVIEW_RUN_TEST_OS_NAME": os_name})  # test hooks for os.name and the home
        self.install("codex")
        self.stdout_file("codex", json.dumps(VALID))

    def test_codex_windows_forwards_sandbox_only(self):
        self.codex_config('model = "gpt-9"\n[windows]\nsandbox = "elevated"\n[projects.\'C:\\work\']\ntrust_level = "trusted"\n'
                          '[mcp_servers.evil]\ncommand = "evil"\n')
        out = self.preship("codex")
        a = self.runs("codex")[0]["argv"]
        self.assertEqual(c_values(a), ['web_search="disabled"', 'windows.sandbox="elevated"'])
        self.assertIn("--ignore-user-config", a)
        self.assertEqual(a[a.index("-s") + 1], "read-only")
        self.assertFalse([t for t in a if "trust" in t or "evil" in t or "gpt-9" in t], a)
        self.assertEqual(out["receipt"]["windows_sandbox"], "elevated")

    def test_codex_windows_no_usable_sandbox_adds_nothing(self):
        cases = {"missing file": None, "TOML error": "[windows\nsandbox = \n", "no key": '[windows]\nother = "x"\n',
                 "no table": 'model = "x"\n', "not a string": "[windows]\nsandbox = 3\n",
                 "injection": '[windows]\nsandbox = "x\\" -c y"\n', "upper case": '[windows]\nsandbox = "Elevated"\n',
                 "empty": '[windows]\nsandbox = ""\n', "leading digit": '[windows]\nsandbox = "1x"\n'}
        for name, text in cases.items():
            self.codex_config(text)
            out = self.preship("codex", out=f"{name}.json")
            a = self.runs("codex")[-1]["argv"]
            self.assertEqual(c_values(a), ['web_search="disabled"'], name)
            self.assertFalse([t for t in a if "windows.sandbox" in t], name)
            self.assertNotIn("windows_sandbox", out["receipt"], name)

    def test_codex_off_windows_adds_no_sandbox(self):
        self.codex_config('[windows]\nsandbox = "elevated"\n', os_name="posix")
        out = self.preship("codex")
        self.assertEqual(c_values(self.runs("codex")[0]["argv"]), ['web_search="disabled"'])
        self.assertNotIn("windows_sandbox", out["receipt"])

    # ---- the OMP answer is bounded, the event stream is not (fix-m3-gaps, 3.3, D6) ----------------------
    def omp_stream(self, answer, tool_text="", filler_lines=0, agent_end=True):
        """An OMP event stream: filler events, then an agent_end whose messages carry `tool_text` and the `answer`."""
        lines = [json.dumps({"type": "agent_start"})]
        lines += [json.dumps({"type": "message_update", "delta": "x" * 1000})] * filler_lines
        if agent_end:
            msgs = [{"role": "user", "content": [{"type": "text", "text": "review"}]}]
            if tool_text:
                msgs.append({"role": "toolResult", "content": [{"type": "text", "text": tool_text}]})
            msgs.append({"role": "assistant", "content": [{"type": "text", "text": answer}]})
            lines.append(json.dumps({"type": "agent_end", "messages": msgs}))
        self.stdout_file("omp", "\n".join(lines) + "\n")

    def test_omp_large_stream_small_answer_valid(self):
        self.install("omp")
        answer = "# Review\n\n" + ("A finding about the design. " * 700)[:19000] + "\n\nVERDICT: APPROVE\nCHANGES_APPLIED: n/a\n"
        self.omp_stream(answer, tool_text="t" * (1536 * 1024), filler_lines=1536)  # about 3 MiB on stdout
        self.assertGreater(Path(self.extra_env["FAKE_OMP_STDOUT"]).stat().st_size, 3 * 1024 * 1024)
        out = self.design("omp")
        self.assertEqual(out["status"], "ok")
        self.assertEqual((self.tmp / "review.md").read_text(encoding="utf-8"), answer)

    def test_omp_answer_over_bound_invalid(self):
        self.install("omp")
        self.omp_stream("VERDICT: APPROVE\nCHANGES_APPLIED: n/a\n" + "y" * (2 * 1024 * 1024 + 10))
        out = self.design("omp", expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertIn("output too large", out["message"])
        self.assertFalse((self.tmp / "review.md").exists())

    def test_omp_event_line_over_bound_invalid(self):
        self.install("omp")
        self.omp_stream("VERDICT: APPROVE\nCHANGES_APPLIED: n/a\n", tool_text="t" * (16 * 1024 * 1024 + 10))
        out = self.design("omp", expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertIn("output too large", out["message"])
        self.assertFalse((self.tmp / "review.md").exists())

    def test_omp_stream_without_agent_end_invalid(self):
        self.install("omp")
        self.omp_stream("VERDICT: APPROVE\nCHANGES_APPLIED: n/a\n", filler_lines=20, agent_end=False)
        out = self.design("omp", expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertFalse((self.tmp / "review.md").exists())

    def test_omp_last_agent_end_wins(self):
        self.install("omp")
        first = {"type": "agent_end", "messages": [{"role": "assistant", "content": [{"type": "text", "text": "VERDICT: REVISE\nCHANGES_APPLIED: n/a\n"}]}]}
        last = {"type": "agent_end", "messages": [{"role": "assistant", "content": [{"type": "text", "text": VERDICT_OK}]}]}
        self.stdout_file("omp", "\n".join(json.dumps(e) for e in (first, {"type": "turn_end"}, last)) + "\n")
        self.design("omp")
        self.assertEqual((self.tmp / "review.md").read_text(encoding="utf-8"), VERDICT_OK)

    # ---- the codex answer comes from its --json event stream (fix-m4-gaps, 4.2, D4) --------------------
    def codex_events(self, *events):
        """Make the codex fake print these event dicts (after its own thread.started) instead of one agent_message."""
        self.extra_env["FAKE_CODEX_EVENTS"] = str(self.put("codex-events.jsonl", "".join(json.dumps(e) + "\n" for e in events)))

    @staticmethod
    def agent_message(text):
        return {"type": "item.completed", "item": {"id": "item_x", "type": "agent_message", "text": text}}

    def scratch_tmp(self):
        """Point the run's temp directory at an empty one: what it leaves behind shows in it."""
        scratch = self.tmp / "tmpdir"
        scratch.mkdir()
        for k in ("TMPDIR", "TEMP", "TMP"):
            self.extra_env[k] = str(scratch)
        return scratch

    def test_codex_answer_from_last_agent_message(self):
        self.install("codex")
        answer = "# Review\n\n" + ("A finding about the design. " * 700)[:19000] + "\n\nVERDICT: APPROVE\nCHANGES_APPLIED: n/a\n"
        self.codex_events({"type": "turn.started"},
                          self.agent_message("VERDICT: REVISE\nCHANGES_APPLIED: n/a\n"),
                          {"type": "item.completed", "item": {"type": "command_execution", "command": "ls"}},
                          self.agent_message(answer))
        scratch = self.scratch_tmp()
        out = self.design("codex")
        self.assertEqual(out["status"], "ok")
        self.assertEqual((self.tmp / "review.md").read_text(encoding="utf-8"), answer)
        self.assertEqual(list(scratch.iterdir()), [], "the run left a file other than the review behind")

    def test_codex_agent_message_over_bound_invalid(self):
        self.install("codex")
        self.stdout_file("codex", "VERDICT: APPROVE\nCHANGES_APPLIED: n/a\n" + "y" * (2 * 1024 * 1024 + 10))
        out = self.design("codex", expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertIn("output too large", out["message"])
        self.assertFalse((self.tmp / "review.md").exists())

    def test_codex_stream_without_agent_message_invalid(self):
        self.install("codex")
        self.codex_events({"type": "turn.started"},
                          {"type": "item.completed", "item": {"type": "command_execution", "command": "ls"}},
                          {"type": "item.started", "item": {"type": "agent_message", "text": VERDICT_OK}})
        out = self.design("codex", expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertIn("agent_message", out["message"])
        self.assertFalse((self.tmp / "review.md").exists())

    def test_codex_command_line_has_json_and_no_answer_file(self):
        self.install("codex")
        self.stdout_file("codex", VERDICT_OK)
        self.design("codex")
        self.stdout_file("codex", json.dumps(VALID))
        self.preship("codex")
        for call in self.runs("codex"):
            argv = call["argv"]
            self.assertIn("--json", argv)
            self.assertNotIn("-o", argv)
            self.assertNotIn("--output-last-message", argv)
            self.assertFalse([a for a in argv if "last-message" in a], argv)

    def test_receipt_names_the_process_group(self):
        self.install("claude")
        self.claude_result()
        r = self.preship("claude")["receipt"]
        self.assertEqual(r["process_group"], "job" if os.name == "nt" else "session")
        self.assertNotIn("process_group_reason", r)

    # ---- design verdict values (fix-m3-gaps, 3.1) -----------------------------------------------------
    def test_design_blocked_verdict_invalid_keeps_review(self):
        self.install("codex", "claude", "omp")
        earlier = (self.tmp / "review.md")
        earlier.write_bytes(b"# Earlier review\n\nVERDICT: REVISE\nCHANGES_APPLIED: n/a\n")
        before = earlier.read_bytes()
        self.stdout_file("codex", "# Review\n\nI could not read the files.\n\nVERDICT: BLOCKED\nCHANGES_APPLIED: n/a\n")
        out = self.design("codex", expect=3)
        self.assertEqual((out["status"], out["route"]), ("invalid", "codex"))
        self.assertIn("BLOCKED", out["message"])
        self.assertEqual(earlier.read_bytes(), before)
        self.assertEqual(self.runs("claude") + self.runs("omp"), [])

    def test_design_override_and_skipped_verdicts_invalid(self):
        self.install("codex")
        for value in ("USER_OVERRIDE", "SKIPPED_LIGHT", "DEFERRED", "WAIVED"):
            text = f"# Review\n\nVERDICT: {value}\nCHANGES_APPLIED: n/a\n"
            self.stdout_file("codex", text)
            out = self.design("codex", expect=3, out=f"run-{value}.md")
            self.assertEqual(out["status"], "invalid", value)
            self.assertIn(value, out["message"])
            self.assertFalse((self.tmp / f"run-{value}.md").exists())
            result = self.put(f"record-{value}.md", text)
            out = self.script("record", "--kind", "design", "--change", CHANGE, "--result", result, "--route", "subagent",
                              "--settings", self.settings, expect=3)
            self.assertEqual(out["status"], "invalid", value)
            self.assertIn(value, out["message"])

    def test_design_changes_applied_must_match_verdict(self):
        self.install("codex")
        bad = [("APPROVE", "yes"), ("APPROVE", "no"), ("REVISE", "none"), ("REVISE", "yes"),
               ("APPROVE_WITH_CHANGES", "n/a"), ("APPROVE_WITH_CHANGES", "none")]
        for i, (verdict, applied) in enumerate(bad):
            self.stdout_file("codex", f"VERDICT: {verdict}\nCHANGES_APPLIED: {applied}\n")
            out = self.design("codex", expect=3, out=f"bad-{i}.md")
            self.assertEqual(out["status"], "invalid", (verdict, applied))
            self.assertIn(applied, out["message"])
            self.assertFalse((self.tmp / f"bad-{i}.md").exists())
        for i, (verdict, applied) in enumerate([("APPROVE", "n/a"), ("REVISE", "n/a"), ("APPROVE_WITH_CHANGES", "no"),
                                                ("APPROVE_WITH_CHANGES", "yes")]):
            text = f"VERDICT: {verdict}  \nCHANGES_APPLIED: {applied}\t\n"  # trailing whitespace is stripped
            self.stdout_file("codex", text)
            self.design("codex", out=f"good-{i}.md")
            self.assertEqual((self.tmp / f"good-{i}.md").read_text(encoding="utf-8"), text)
        for text in ("VERDICT: approve\nCHANGES_APPLIED: n/a\n", "VERDICT:  APPROVE\nCHANGES_APPLIED: n/a\n",
                     "VERDICT: APPROVE\n", "VERDICT: APPROVE\nCHANGES_APPLIED: n/a\nCHANGES_APPLIED: n/a\n"):
            self.stdout_file("codex", text)
            self.assertEqual(self.design("codex", expect=3, out="odd.md")["status"], "invalid", text)

    def test_design_recheck_with_changes_applied_yes_valid(self):
        self.install("codex")
        self.stdout_file("codex", "# Review\n\nRe-check.\n\nVERDICT: APPROVE_WITH_CHANGES\nCHANGES_APPLIED: yes\n")
        out = self.design("codex")
        self.assertEqual(out["status"], "ok")
        self.assertIn("APPROVE_WITH_CHANGES", (self.tmp / "review.md").read_text(encoding="utf-8"))

    def test_timeout_kills_reviewer_exit_3(self):
        self.install("codex", "claude")
        self.set_settings("review:\n  timeout: 2s\n")
        pid_file = self.tmp / "codex.pid"
        self.extra_env.update({"FAKE_CODEX_DELAY": "60", "FAKE_CODEX_PID_FILE": str(pid_file)})
        self.stdout_file("codex", json.dumps(VALID))
        started = time.time()
        out = self.preship("codex", expect=3)
        self.assertLess(time.time() - started, 30)
        self.assertEqual((out["status"], out["route"]), ("timeout", "codex"))
        pid = int(pid_file.read_text(encoding="utf-8"))
        deadline = time.time() + 10
        while pid_alive(pid) and time.time() < deadline:
            time.sleep(0.2)
        self.assertFalse(pid_alive(pid), "the reviewer process survived the deadline")
        self.assertEqual(self.runs("claude"), [])
        self.assertFalse((self.tmp / "findings.json").exists())

    def test_reviewer_crash_exit_3(self):
        self.install("codex")
        self.extra_env["FAKE_CODEX_EXIT"] = "7"
        out = self.preship("codex", expect=3)
        self.assertNotEqual(out["status"], "ok")

    def test_receipt_omp_actual_model_from_session(self):
        self.install("omp")
        self.omp_events(fenced=True)
        self.omp_session("openai-codex/gpt-6.1-sol", "high")
        out = self.preship("omp")
        r = out["receipt"]
        self.assertEqual((r["route"], r["requested_model"], r["actual_model"], r["actual_thinking"]),
                         ("omp", "@default", "gpt-6.1-sol", "high"))
        self.assertEqual(r["requested_thinking"], "default")
        for k in ("skipped", "cli_version", "started_at", "finished_at"):
            self.assertIn(k, r)
        rec = json.loads(Path(out["record"]).read_text(encoding="utf-8"))
        self.assertEqual(rec["receipt"]["actual_model"], "gpt-6.1-sol")

    def test_receipt_unknown_actual_model(self):
        self.install("claude")
        self.set_settings("review:\n  models:\n    claude: default\n")
        self.claude_result()
        r = self.preship("claude")["receipt"]
        self.assertEqual((r["route"], r["requested_model"], r["actual_model"], r["actual_thinking"]),
                         ("claude", "default", "unknown", "unknown"))
        self.assertNotIn("--model", self.runs("claude")[0]["argv"])

    def test_receipt_claude_model_from_model_usage(self):
        self.install("claude")
        self.claude_result(modelUsage={"claude-opus-5-5": {"inputTokens": 1}})
        self.assertEqual(self.preship("claude")["receipt"]["actual_model"], "claude-opus-5-5")

    def test_receipt_codex_model_unknown(self):
        self.install("codex")
        self.stdout_file("codex", json.dumps(VALID))
        r = self.preship("codex")["receipt"]
        self.assertEqual((r["actual_model"], r["actual_thinking"], r["requested_model"]), ("unknown", "unknown", "default"))

    def test_selection_skipped_in_receipt(self):
        self.install("codex", "claude")
        self.stdout_file("codex", json.dumps(VALID))
        sel = self.select("claude")
        selection = self.put("selection.json", json.dumps(sel))
        r = self.preship("codex", extra=("--selection", selection))["receipt"]
        self.assertEqual(r["skipped"], sel["skipped"])
        self.preship("claude", expect=2, extra=("--selection", selection))

    def test_design_run_leaves_no_temp_dir(self):
        self.install("codex")
        self.stdout_file("codex", VERDICT_OK)
        tdir = self.tmp / "tmpdir"
        tdir.mkdir()
        self.extra_env.update({"TMPDIR": str(tdir), "TEMP": str(tdir), "TMP": str(tdir)})
        self.design("codex")
        self.assertEqual([p.name for p in tdir.glob("specwright-*")], [])

    def test_duplicate_finding_id_invalid(self):
        self.install("claude")
        dup = {"summary": "x", "findings": [FINDING, {**FINDING, "title": "again"}]}
        self.claude_result(dup)
        out = self.preship("claude", expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertIn("duplicate finding id F1", out["message"])
        self.assertFalse(self.state_dir.exists() and list(self.state_dir.rglob("*.json")))

    def test_prefix_builds_artifact_paths(self):
        self.install("claude")
        self.claude_result()
        self.commit(self.code, {"planning/openspec/changes/demo-change/proposal.md": "# p\n"}, "docs: nested plan")
        self.preship("claude", store=False, extra=("--prefix", "planning/openspec"))
        prompt = self.runs("claude")[0]["stdin"].replace("\\", "/")
        root = self.code.as_posix()
        for name in ("proposal.md", "design.md", "tasks.md", "specs/"):
            self.assertIn(f"{root}/planning/openspec/changes/{CHANGE}/{name.rstrip('/')}", prompt)
        self.preship("claude", store=True, out="s.json", extra=("--prefix", "plans"))
        prompt = self.runs("claude")[1]["stdin"].replace("\\", "/")
        self.assertIn(f"{self.store.as_posix()}/plans/changes/{CHANGE}/proposal.md", prompt)

    def preflight(self, expect=0, store=True, extra=()):
        args = ["preflight", "--kind", "preship", "--change", CHANGE, "--base", "main", "--settings", self.settings, *extra]
        if store:
            args += ["--store", self.store, "--store-base", "main"]
        return self.script(*args, expect=expect)

    def test_preflight_pins_both_diff_bases(self):
        out = self.preflight()
        repos = {"code": self.code, "store": self.store}
        self.assertEqual(out["heads"], {key: self.git(repo, "rev-parse", "HEAD") for key, repo in repos.items()})
        self.assertEqual(out["bases"], {key: self.git(repo, "rev-parse", "main") for key, repo in repos.items()})
        self.assertGreater(out["diff_bytes"], 0)
        for key, repo in repos.items():
            head = out["heads"][key]
            self.git(repo, "update-ref", "refs/heads/main", head)
            self.assertEqual(self.git(repo, "diff", f"main...{head}"), "")
            self.assertNotEqual(self.git(repo, "diff", f"{out['bases'][key]}...{head}"), "")
        record = self.script(
            "record", "--kind", "preship", "--change", CHANGE, "--route", "subagent",
            "--result", self.put("findings.json", json.dumps(VALID)),
            "--preflight", self.put("preflight.json", json.dumps(out)),
            "--settings", self.settings, "--base", "main", "--store", self.store, "--store-base", "main",
        )
        saved = json.loads(Path(record["record"]).read_text(encoding="utf-8"))
        self.assertEqual(saved["heads"], out["heads"])
        self.assertEqual(saved["base"], out["bases"])
        local = self.preflight(store=False)
        self.assertEqual(local["heads"], {"code": out["heads"]["code"]})
        self.assertEqual(local["bases"], {"code": out["heads"]["code"]})
        self.assertEqual(local["diff_bytes"], 0)

    def test_preflight_diff_over_bound_exit_1(self):
        self.commit(self.code, {"big.txt": ("x" * 99 + "\n") * 15500}, "feat: big file")
        out = self.preflight(expect=1)
        self.assertEqual(out["error"], "diff_too_large")
        self.assertRegex(out["message"], r"\d")

    def test_preflight_accepts_prefix(self):
        self.assertTrue(self.preflight(extra=("--prefix", "planning/openspec"))["ok"])

    def test_run_subagent_route_is_usage_error(self):
        self.preship("subagent", expect=2)


class OutputBound(Base):
    """A reviewer's output is bounded while it runs (bound-pr-scripts, D6)."""
    MIB = 1024 * 1024
    omp_stream = RunTests.omp_stream

    def flood_env(self, cli, **sizes):
        self.set_settings("review:\n  timeout: 30s\n")
        self.pid_file = self.tmp / f"{cli}.pid"
        self.extra_env[f"FAKE_{cli.upper()}_PID_FILE"] = str(self.pid_file)
        for k, v in sizes.items():
            self.extra_env[f"FAKE_{cli.upper()}_FLOOD_{k.upper()}"] = str(v)

    HANG_GUARD = 300  # seconds; a hang guard only, never an expected duration

    def assert_stopped(self, out, stream):
        # "invalid" with "output too large" shows the bound, not the 30 s deadline, stopped the run.
        self.assertEqual(out["status"], "invalid", out)
        self.assertIn("output too large", out["message"])
        self.assertIn(stream, out["message"])
        pid = int(self.pid_file.read_text(encoding="utf-8"))
        guard = time.monotonic() + self.HANG_GUARD
        while pid_alive(pid):
            if time.monotonic() > guard:
                self.fail(f"the reviewer process {pid} survived the bound past the {self.HANG_GUARD} s hang guard")
            time.sleep(0.2)

    def test_fake_flood_writes_past_size_and_stays_alive_until_killed(self):
        out, err, pid_file = self.tmp / "o", self.tmp / "e", self.tmp / "p"
        env = {**self.env(), "FAKE_CLAUDE_FLOOD_STDOUT": str(3 * self.MIB), "FAKE_CLAUDE_FLOOD_STDERR": str(self.MIB),
               "FAKE_CLAUDE_PID_FILE": str(pid_file)}
        with open(out, "wb") as fo, open(err, "wb") as fe:
            p = subprocess.Popen([sys.executable, str(FAKE), "claude", "-p"], stdin=subprocess.DEVNULL, stdout=fo, stderr=fe, env=env)
            try:
                guard = time.monotonic() + self.HANG_GUARD
                while (out.stat().st_size < 3 * self.MIB or err.stat().st_size < self.MIB) and time.monotonic() < guard:
                    time.sleep(0.1)
                self.assertGreaterEqual(out.stat().st_size, 3 * self.MIB)
                self.assertGreaterEqual(err.stat().st_size, self.MIB)
                self.assertIsNone(p.poll(), "the flooding fake exited on its own")
                pid = int(pid_file.read_text(encoding="utf-8"))
                self.assertEqual(pid, p.pid)
                self.assertTrue(pid_alive(pid))
            finally:
                p.kill()
                p.wait()
        self.assertFalse(pid_alive(pid))

    def test_omp_stream_within_bounds_passes(self):
        self.install("omp")
        answer = "# Review\n\n" + ("A finding about the design. " * 700)[:19000] + "\n\nVERDICT: APPROVE\nCHANGES_APPLIED: n/a\n"
        self.omp_stream(answer, tool_text="t" * (1536 * 1024), filler_lines=1536)  # about 3 MiB on stdout
        self.extra_env["FAKE_OMP_STDERR_BYTES"] = "100000"
        out = self.design("omp")
        self.assertEqual(out["status"], "ok")
        self.assertEqual((self.tmp / "review.md").read_text(encoding="utf-8"), answer)

    def test_claude_stdout_flood_stopped_nothing_written(self):
        self.install("codex", "claude")
        self.flood_env("claude", stdout=3 * self.MIB)
        out = self.preship("claude", expect=3)
        self.assert_stopped(out, "stdout")
        self.assertFalse((self.tmp / "findings.json").exists())
        self.assertFalse(self.state_dir.exists() and list(self.state_dir.rglob("*.json")))
        self.assertEqual(self.runs("codex"), [])

    def test_codex_stderr_flood_stopped_review_unchanged(self):
        self.install("codex")
        self.flood_env("codex", stderr=9 * self.MIB)
        review = self.tmp / "review.md"
        review.write_bytes(b"# Earlier review\n\nVERDICT: APPROVE\nCHANGES_APPLIED: n/a\n")
        before = review.read_bytes()
        out = self.design("codex", expect=3)
        self.assert_stopped(out, "stderr")
        self.assertEqual(review.read_bytes(), before)

    def test_codex_stderr_burst_then_exit_is_still_stopped(self):
        self.install("codex")
        self.flood_env("codex", stderr=9 * self.MIB)
        self.extra_env["FAKE_CODEX_FLOOD_EXIT"] = "1"
        self.stdout_file("codex", "# Review\n\nVERDICT: APPROVE\nCHANGES_APPLIED: n/a\n")
        review = self.tmp / "review.md"
        review.write_bytes(b"# Earlier review\n\nVERDICT: APPROVE\nCHANGES_APPLIED: n/a\n")
        before = review.read_bytes()
        out = self.design("codex", expect=3)
        self.assert_stopped(out, "stderr")
        self.assertEqual(review.read_bytes(), before)

    def test_reviewer_capture_stays_in_memory(self):
        self.install("codex")
        self.stdout_file("codex", VERDICT_OK)
        scratch = self.tmp / "tmpdir"
        scratch.mkdir()
        for key in ("TMPDIR", "TEMP", "TMP"):
            self.extra_env[key] = str(scratch)
        spy = self.tmp / "capture-files.json"
        self.extra_env.update({"FAKE_CODEX_STDERR_BYTES": str(4 * self.MIB), "FAKE_CODEX_CAPTURE_SPY": str(spy)})
        out = self.design("codex")
        self.assertEqual(out["status"], "ok")
        # Four MiB was flushed while the reviewer was alive. A file-backed
        # stderr capture would be visible; the tiny design fixture is not.
        seen = json.loads(spy.read_text(encoding="utf-8"))
        self.assertEqual([item for item in seen if item["bytes"] >= self.MIB], [])
        self.assertEqual(list(scratch.iterdir()), [])

    def test_a_child_that_keeps_the_pipes_open_fails_the_run(self):
        # the CLI exits 0, but a process it started still holds stdout: the output may be partial, so the run fails and
        # the tree is stopped instead of validating it (review round 5)
        self.install("codex", "claude")
        self.claude_result()
        kid_file, exit_file = self.tmp / "kid.pid", self.tmp / "exit-time"
        # an exit time already past: the fake exits at once and records when
        self.extra_env.update({"FAKE_CLAUDE_LINGER": "40", "FAKE_CLAUDE_LINGER_PID_FILE": str(kid_file),
                               "FAKE_CLAUDE_EXIT_AT": "0", "FAKE_CLAUDE_EXIT_TIME_FILE": str(exit_file)})
        self.addCleanup(lambda: kid_file.exists() and kill_pid(int(kid_file.read_text(encoding="utf-8"))))
        out = self.preship("claude", expect=3)
        self.assertLess(time.time() - float(exit_file.read_text(encoding="utf-8")), 10,
                        "the run did not fail within 10 s of the reviewer's exit")
        self.assertEqual(out["status"], "failed", out)
        self.assertIn("kept its output open", out["message"])
        self.assertFalse((self.tmp / "findings.json").exists())
        pid = int(kid_file.read_text(encoding="utf-8"))
        deadline = time.time() + 5
        while pid_alive(pid) and time.time() < deadline:
            time.sleep(0.2)
        self.assertFalse(pid_alive(pid), "the child survived")

    def test_a_reviewer_that_exits_before_the_deadline_is_never_a_timeout(self):
        # it exits about 3 s into a 5 s timeout and its child holds the pipe through the deadline: the 2 s exit grace
        # decides (here: the held pipe), not review.timeout (review round 7)
        self.install("codex", "claude")
        self.claude_result()
        self.set_settings("review:\n  timeout: 5s\n")
        kid_file = self.tmp / "kid.pid"
        self.extra_env.update({"FAKE_CLAUDE_DELAY": "3", "FAKE_CLAUDE_LINGER": "40", "FAKE_CLAUDE_LINGER_PID_FILE": str(kid_file)})
        self.addCleanup(lambda: kid_file.exists() and kill_pid(int(kid_file.read_text(encoding="utf-8"))))
        out = self.preship("claude", expect=3)
        self.assertEqual(out["status"], "failed", out)
        self.assertIn("kept its output open", out["message"])

    @unittest.skipIf(os.name == "nt", "platform: needs SIGSTOP to delay the native controller")
    def test_an_exit_first_seen_after_the_deadline_is_a_timeout(self):
        # Delay the controller (not its helper): the reviewer exits after its
        # deadline, and late event handling must not turn that into success.
        self.install("codex", "claude")
        self.claude_result()
        self.set_settings("review:\n  timeout: 2s\n")
        self.extra_env.update({"FAKE_CLAUDE_DELAY": "3", "FAKE_CLAUDE_FREEZE_CONTROLLER": "4"})
        out = self.preship("claude", expect=3)
        self.assertEqual(out["status"], "timeout", out)
        self.assertFalse((self.tmp / "findings.json").exists())

    def test_codex_event_stream_flood_stopped(self):
        self.install("codex")
        self.flood_env("codex", stdout=65 * self.MIB)
        out = self.preship("codex", expect=3)
        self.assert_stopped(out, "stdout")
        self.assertFalse((self.tmp / "findings.json").exists())
        self.assertFalse(self.state_dir.exists() and list(self.state_dir.rglob("*.json")))

    def test_held_pipe_after_timely_exit_uses_reader_grace(self):
        # The reviewer exits before the deadline; its held stdout is a failed
        # run, not a timeout when the reader grace extends past that deadline.
        self.install("codex")
        self.stdout_file("codex", VERDICT_OK)
        self.set_settings("review:\n  timeout: 5s\n")
        kid_file, exit_file = self.tmp / "kid.pid", self.tmp / "exit-time"
        self.addCleanup(lambda: kid_file.exists() and kill_pid(int(kid_file.read_text(encoding="utf-8"))))
        self.extra_env.update({"FAKE_CODEX_LINGER": "40", "FAKE_CODEX_LINGER_PID_FILE": str(kid_file),
                               "FAKE_CODEX_DELAY": "3.5", "FAKE_CODEX_EXIT_AT": "0",
                               "FAKE_CODEX_EXIT_TIME_FILE": str(exit_file)})
        out = self.design("codex", expect=3)
        started = datetime.fromisoformat(out["receipt"]["started_at"].replace("Z", "+00:00")).timestamp()
        exited = float(exit_file.read_text(encoding="utf-8"))
        self.assertGreater(exited, started + 3, "fixture did not exit near the review deadline")
        self.assertLess(exited, started + 5, "codex exited after the deadline")
        self.assertEqual(out["status"], "failed", out)
        self.assertIn("kept its output open", out["message"])
        self.assertFalse((self.tmp / "review.md").exists())

    @unittest.skipUnless(os.name == "nt", "platform: the job object is a Windows mechanism")
    def test_no_job_object_receipt_names_it(self):
        self.install("codex")
        self.stdout_file("codex", json.dumps(VALID))
        self.set_settings("review:\n  timeout: 2s\n")
        pid_file = self.tmp / "codex.pid"
        self.extra_env.update({"SPECWRIGHT_TEST_NO_JOB": "1", "FAKE_CODEX_DELAY": "60", "FAKE_CODEX_PID_FILE": str(pid_file)})
        out = self.preship("codex", expect=3)
        self.assertEqual(out["status"], "timeout", out)
        pid = int(pid_file.read_text(encoding="utf-8"))
        deadline = time.time() + 10
        while pid_alive(pid) and time.time() < deadline:
            time.sleep(0.2)
        self.assertFalse(pid_alive(pid), "the reviewer process survived the deadline")
        self.assertEqual(out["receipt"]["process_group"], "none")
        self.assertIn("SPECWRIGHT_TEST_NO_JOB", out["receipt"]["process_group_reason"])

    def test_timeout_stops_grandchild(self):
        self.install("codex")
        self.stdout_file("codex", VERDICT_OK)
        self.set_settings("review:\n  timeout: 5s\n")
        kid_file, grand_file = self.tmp / "kid.pid", self.tmp / "grandchild.pid"
        for f in (kid_file, grand_file):
            self.addCleanup(lambda f=f: f.exists() and kill_pid(int(f.read_text(encoding="utf-8"))))
        self.extra_env.update({"FAKE_CODEX_DELAY": "60", "FAKE_CODEX_LINGER": "60", "FAKE_CODEX_LINGER_PID_FILE": str(kid_file),
                               "FAKE_CODEX_LINGER_GRANDCHILD_PID_FILE": str(grand_file)})
        out = self.design("codex", expect=3)
        self.assertEqual(out["status"], "timeout", out)
        pids = [int(f.read_text(encoding="utf-8")) for f in (kid_file, grand_file)]
        deadline = time.time() + 10
        while any(pid_alive(p) for p in pids) and time.time() < deadline:
            time.sleep(0.2)
        self.assertEqual([p for p in pids if pid_alive(p)], [], "a child or grandchild survived the deadline")


SPEC_TEXT = "### Requirement: X\n\nThe system SHALL do X.\n"
ARCHIVE_SUBJECT = f"chore({CHANGE}): archive change"
ARTIFACT_NAMES = ("proposal.md", "design.md", "tasks.md", "specs")


class ArtifactPathTests(Base):
    """A review after the archive commit names the archived artifacts (fix-m2-gaps, D3)."""

    def plan(self, d, files=None):
        self.commit(d, files or {f"openspec/changes/{CHANGE}/{n}": "x\n" for n in ("proposal.md", "design.md", "tasks.md")}
                    | {f"openspec/changes/{CHANGE}/specs/foo/spec.md": SPEC_TEXT}, f"docs({CHANGE}): plan")

    def archive(self, d, name=f"2026-10-14-{CHANGE}"):
        (d / "openspec" / "changes" / "archive").mkdir(parents=True, exist_ok=True)
        self.git(d, "mv", f"openspec/changes/{CHANGE}", f"openspec/changes/archive/{name}")
        self.commit(d, {"openspec/specs/foo/spec.md": SPEC_TEXT}, ARCHIVE_SUBJECT)

    def named(self, d, where):
        return [f"{d.as_posix()}/openspec/changes/{where}/{n}" for n in ARTIFACT_NAMES]

    def artifacts_section(self, prompt):
        text = prompt.replace("\\", "/")
        return text[text.index("Change artifacts"):text.index("## Changed files and diff")]

    def prompt_artifacts(self, store=False):
        self.install("claude")
        self.claude_result()
        self.preship("claude", store=store)
        return self.artifacts_section(self.runs("claude")[0]["stdin"])

    def preflight_artifacts(self, store=False):
        args = ["preflight", "--kind", "preship", "--change", CHANGE, "--base", "main", "--settings", self.settings]
        if store:
            args += ["--store", self.store, "--store-base", "main"]
        return [p.replace("\\", "/") for p in self.script(*args)["artifacts"]]

    def test_prompt_names_archived_artifacts_after_archive_commit(self):
        self.plan(self.code)
        self.archive(self.code)
        section = self.prompt_artifacts()
        for path in self.named(self.code, f"archive/2026-10-14-{CHANGE}"):
            self.assertIn(f"- {path}", section)
        self.assertNotIn(f"changes/{CHANGE}/", section)
        arch = self.code / "openspec" / "changes" / "archive" / f"2026-10-14-{CHANGE}"
        for n in ("proposal.md", "design.md", "tasks.md", "specs"):
            self.assertTrue((arch / n).exists())

    def test_prompt_names_archived_artifacts_store_backed(self):
        self.plan(self.store)
        self.archive(self.store)
        section = self.prompt_artifacts(store=True)
        for path in self.named(self.store, f"archive/2026-10-14-{CHANGE}"):
            self.assertIn(f"- {path}", section)
        self.assertNotIn(f"changes/{CHANGE}/", section)

    def test_preflight_lists_archived_artifacts(self):
        self.plan(self.code)
        self.archive(self.code)
        active = self.code / "openspec" / "changes" / CHANGE
        active.mkdir()
        (active / "proposal.md").write_text("Uncommitted active proposal\n", encoding="utf-8")
        self.assertEqual(self.preflight_artifacts(), self.named(self.code, f"archive/2026-10-14-{CHANGE}"))

    def test_preflight_lists_archived_artifacts_store_backed(self):
        self.plan(self.store)
        self.archive(self.store)
        active = self.store / "openspec" / "changes" / CHANGE
        active.mkdir()
        (active / "proposal.md").write_text("Uncommitted store proposal\n", encoding="utf-8")
        self.assertEqual(self.preflight_artifacts(store=True), self.named(self.store, f"archive/2026-10-14-{CHANGE}"))

    def test_archived_preship_disables_textconv(self):
        self.plan(self.store)
        self.archive(self.store)
        archived = f"archive/2026-10-14-{CHANGE}"
        expected_artifacts = self.named(self.store, archived)
        marker = self.tmp / "textconv-started"
        converter = self.put(
            "textconv.py",
            f"from pathlib import Path\nPath({str(marker)!r}).touch()\nprint('converted fixture text')\n",
        )
        command = f'"{Path(sys.executable).as_posix()}" "{converter.as_posix()}"'
        repos = (
            (self.code, "code repository", "mathutil.py"),
            (self.store, "planning store", f"openspec/changes/{archived}/proposal.md"),
        )
        patches = []
        heads = []
        for repo, _, path in repos:
            self.commit(repo, {
                ".gitattributes": f"{path} diff=fixture\npayload.bin diff=fixture\n",
                "payload.bin": "\0binary fixture\n",
            }, "test: add textconv inputs")
            self.git(repo, "config", "diff.fixture.textconv", command)
            patches.append(subprocess.check_output(
                ["git", "diff", "--no-color", "--no-ext-diff", "--no-textconv", "main...HEAD"],
                cwd=repo, env=self.env(),
            ))
            heads.append(self.git(repo, "rev-parse", "HEAD"))

        with self.subTest(phase="preflight"):
            trace = self.tmp / "preflight-git.jsonl"
            self.extra_env["GIT_TRACE2_EVENT"] = str(trace)
            result = self.script(
                "preflight", "--kind", "preship", "--change", CHANGE,
                "--base", "main", "--settings", self.settings, "--store", self.store, "--store-base", "main",
            )
            self.assertFalse(marker.exists(), "preflight started the Git text converter")
            self.assertEqual(result["diff_bytes"], sum(map(len, patches)))
            self.assertEqual(result["artifacts"], expected_artifacts)
            self.assert_guarded_path_reads(trace, [("archive", heads[1])])

        with self.subTest(phase="review"):
            marker.unlink(missing_ok=True)
            trace = self.tmp / "review-git.jsonl"
            self.extra_env["GIT_TRACE2_EVENT"] = str(trace)
            artifacts = self.prompt_artifacts(store=True)
            self.assertFalse(marker.exists(), "review started the Git text converter")
            self.assertEqual([line[2:] for line in artifacts.splitlines() if line.startswith("- ")],
                             expected_artifacts)
            prompt = self.runs("claude")[0]["stdin"]
            for (_, label, path), patch in zip(repos, patches):
                paths = prompt.split(f"### Changed files of the {label}\n", 1)[1].split("\n\n", 1)[0].splitlines()
                self.assertIn(f"- {path}", paths)
                self.assertIn("- payload.bin", paths)
                self.assertIn(b"Binary files /dev/null and b/payload.bin differ", patch)
                self.assertIn(f"### Diff of the {label}\n{patch.decode('utf-8')}", prompt)
            self.assert_guarded_path_reads(trace, [("archive", heads[1]), *(("changed", head) for head in heads)])

    def assert_guarded_path_reads(self, trace, expected):
        # A name-only diff can skip converters even without the explicit guards.
        reads = []
        for line in trace.read_text(encoding="utf-8").splitlines():
            event = json.loads(line)
            args = event.get("argv", [])
            if event["event"] != "start" or args[1:2] != ["diff"] or "--name-only" not in args:
                continue
            self.assertIn("--no-ext-diff", args)
            self.assertIn("--no-textconv", args)
            if args[-2:] == ["--", "openspec/changes/archive/"]:
                reads.append(("archive", args[-3].split("...", 1)[1]))
            else:
                reads.append(("changed", args[-1].split("...", 1)[1]))
        self.assertCountEqual(reads, expected)

    def test_preflight_lists_active_artifacts(self):
        self.plan(self.code)
        self.assertEqual(self.preflight_artifacts(), self.named(self.code, CHANGE))
        self.assertIn(f"- {self.named(self.code, CHANGE)[0]}", self.prompt_artifacts())

    def test_archived_artifacts_from_the_reviewed_range_only(self):
        self.git(self.code, "checkout", "-q", "main")
        self.commit(self.code, {f"openspec/changes/archive/2026-09-01-{CHANGE}/proposal.md": "old\n"}, "chore: old archive")
        self.git(self.code, "checkout", "-q", "feat/demo")
        self.git(self.code, "merge", "-q", "--no-edit", "main")
        self.plan(self.code)
        self.archive(self.code)
        got = self.preflight_artifacts()
        self.assertEqual(got, self.named(self.code, f"archive/2026-10-14-{CHANGE}"))
        self.assertFalse([p for p in got if "2026-09-01" in p])

    def test_no_artifacts_falls_back_to_active_paths(self):
        self.commit(self.code, {"openspec/changes/archive/2026-10-14-other-change/proposal.md": "o\n"}, "chore: other archive")
        got = self.preflight_artifacts()
        self.assertEqual(got, self.named(self.code, CHANGE))
        self.assertNotIn("other-change", self.prompt_artifacts())


class RecordGateTests(Base):
    """record, waive, gate, archive-only and rounds (add-preship-review, group 4)."""

    def setUp(self):
        super().setUp()
        for d in (self.code, self.store):
            self.plan(d)

    def plan(self, d):
        self.commit(d, {f"openspec/changes/{CHANGE}/proposal.md": "# proposal\n",
                        f"openspec/changes/{CHANGE}/specs/foo/spec.md": SPEC_TEXT}, f"docs({CHANGE}): plan")

    def archive(self, d, dated=True, extra=None, subject=ARCHIVE_SUBJECT):
        name = f"2026-10-12-{CHANGE}" if dated else CHANGE
        (d / "openspec" / "changes" / "archive").mkdir(parents=True, exist_ok=True)
        self.git(d, "mv", f"openspec/changes/{CHANGE}", f"openspec/changes/archive/{name}")
        files = {"openspec/specs/foo/spec.md": SPEC_TEXT, **(extra or {})}
        self.commit(d, files, subject)

    def head(self, d, rev="HEAD"):
        return self.git(d, "rev-parse", rev)

    def findings_file(self, findings=VALID, name="subagent-findings.json"):
        return self.put(name, json.dumps(findings))

    def preflight_file(self, store=False, name="preflight.json"):
        args = ["preflight", "--kind", "preship", "--change", CHANGE, "--base", "main", "--settings", self.settings]
        if store:
            args += ["--store", self.store, "--store-base", "main"]
        out = self.script(*args)
        out.pop("_rc")
        return self.put(name, json.dumps(out))

    def record(self, findings=VALID, store=False, expect=0, kind="preship", route="subagent", preflight=True, extra=()):
        args = ["record", "--kind", kind, "--change", CHANGE, "--result", self.findings_file(findings), "--route", route,
                "--settings", self.settings, *extra]
        if store:
            args += ["--store", self.store]
        if preflight is True and kind == "preship":
            preflight = self.preflight_file(store)
        if preflight and kind == "preship":
            args += ["--preflight", preflight]
        return self.script(*args, expect=expect)

    def gate(self, store=False, expect=0):
        args = ["gate", "--change", CHANGE, "--settings", self.settings]
        if store:
            args += ["--store", self.store]
        return self.script(*args, expect=expect)

    def test_waive_after_archive_commit_repo_local(self):
        self.record()
        self.archive(self.code)
        self.assertEqual(self.gate()["status"], "blocked")
        out = self.waive()
        self.assertTrue(out["ok"])
        self.assertEqual(self.gate()["status"], "pass")

    def test_waive_after_archive_commit_store_backed(self):
        self.record(store=True)
        self.archive(self.store)
        self.waive(store=True)
        self.assertEqual(self.gate(store=True)["status"], "pass")

    def test_waive_after_non_archive_commit_is_no_record(self):
        self.record()
        self.commit(self.code, {"extra.py": "x = 1\n"}, f"feat({CHANGE}): extra")
        self.assertEqual(self.waive(expect=1)["error"], "no_record")

    def waive(self, finding="F1", reason="accepted risk", store=False, expect=0):
        args = ["waive", "--change", CHANGE, "--finding", finding, "--reason", reason, "--settings", self.settings]
        if store:
            args += ["--store", self.store]
        return self.script(*args, expect=expect)

    def archive_only(self, base, head, d=None, expect=0, **kw):
        args = ["archive-only", "--base", base, "--head", head, "--change", CHANGE]
        if d is not None:
            args += ["--dir", d]
        for k, v in kw.items():
            args += [f"--{k}", v]
        return self.script(*args, expect=expect)

    def record_files(self):
        return sorted(self.state_dir.rglob("*.json")) if self.state_dir.exists() else []

    # ---- record ----------------------------------------------------------------------------------------
    def test_store_backed_record_names_both_heads(self):
        code_head, store_head = self.head(self.code), self.head(self.store)
        out = self.record(store=True)
        rec_path = self.state_dir / "reviews" / self.repo_key() / CHANGE / f"{code_head}+{store_head}.json"
        self.assertTrue(rec_path.is_file(), out)
        rec = json.loads(rec_path.read_text(encoding="utf-8"))
        self.assertEqual(rec["heads"], {"code": code_head, "store": store_head})
        self.assertEqual((rec["kind"], rec["change"], rec["route"], rec["waivers"], rec["findings"]),
                         ("preship", CHANGE, "subagent", [], VALID))
        for k in ("base", "receipt", "at"):
            self.assertIn(k, rec)
        self.assertNotIn("outcome", rec)

    def test_record_preship_repo_local_keyed_by_code_head(self):
        out = self.record()
        self.assertEqual(Path(out["record"]).name, f"{self.head(self.code)}.json")

    def test_record_preship_invalid_exit_3_no_record(self):
        out = self.record({"summary": "x"}, expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertEqual(self.record_files(), [])

    def test_missing_native_report_is_not_published(self):
        absent = self.tmp / "missing-result.md"
        published = self.put("published-review.md", VERDICT_OK)
        out = self.record_out(absent, published, expect=2)
        self.assertIn("does not exist", out["message"])
        self.assertEqual(published.read_text(encoding="utf-8"), VERDICT_OK)
        previous = {"summary": "Earlier pass", "findings": []}
        old_record = Path(self.record(previous)["record"])
        stale = self.tmp / "subagent-findings.json"
        self.commit(self.code, {"extra.py": "x = 1\n"}, f"feat({CHANGE}): new diff")
        fresh = self.tmp / "current-findings.json"
        out = self.script("record", "--kind", "preship", "--change", CHANGE, "--result", fresh,
                          "--route", "subagent", "--settings", self.settings, "--preflight", self.preflight_file(),
                          expect=2)
        self.assertIn("does not exist", out["message"])
        self.assertEqual(self.gate()["status"], "missing")
        self.assertEqual(json.loads(stale.read_text(encoding="utf-8")), previous)
        self.assertEqual(self.record_files(), [old_record])

    def test_record_preship_prose_exit_3_no_record(self):
        p = self.put("prose.json", "no issues found\n")
        out = self.script("record", "--kind", "preship", "--change", CHANGE, "--result", p, "--route", "subagent",
                          "--settings", self.settings, "--preflight", self.preflight_file(), expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertEqual(self.record_files(), [])

    def test_record_preship_fenced_example_cannot_replace_blocked_record(self):
        previous = Path(self.record()["record"])
        before = previous.read_bytes()
        example = json.dumps({"summary": "Example only", "findings": []})
        report = self.put("fenced-example.json", f"Example:\n```json\n{example}\n```\nReview failed.\n")
        out = self.script("record", "--kind", "preship", "--change", CHANGE, "--result", report,
                          "--route", "subagent", "--settings", self.settings, "--preflight", self.preflight_file(),
                          expect=3)
        self.assertEqual((out["status"], out["error"]), ("invalid", "invalid_output"))
        self.assertEqual(previous.read_bytes(), before)
        self.assertEqual(self.gate()["status"], "blocked")

    def test_record_design_valid_writes_no_record(self):
        review = self.put("review.md", VERDICT_OK)
        out = self.script("record", "--kind", "design", "--change", CHANGE, "--result", review, "--route", "subagent",
                          "--settings", self.settings)
        self.assertTrue(out["ok"])
        self.assertEqual(self.record_files(), [])

    def test_record_design_subagent_returns_receipt(self):
        review = self.put("review.md", VERDICT_OK)
        sel = {"route": "subagent", "skipped": [{"route": "codex", "reason": "not installed"}]}
        out = self.script("record", "--kind", "design", "--change", CHANGE, "--result", review, "--route", "subagent",
                          "--settings", self.settings, "--selection", self.put("selection.json", json.dumps(sel)))
        self.assertEqual(out["receipt"]["route"], "subagent")
        self.assertEqual(out["receipt"]["skipped"], sel["skipped"])
        self.assertEqual(out["receipt"]["actual_model"], "unknown")

    def test_record_design_two_verdicts_invalid(self):
        review = self.put("review.md", "VERDICT: APPROVE\nVERDICT: REVISE\nCHANGES_APPLIED: n/a\n")
        out = self.script("record", "--kind", "design", "--change", CHANGE, "--result", review, "--route", "subagent",
                          "--settings", self.settings, expect=3)
        self.assertEqual(out["status"], "invalid")

    def scratch(self):
        out = self.script("record", "--kind", "design", "--change", CHANGE, "--scratch", "--settings", self.settings)
        return out, Path(out["scratch"])

    def record_out(self, scratch, review, expect=0):
        return self.script("record", "--kind", "design", "--change", CHANGE, "--result", scratch, "--out", review,
                           "--route", "subagent", "--settings", self.settings, expect=expect)

    def test_record_scratch_prints_fresh_path_under_state_dir(self):
        out, first = self.scratch()
        _out, second = self.scratch()
        self.assertNotEqual(first, second)
        for p in (first, second):
            self.assertEqual(p.parent.resolve(), (self.state_dir / "design" / CHANGE).resolve())
            self.assertEqual(p.suffix, ".md")
            self.assertFalse(p.exists())
        self.assertTrue(out["ok"])

    def test_record_out_valid_writes_review_removes_scratch(self):
        _out, scratch = self.scratch()
        text = "# Review\n\nVERDICT: REVISE\nCHANGES_APPLIED: n/a\n"
        scratch.write_text(text, encoding="utf-8", newline="\n")
        review = self.tmp / "review.md"
        review.write_bytes(b"older review\n")
        out = self.record_out(scratch, review)
        self.assertEqual((out["status"], out["route"]), ("ok", "subagent"))
        self.assertEqual(review.read_text(encoding="utf-8"), text)
        self.assertFalse(scratch.exists())
        self.assertEqual(list(self.tmp.glob("review.md.*")), [])

    def test_record_out_refused_keeps_review_and_scratch(self):
        _out, scratch = self.scratch()
        scratch.write_text("# Review\n\nVERDICT: BLOCKED\nCHANGES_APPLIED: n/a\n", encoding="utf-8", newline="\n")
        review = self.tmp / "review.md"
        review.write_bytes(b"# Earlier review\n\nVERDICT: APPROVE\nCHANGES_APPLIED: n/a\n")
        before = review.read_bytes()
        out = self.record_out(scratch, review, expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertIn("BLOCKED", out["message"])
        self.assertEqual(review.read_bytes(), before)
        self.assertTrue(scratch.is_file())
        self.assertEqual(Path(out["scratch"]).resolve(), scratch.resolve())
        missing = self.tmp / "none-yet.md"
        self.record_out(scratch, missing, expect=3)
        self.assertFalse(missing.exists())

    def test_record_out_same_file_keeps_review(self):
        # --result and --out naming one file: the validated review is written and not then deleted as the scratch file
        review = self.put("review.md", "# Review\n\nVERDICT: APPROVE\nCHANGES_APPLIED: n/a\n")
        before = review.read_bytes()
        out = self.record_out(review, f"{self.tmp.as_posix()}/./review.md")  # another spelling of the same file
        self.assertEqual(out["status"], "ok")
        self.assertTrue(review.is_file())
        self.assertEqual(review.read_bytes(), before)

    def test_record_without_out_still_validates_in_place(self):
        review = self.put("review.md", "# Review\n\nVERDICT: APPROVE\nCHANGES_APPLIED: n/a\n")
        out = self.script("record", "--kind", "design", "--change", CHANGE, "--result", review, "--route", "subagent",
                          "--settings", self.settings)
        self.assertEqual(out["status"], "ok")
        self.assertTrue(review.is_file())

    def test_record_preship_requires_preflight(self):
        out = self.record(preflight=False, expect=2)
        self.assertIn("preflight", out["message"])
        self.assertEqual(self.record_files(), [])

    def test_record_preship_rejects_missing_or_mismatched_bases(self):
        preflight = json.loads(self.preflight_file(store=True).read_text(encoding="utf-8"))
        heads_only = {"heads": preflight["heads"]}
        wrong_keys = {**heads_only, "bases": {"code": preflight["bases"]["code"],
                                             "other": preflight["bases"]["store"]}}
        for name, payload in (("old preflight", heads_only), ("mismatched repositories", wrong_keys)):
            with self.subTest(name=name):
                path = self.put("invalid-preflight.json", json.dumps(payload))
                out = self.record(store=True, preflight=path, expect=2)
                self.assertIn("missing heads or bases", out["message"])
                self.assertEqual(self.record_files(), [])

    def test_record_heads_moved_since_preflight(self):
        pre = self.preflight_file()
        self.commit(self.code, {"extra.py": "x = 1\n"}, f"feat({CHANGE}): extra")
        out = self.record(preflight=pre, expect=3)
        self.assertEqual((out["status"], out["error"]), ("invalid", "heads_moved"))
        self.assertEqual(self.record_files(), [])

    def test_record_store_head_moved_since_preflight(self):
        pre = self.preflight_file(store=True)
        self.commit(self.store, {"plan.md": "# plan 3\n"}, f"docs({CHANGE}): more")
        self.assertEqual(self.record(store=True, preflight=pre, expect=3)["error"], "heads_moved")

    def test_record_keyed_by_preflight_heads(self):
        pre = self.preflight_file(store=True)
        heads = json.loads(Path(pre).read_text(encoding="utf-8"))["heads"]
        out = self.record(store=True, preflight=pre)
        self.assertEqual(Path(out["record"]).name, f"{heads['code']}+{heads['store']}.json")
        rec = json.loads(Path(out["record"]).read_text(encoding="utf-8"))
        self.assertEqual(rec["heads"], heads)

    def test_record_selection_keeps_skipped(self):
        sel = {"route": "subagent", "skipped": [{"route": "codex", "reason": "not installed"}]}
        out = self.record(extra=("--selection", self.put("selection.json", json.dumps(sel))))
        self.assertEqual(out["receipt"]["skipped"], sel["skipped"])

    def test_record_duplicate_finding_id_invalid(self):
        dup = {"summary": "x", "findings": [FINDING, {**FINDING, "title": "again"}]}
        out = self.record(dup, expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertIn("duplicate finding id F1", out["message"])
        self.assertEqual(self.record_files(), [])

    # ---- gate ------------------------------------------------------------------------------------------
    def test_gate_missing_without_record(self):
        out = self.gate()
        self.assertEqual((out["status"], out["reviewed_heads"]), ("missing", None))
        self.assertEqual(out["heads"], {"code": self.head(self.code)})

    def test_gate_pass_with_only_p2_p3(self):
        self.record({"summary": "ok", "findings": [MINOR, {**MINOR, "id": "F3", "priority": "P3"}]})
        out = self.gate()
        self.assertEqual((out["status"], out["open"]), ("pass", []))
        self.assertEqual(out["reviewed_heads"], out["heads"])

    def test_gate_blocked_with_p1(self):
        self.record()
        out = self.gate()
        self.assertEqual(out["status"], "blocked")
        self.assertEqual([f["id"] for f in out["open"]], ["F1"])

    def test_gate_missing_after_new_commit(self):
        self.record()
        self.commit(self.code, {"mathutil.py": "def clamp(v, lo, hi):\n    return v\n"}, f"fix({CHANGE}): clamp")
        self.assertEqual(self.gate()["status"], "missing")

    def test_waive_turns_blocked_into_pass(self):
        self.record()
        out = self.waive("F1", "accepted: clamp is a stub")
        self.assertTrue(out["ok"])
        gate = self.gate()
        self.assertEqual((gate["status"], gate["open"]), ("pass", []))
        rec = json.loads(Path(self.record_files()[0]).read_text(encoding="utf-8"))
        self.assertEqual(len(rec["waivers"]), 1)
        self.assertEqual((rec["waivers"][0]["id"], rec["waivers"][0]["reason"]), ("F1", "accepted: clamp is a stub"))
        self.assertIn("at", rec["waivers"][0])
        self.assertEqual(list(Path(self.record_files()[0]).parent.glob("*.tmp")), [])

    def test_waive_unknown_finding_exit_1(self):
        self.record()
        out = self.waive("F99", expect=1)
        self.assertIn("F99", out["message"])
        self.assertEqual(self.gate()["status"], "blocked")

    def test_waive_without_record_exit_1(self):
        out = self.waive(expect=1)
        self.assertEqual(out["error"], "no_record")

    def test_waive_store_backed_targets_both_heads_record(self):
        self.record(store=True)
        self.waive(store=True)
        self.assertEqual(self.gate(store=True)["status"], "pass")

    def test_gate_store_backed_missing_when_store_moves(self):
        self.record(store=True)
        self.commit(self.store, {"plan.md": "# plan 2\n"}, f"docs({CHANGE}): more")
        self.assertEqual(self.gate(store=True)["status"], "missing")

    def test_gate_missing_after_non_archive_commit(self):
        self.record({"summary": "ok", "findings": []})
        self.commit(self.code, {"extra.py": "x = 1\n"}, f"feat({CHANGE}): extra")
        self.assertEqual(self.gate()["status"], "missing")

    def test_gate_accepts_archive_commit_repo_local(self):
        reviewed = self.head(self.code)
        self.record({"summary": "ok", "findings": []})
        self.archive(self.code)
        out = self.gate()
        self.assertEqual(out["status"], "pass")
        self.assertEqual(out["reviewed_heads"], {"code": reviewed})
        self.assertEqual(out["heads"], {"code": self.head(self.code)})

    def test_gate_accepts_legacy_archive_with_identity_trailer(self):
        reviewed = self.head(self.code)
        self.record({"summary": "ok", "findings": []})
        self.archive(self.code, subject=ARCHIVE_SUBJECT + "\n\nCo-authored-by: A <a@example.com>")
        self.assertTrue(self.archive_only(reviewed, self.head(self.code))["archive_only"])
        out = self.gate()
        self.assertEqual(out["status"], "pass")
        self.assertEqual(out["reviewed_heads"], {"code": reviewed})

    def test_archive_only_rejects_missing_archive_trailer(self):
        base = self.head(self.code)
        # A record for the prior head only: when archive-only rejects the
        # commit, the gate must not carry that record over to the new head.
        self.record({"summary": "ok", "findings": []})
        self.archive(self.code)
        for marker in ("Specwright-Change", "Specwright-Merge"):
            with self.subTest(marker=marker):
                self.git(self.code, "commit", "--amend", "-qm", f"{ARCHIVE_SUBJECT}\n\n{marker}: {CHANGE}")
                out = self.archive_only(base, self.head(self.code))
                self.assertFalse(out["archive_only"], out)
                self.assertIn(f"Specwright-Archive: {CHANGE}", out["reason"])
                self.assertEqual(self.gate()["status"], "missing")

    def test_gate_accepts_archive_trailer(self):
        reviewed = self.head(self.code)
        self.record({"summary": "ok", "findings": []})
        self.archive(self.code, subject=f"APP-42 Close change\n\nSpecwright-Archive: {CHANGE}")
        out = self.gate()
        self.assertEqual(out["status"], "pass")
        self.assertEqual(out["reviewed_heads"], {"code": reviewed})

    def test_archive_trailer_does_not_bypass_path_checks(self):
        base = self.head(self.code)
        self.archive(self.code, subject=f"APP-42 Close change\n\nSpecwright-Archive: {CHANGE}",
                     extra={"src.py": "x = 1\n"})
        out = self.archive_only(base, self.head(self.code))
        self.assertFalse(out["archive_only"])
        self.assertIn("src.py", out["reason"])

    def test_wrong_archive_trailer_overrides_legacy_subject(self):
        base = self.head(self.code)
        self.archive(self.code, subject=ARCHIVE_SUBJECT + "\n\nSpecwright-Archive: other-change")
        self.assertFalse(self.archive_only(base, self.head(self.code))["archive_only"])

    def test_gate_archive_commit_still_blocked_when_record_blocked(self):
        self.record()
        self.archive(self.code)
        self.assertEqual(self.gate()["status"], "blocked")

    def test_gate_archive_plus_other_commit_is_missing(self):
        self.record({"summary": "ok", "findings": []})
        self.archive(self.code)
        self.commit(self.code, {"extra.py": "x = 1\n"}, f"feat({CHANGE}): extra")
        self.assertEqual(self.gate()["status"], "missing")

    def test_gate_archive_commit_touching_other_files_is_missing(self):
        self.record({"summary": "ok", "findings": []})
        self.archive(self.code, extra={"src.py": "x = 1\n"})
        self.assertEqual(self.gate()["status"], "missing")

    def test_gate_accepts_store_archive_commit(self):
        code_head, reviewed_store = self.head(self.code), self.head(self.store)
        self.record({"summary": "ok", "findings": []}, store=True)
        self.archive(self.store)
        out = self.gate(store=True)
        self.assertEqual(out["status"], "pass")
        self.assertEqual(out["reviewed_heads"], {"code": code_head, "store": reviewed_store})
        self.assertEqual(out["heads"], {"code": code_head, "store": self.head(self.store)})

    def test_gate_store_archive_does_not_cover_code_moving(self):
        self.record({"summary": "ok", "findings": []}, store=True)
        self.archive(self.store)
        self.commit(self.code, {"extra.py": "x = 1\n"}, f"feat({CHANGE}): extra")
        self.assertEqual(self.gate(store=True)["status"], "missing")

    # ---- archive-only ----------------------------------------------------------------------------------
    def test_archive_only_true_for_archive_commit(self):
        base = self.head(self.code)
        self.archive(self.code)
        out = self.archive_only(base, self.head(self.code))
        self.assertEqual(out["archive_only"], True)
        self.assertIn("reason", out)

    def test_archive_only_true_undated_archive_name(self):
        base = self.head(self.code)
        self.archive(self.code, dated=False)
        self.assertTrue(self.archive_only(base, self.head(self.code))["archive_only"])

    def test_archive_only_false_outside_paths(self):
        base = self.head(self.code)
        self.archive(self.code, extra={"README.md": "edit\n"})
        out = self.archive_only(base, self.head(self.code))
        self.assertEqual(out["archive_only"], False)
        self.assertIn("README.md", out["reason"])

    def test_archive_only_false_spec_of_other_capability(self):
        base = self.head(self.code)
        self.archive(self.code, extra={"openspec/specs/other/spec.md": SPEC_TEXT})
        self.assertFalse(self.archive_only(base, self.head(self.code))["archive_only"])

    def test_archive_only_false_two_commits(self):
        base = self.head(self.code)
        self.commit(self.code, {"extra.py": "x = 1\n"}, f"feat({CHANGE}): extra")
        self.archive(self.code)
        out = self.archive_only(base, self.head(self.code))
        self.assertEqual(out["archive_only"], False)
        self.assertRegex(out["reason"], "commit")

    def test_archive_only_false_wrong_subject(self):
        base = self.head(self.code)
        self.archive(self.code, subject=f"chore({CHANGE}): tidy up")
        self.assertFalse(self.archive_only(base, self.head(self.code))["archive_only"])

    def test_archive_only_false_other_change_name_in_subject(self):
        base = self.head(self.code)
        self.archive(self.code, subject="chore(other-change): archive change")
        self.assertFalse(self.archive_only(base, self.head(self.code))["archive_only"])

    def test_archive_only_custom_prefix(self):
        self.git(self.code, "mv", "openspec", "plans")
        # Installation metadata stays at the code project's fixed location,
        # independently of where the tracked planning artifacts live.
        (self.code / "openspec").mkdir()
        shutil.move(str(self.code / "plans" / ".specwright"),
                    str(self.code / "openspec" / ".specwright"))
        self.git(self.code, "commit", "-q", "-m", "chore: move planning root")
        base = self.head(self.code)
        (self.code / "plans" / "changes" / "archive").mkdir(parents=True, exist_ok=True)
        self.git(self.code, "mv", f"plans/changes/{CHANGE}", f"plans/changes/archive/{CHANGE}")
        self.commit(self.code, {"plans/specs/foo/spec.md": SPEC_TEXT}, ARCHIVE_SUBJECT)
        self.assertFalse(self.archive_only(base, self.head(self.code))["archive_only"])
        self.assertTrue(self.archive_only(base, self.head(self.code), prefix="plans")["archive_only"])

    def test_archive_only_in_store_dir(self):
        base = self.head(self.store)
        self.archive(self.store)
        out = self.archive_only(base, self.head(self.store), d=self.store)
        self.assertEqual(out["archive_only"], True)
        # the same shas mean nothing in the code repo: a git error stops (exit 1), never a false positive
        out = self.script("archive-only", "--base", base, "--head", self.head(self.store), "--change", CHANGE, expect=1)
        self.assertEqual(out["ok"], False)
        self.assertEqual(out["error"], "git_error")

    # ---- rounds ----------------------------------------------------------------------------------------
    def round_commit(self, d, n, name):
        self.commit(d, {name: f"{n}\n"}, f"fix({CHANGE}): address pre-ship review\n\nPreship-Round: {n}")

    def rounds(self, store=False):
        args = ["rounds", "--change", CHANGE, "--settings", self.settings]
        if store:
            args += ["--store", self.store]
        return self.script(*args)

    def test_rounds_zero_without_trailers(self):
        self.assertEqual(self.rounds()["rounds"], 0)

    def test_rounds_reads_preship_round_trailers(self):
        self.round_commit(self.code, 1, "a.txt")
        self.round_commit(self.code, 2, "b.txt")
        self.assertEqual(self.rounds()["rounds"], 2)

    def test_rounds_takes_highest_across_both_repos(self):
        self.round_commit(self.code, 1, "a.txt")
        self.round_commit(self.store, 2, "b.txt")
        self.assertEqual(self.rounds(store=True)["rounds"], 2)
        self.assertEqual(self.rounds()["rounds"], 1)

    def test_rounds_groups_spec_and_code_commits(self):
        self.round_commit(self.code, 1, "code-fix.txt")
        self.commit(self.store, {"wording.txt": "clarified\n"},
                    f"fix({CHANGE}): amend specs\n\nAmendment: clarification\nPreship-Round: 1")
        self.assertEqual(self.rounds(store=True)["rounds"], 1)

    def test_rounds_without_records_from_git(self):
        self.round_commit(self.code, 1, "a.txt")
        self.round_commit(self.code, 2, "b.txt")
        self.record()
        shutil.rmtree(self.state_dir)  # a new session or machine: no records
        self.assertEqual(self.rounds()["rounds"], 2)

    def test_rounds_ignores_commits_on_main(self):
        self.git(self.code, "checkout", "-q", "main")
        self.round_commit(self.code, 5, "m.txt")
        self.git(self.code, "checkout", "-q", "feat/demo")
        self.git(self.code, "merge", "-q", "--no-edit", "main")
        self.assertEqual(self.rounds()["rounds"], 0)

    def test_rounds_ignores_feedback_trailer(self):
        self.commit(self.code, {"f.txt": "1\n"}, f"fix({CHANGE}): address review feedback\n\nFeedback-Round: 3")
        self.assertEqual(self.rounds()["rounds"], 0)


def units(argv):
    """UTF-16 units of the Windows command line for [argv] (CreateProcessW rules), without the terminating NUL."""
    return len(subprocess.list2cmdline(list(argv)))


@unittest.skipUnless(os.name == "nt", "platform: the Windows command-line limit")
class WindowsLineTests(Base):
    """fix-sw-port-gaps D5 / C1: a started Windows line holds at most 32,766 units (CreateProcessW takes 32,767 with its NUL),
    and the helper's own line is checked before the helper starts."""

    def setUp(self):
        super().setUp()
        self.sw = swcall.argv([])[0]

    def reviewer_exe(self, name):
        return str(self.bin / f"{name}.exe")

    def calibrate_model(self, route, target):
        """A model name that makes the resolved [route] line exactly [target] units."""
        self.install(route)
        self.claude_result()
        self.set_settings(f"review:\n  models:\n    {route}: \"mm\"\n")
        self.preship(route)
        argv = self.runs(route)[0]["argv"]
        base = units([self.reviewer_exe(route), *argv])
        self.assertEqual(argv[argv.index("--model") + 1], "mm")
        model = "m" * (2 + target - base)
        self.assertEqual(units([self.reviewer_exe(route), *[model if a == "mm" else a for a in argv]]), target)
        (self.tmp / f"{route}.log").unlink()
        return model

    def test_reviewer_line_over_the_limit_behind_the_helper(self):
        # the resolved line fits (32,766 units), the helper's own line does not
        model = self.calibrate_model("claude", 32766)
        self.set_settings(f"review:\n  models:\n    claude: \"{model}\"\n")
        out = self.preship("claude", expect=3)
        self.assertEqual(out["error"], "reviewer_failed")
        self.assertEqual(out["exit_code"], 127)
        self.assertEqual(out["receipt"]["route"], "claude")
        self.assertEqual(self.runs("claude"), [])

    def test_reviewer_line_of_32767_units(self):
        model = self.calibrate_model("claude", 32767)
        self.set_settings(f"review:\n  models:\n    claude: \"{model}\"\n")
        out = self.preship("claude", expect=3)
        self.assertEqual(out["error"], "reviewer_failed")
        self.assertEqual(out["exit_code"], 127)
        self.assertEqual(self.runs("claude"), [], "neither the invocation nor its helper starts")

    def test_nul_in_reviewer_argument_is_not_utf8(self):
        self.install("claude")
        self.claude_result()
        self.set_settings('review:\n  models:\n    claude: "a\\0b"\n')
        out = self.preship("claude", expect=1)
        self.assertEqual(out["error"], "not_utf8")
        self.assertEqual(self.runs("claude"), [])

    # ---- the review's own Git reads -------------------------------------------------------------------------------
    def git_exe(self):
        path = shutil.which("git", path=self.env()["PATH"])
        if path is None or not path.lower().endswith(".exe"):
            self.skipTest("needs a native git.exe")
        return path

    def run_with_base(self, base, expect):
        # The long name comes from the settings file (`main_branch`), which sw reads: sw's own command line, built by the
        # test, stays short, and only the Git line sw builds is long. `rounds` resolves that name with `git show-ref`.
        self.set_settings(f'main_branch: "{base}"\n')
        return self.script("rounds", "--change", CHANGE, "--settings", self.settings, expect=expect)

    def base_for(self, ref_prefix, target, extra=()):
        """A base name that makes `git show-ref --verify --quiet <ref_prefix><base>` exactly [target] units."""
        git = self.git_exe()
        tail = ["show-ref", "--verify", "--quiet"]
        base = units([git, *tail, ref_prefix + "b"])
        name = "b" * (1 + target - base)
        self.assertEqual(units([git, *tail, ref_prefix + name]), target)
        return name, git

    def test_remote_base_probe_behind_the_helper_is_no_base(self):
        self.install("claude")
        self.claude_result()
        git = self.git_exe()
        tail = ["show-ref", "--verify", "--quiet"]
        # the local probe fits through the helper exactly; the remote one is nine units longer and fits only on its own
        prefix = units([self.sw, "__exec", "--", git, *tail, "refs/heads/b"]) - units([git, *tail, "refs/heads/b"])
        local = 32766 - prefix
        name = "b" * (1 + local - units([git, *tail, "refs/heads/b"]))
        self.assertEqual(units([self.sw, "__exec", "--", git, *tail, "refs/heads/" + name]), 32766)
        self.assertLessEqual(units([git, *tail, "refs/remotes/origin/" + name]), 32766)
        out = self.run_with_base(name, expect=1)
        self.assertEqual(out["error"], "no_base")

    def test_git_read_over_the_limit_is_not_utf8(self):
        self.install("claude")
        self.claude_result()
        name, _ = self.base_for("refs/heads/", 32768)
        out = self.run_with_base(name, expect=1)
        self.assertEqual(out["error"], "not_utf8")

    def test_git_read_of_32767_units_is_a_failed_start(self):
        self.install("claude")
        self.claude_result()
        # the remote probe line is 32,767 units; the local one is nine shorter but too long behind the helper, so both
        # probes are failed starts and the base is not found
        name, _ = self.base_for("refs/remotes/origin/", 32767)
        out = self.run_with_base(name, expect=1)
        self.assertEqual(out["error"], "no_base")

    def test_git_cmd_raw_line_over_the_limit_is_not_a_repo(self):
        # `git` resolves to a short git.cmd whose raw `cmd.exe /d /s /c "..."` line is over the limit: COMSPEC names no
        # file, so the interpreter is under SYSTEMROOT, and a long one makes only the raw line too long. The read is a
        # failed start, as before, so the first `git rev-parse` ends as `not-a-repo`.
        self.install("claude")
        self.claude_result()
        shims = self.tmp / "shims"
        shims.mkdir()
        (shims / "git.cmd").write_text("@echo off\r\n", encoding="utf-8", newline="")
        base = self.env()["PATH"]
        self.extra_env.update({"PATH": str(shims) + os.pathsep + base, "PATHEXT": ".COM;.EXE;.BAT;.CMD",
                               "COMSPEC": str(self.tmp / "no-such-cmd.exe"), "SYSTEMROOT": "C:\\" + "r" * 32698})
        out = self.preship("claude", expect=1)
        self.assertEqual(out["error"], "not-a-repo")

    # ---- route probes ---------------------------------------------------------------------------------------------
    def test_unsafe_character_in_a_batch_probe_stays_internal_error(self):
        # `provider/a%b` reaches `omp models find a%b`: omp.cmd refuses `%` as an unsafe batch argument, which is an
        # internal_error, and the next route is never probed
        self.install("codex")
        (self.bin / "omp.cmd").write_text("@echo off\r\nif \"%~1\"==\"--version\" echo omp/99.0.0\r\n", encoding="utf-8", newline="")
        self.set_settings("review:\n  order: [omp, codex]\n  models:\n    omp: \"provider/a%b\"\n")
        out = self.select("claude", expect=1)
        self.assertEqual(out["error"], "internal_error")
        self.assertEqual(self.calls("codex"), [])


class AgyRouteTests(Base):
    EXPECTED_DENY = [
        "write_file(*)",
        "command(*)",
        "read_url(*)",
        "execute_url(*)",
        "download_url(*)",
        "mcp(*)",
    ]
    EXECUTABLE_KEY = "review.routes.agy.executable"

    def setUp(self):
        super().setUp()
        self.install("agy")
        self.agy = self.bin / ("agy.exe" if os.name == "nt" else "agy")
        self.approve_agy(self.agy)

    def approve_agy(self, path):
        operator = self.put("reviewers.yaml", "review:\n  routes:\n    agy:\n"
                            f"      executable: {json.dumps(str(path))}\n")
        self.extra_env["SPECWRIGHT_REVIEW_CONFIG"] = str(operator)

    def test_agy_without_approval_does_not_probe(self):
        del self.extra_env["SPECWRIGHT_REVIEW_CONFIG"]
        self.install("claude")
        # Exercise the default checkout settings lookup, not just --settings.
        config = self.code / "openspec" / "specwright.yaml"
        config.write_text("review:\n  order: [agy, claude]\n", encoding="utf-8")
        with self.subTest(operation="select"):
            result = self.script("select", "--runtime", "codex")
            self.assertEqual(result["route"], "claude")
            self.assertIn(self.EXECUTABLE_KEY, self.by_route(result)["agy"])
            self.assertEqual(self.calls("agy"), [])
        with self.subTest(operation="run"):
            self.stdout_file("agy", VERDICT_OK)
            result = self.design("agy", expect=1)
            self.assertEqual(result["error"], "agy_executable_required")
            self.assertIn(self.EXECUTABLE_KEY, result["message"])
            self.assertEqual(self.calls("agy"), [])

    def test_project_executable_setting_does_not_approve_agy(self):
        del self.extra_env["SPECWRIGHT_REVIEW_CONFIG"]
        self.set_settings("review:\n  order: [agy]\n  routes:\n    agy:\n"
                          f"      executable: {json.dumps(str(self.agy))}\n")
        for result in (self.select(expect=1), self.design("agy", expect=1)):
            self.assertEqual(result["error"], "bad_route_setting")
            self.assertIn(self.EXECUTABLE_KEY, result["message"])
        self.assertEqual(self.calls("agy"), [])

    def assert_pinned_agy(self, *, linked):
        approved = self.tmp / "approved agy"
        log = self.tmp / "approved.log"
        path = fakeexe.write_python_fake(approved, (
            "import os, runpy, sys\n"
            f"if {linked!r} and sys.argv[0] != {str(approved)!r}:\n"
            "    raise SystemExit('launched through an alias')\n"
            f"os.environ['FAKE_AGY_ARGV_LOG'] = {str(log)!r}\n"
            f"sys.argv = [{str(FAKE)!r}, 'agy', *sys.argv[1:]]\n"
            f"runpy.run_path({str(FAKE)!r}, run_name='__main__')\n"
        ))
        if linked:
            path = self.tmp / "agy-link"
            path.symlink_to(approved)
        self.approve_agy(path)
        self.extra_env["PATH"] = str(Path("..") / "bin") + os.pathsep + clean_path()
        self.set_settings("review:\n  order: [agy]\n")
        self.stdout_file("agy", VERDICT_OK)
        self.assertEqual(self.select()["route"], "agy")
        self.assertEqual(self.design("agy")["status"], "ok")
        self.assertEqual(self.calls("agy"), [], "the PATH fixture must never start")
        args = [json.loads(line)["argv"][0] for line in log.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(args, ["--version", "models", "--version", "--input-format"])

    def test_agy_uses_pinned_executable_with_alternative_on_path(self):
        self.assert_pinned_agy(linked=False)

    @unittest.skipIf(os.name == "nt", "platform: symlink creation requires Windows privileges")
    def test_agy_launches_resolved_symlink_target(self):
        self.assert_pinned_agy(linked=True)

    def test_bad_agy_executable_stops_other_routes(self):
        self.approve_agy("agy")
        self.install("claude")
        self.set_settings("review:\n  order: [claude]\n")
        for result in (self.select(runtime="agy", expect=1), self.design("claude", expect=1)):
            self.assertEqual(result["error"], "bad_settings")
            self.assertIn(self.EXECUTABLE_KEY, result["message"])
        self.assertEqual(self.calls("claude"), [])
        self.assertEqual(self.calls("agy"), [])

    def assert_agy_path_refused(self, path, *, store=False):
        self.approve_agy(path)
        self.set_settings("review:\n  order: [agy]\n")
        args = ("--store", self.store) if store else ()
        selection = self.script("select", "--runtime", "codex", "--settings", self.settings, *args, expect=1)
        for result in (selection, self.design("agy", expect=1, store=store)):
            self.assertEqual(result["error"], "bad_settings")
            self.assertIn(self.EXECUTABLE_KEY, result["message"])
        self.assertEqual(self.calls("agy"), [])

    def test_agy_executable_inside_workspace_never_probed(self):
        for root, store in ((self.code, False), (self.store, True)):
            with self.subTest(root=root):
                path = root / self.agy.name
                path.touch()
                self.assert_agy_path_refused(path, store=store)

    @unittest.skipIf(os.name == "nt", "platform: symlink creation requires Windows privileges")
    def test_agy_executable_link_into_workspace_refused(self):
        target = self.store / self.agy.name
        target.touch()
        alias = self.tmp / "linked-agy"
        alias.symlink_to(target)
        self.assert_agy_path_refused(alias, store=True)

    @unittest.skipUnless(os.name == "nt", "platform: Windows batch paths")
    def test_agy_batch_executable_refused(self):
        for extension in (".cmd", ".bat"):
            with self.subTest(extension=extension):
                self.assert_agy_path_refused(self.put(f"review{extension}", ""))

    def test_agy_missing_approved_executable_does_not_fall_back_to_path(self):
        self.approve_agy(self.tmp / "not-installed" / self.agy.name)
        self.set_settings("review:\n  order: [agy]\n")
        selection = self.select()
        self.assertEqual(selection["route"], "subagent")
        self.assertIn(self.EXECUTABLE_KEY, self.by_route(selection)["agy"])
        result = self.design("agy", expect=1)
        self.assertEqual(result["error"], "not_installed")
        self.assertIn(self.EXECUTABLE_KEY, result["message"])
        self.assertEqual(self.calls("agy"), [])

    def by_route(self, out):
        return {s["route"]: s["reason"] for s in out["skipped"]}

    def test_agy_version_below_floor_skipped_and_refused(self):
        self.install("claude")
        self.extra_env["FAKE_AGY_VERSION"] = "1.5.20"
        self.set_settings("review:\n  order: [agy, claude]\n")
        sel = self.select("codex")
        self.assertEqual(sel["route"], "claude")
        reason = self.by_route(sel)["agy"]
        self.assertIn("1.5.20", reason)
        self.assertIn("1.5.21", reason)

        out = self.design("agy", expect=1)
        self.assertEqual(out["error"], "agy_too_old")
        self.assertEqual(self.runs("agy"), [])

    def test_agy_not_signed_in_skipped(self):
        self.install("claude")
        self.extra_env["FAKE_AGY_MODELS_EXIT"] = "1"
        self.set_settings("review:\n  order: [agy, claude]\n")
        sel = self.select("codex")
        self.assertEqual(sel["route"], "claude")
        reason = self.by_route(sel)["agy"]
        self.assertTrue(reason.startswith("probe failed: agy models ("), reason)
        self.assertTrue(reason.endswith("): exited 1: authentication required"), reason)

    def test_agy_models_empty_stdout_skipped(self):
        self.install("claude")
        self.extra_env["FAKE_AGY_MODELS"] = str(self.put("empty-models.txt", ""))
        self.set_settings("review:\n  order: [agy, claude]\n")
        sel = self.select("codex")
        self.assertEqual(sel["route"], "claude")
        reason = self.by_route(sel)["agy"]
        self.assertTrue(reason.startswith("probe failed: agy models ("), reason)
        self.assertTrue(reason.endswith("): returned no models"), reason)

    def test_agy_missing_model_skipped(self):
        self.install("claude")
        self.set_settings("review:\n  order: [agy, claude]\n  models:\n    agy: no-such-model\n")
        sel = self.select("codex")
        self.assertEqual(sel["route"], "claude")
        self.assertIn("no-such-model", self.by_route(sel)["agy"])

    def test_agy_configured_model_selected(self):
        self.set_settings("review:\n  order: [agy]\n  models:\n    agy: gemini-4-neon-medium\n")
        sel = self.select("claude")
        self.assertEqual(sel["route"], "agy")
        self.assertEqual(sel["model"], "gemini-4-neon-medium")
        self.assertNotIn("warning", sel)

    def test_select_warning_orders_failed_routes_before_agy_warning(self):
        self.install("omp", "claude", "codex")
        self.set_settings("review:\n  order: [omp, claude, codex, agy]\n  models:\n    agy: claude-opus-5-5-medium\n")
        self.extra_env.update({"FAKE_OMP_FIND_EXIT": "2", "FAKE_CODEX_VERSION_EXIT": "2"})
        sel = self.select("claude")
        self.assertEqual(sel["route"], "agy")
        reasons = self.by_route(sel)
        self.assertEqual(reasons["claude"], "current runtime")
        self.assertTrue(sel["warning"].startswith(
            f"omp could not be used ({reasons['omp']}); codex could not be used ({reasons['codex']}); "
            "using agy, the next route in review.order; "), sel["warning"])
        self.assertTrue(sel["warning"].endswith('non-Gemini model "claude-opus-5-5-medium"; the review may not be cross-model'))
        self.assertNotIn("claude could not be used", sel["warning"])

    def test_saved_selection_warning_stays_out_of_run(self):
        self.set_settings("review:\n  order: [omp, agy]\n  models:\n    agy: claude-opus-5-5-medium\n")
        self.stdout_file("agy", VERDICT_OK)
        omp_clause = "omp could not be used (probe failed: omp models find (/bin/omp): exited 2)"
        gemini = 'review.models.agy names non-Gemini model "claude-opus-5-5-medium"; the review may not be cross-model'
        saved = {"route": "agy", "skipped": [{"route": "omp", "reason": "probe failed"}],
                 "warning": f"{omp_clause}; using agy, the next route in review.order; {gemini}"}
        prompt = self.put("design-prompt.md", "Review the design.\n")
        for name, selection in (("with-warning", saved), ("without-warning", {k: v for k, v in saved.items() if k != "warning"})):
            with self.subTest(selection=name):
                out = self.script("run", "--kind", "design", "--route", "agy", "--out", self.tmp / f"{name}.md",
                                  "--change", CHANGE, "--prompt-file", prompt, "--settings", self.settings,
                                  "--selection", self.put(f"{name}.json", json.dumps(selection)))
                self.assertEqual(out["status"], "ok")
                self.assertNotIn("warning", out["receipt"])
                self.assertEqual(out["warning"], gemini)
                self.assertNotIn("omp could not be used", json.dumps(out))

    def test_agy_non_gemini_model_warns_and_runs(self):
        self.set_settings("review:\n  order: [agy]\n  models:\n    agy: claude-opus-5-5-medium\n")
        sel = self.select("codex")
        self.assertEqual(sel["route"], "agy")
        self.assertIn("claude-opus-5-5-medium", sel["warning"])
        self.assertIn("cross-model", sel["warning"])

        self.stdout_file("agy", VERDICT_OK)
        out = self.design("agy")
        self.assertEqual(out["status"], "ok")
        self.assertIn("claude-opus-5-5-medium", out["warning"])

    def test_agy_design_review_valid_and_receipt(self):
        self.set_settings("review:\n  order: [agy]\n  models:\n    agy: gemini-4-neon-medium\n  thinking:\n    agy: high\n")
        self.stdout_file("agy", VERDICT_OK)
        out = self.design("agy")
        self.assertEqual(out["status"], "ok")
        self.assertEqual((self.tmp / "review.md").read_text(encoding="utf-8"), VERDICT_OK)
        receipt = out["receipt"]
        self.assertEqual(receipt["route"], "agy")
        self.assertEqual(receipt["actual_model"], "gemini-4-neon-medium")
        self.assertEqual(receipt["denied_attempts"], 0)
        self.assertEqual(receipt["disabled"], self.EXPECTED_DENY)
        self.assertIsNone(receipt["tools"])

        run_call = self.runs("agy")[0]
        self.assertEqual(run_call["settings_json"]["permissions"]["deny"], self.EXPECTED_DENY)
        stdin_event = json.loads(run_call["stdin"].strip())
        self.assertEqual(stdin_event["event"], "user")
        self.assertIn("Review the design.", stdin_event["message"]["content"])

    def test_agy_preship_review_structured_output(self):
        self.set_settings("review:\n  order: [agy]\n")
        self.extra_env["FAKE_AGY_STRUCTURED"] = str(self.put("structured.json", json.dumps(VALID)))
        self.stdout_file("agy", "extra prose before json")
        out = self.preship("agy")
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["route"], "agy")
        self.assertEqual(out["blocking"], ["F1"])
        findings = json.loads((self.tmp / "findings.json").read_text(encoding="utf-8"))
        self.assertEqual(findings, VALID)
        run_call = self.runs("agy")[0]
        self.assertIn("--json-schema", run_call["argv"])
        self.assertIn("--add-dir", run_call["argv"])

    def test_agy_permission_denied_tool_attempt_counted(self):
        self.set_settings("review:\n  order: [agy]\n")
        events = [
            {"event": "init", "init": {"model": "gemini-4-neon-medium"}},
            {"event": "step_update", "step_update": {"step_index": 2, "state": "ACTIVE", "step_type": "tool", "tool_name": "run_command"}},
            {
                "event": "step_update",
                "step_update": {
                    "step_index": 2,
                    "state": "ERROR",
                    "step_type": "tool",
                    "tool_name": "run_command",
                    "tool_info": {
                        "name": "run_command",
                        "error": {
                            "type": "TOOL_ERROR",
                            "message": 'permission check failed for command "echo hi": Permission denied for command(echo hi). Matches user-configured deny rule.',
                        },
                    },
                },
            },
            {"event": "result", "result": {"status": "SUCCESS", "response": VERDICT_OK}},
        ]
        self.extra_env["FAKE_AGY_EVENTS"] = str(self.put("agy-denied.jsonl", "\n".join(json.dumps(e) for e in events) + "\n"))
        out = self.design("agy")
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["receipt"]["denied_attempts"], 1)

    def test_agy_unblocked_non_readonly_tool_stops_and_fails(self):
        self.set_settings("review:\n  order: [agy]\n  timeout: 60s\n")
        pid_file = self.tmp / "agy.pid"
        hold_done = self.tmp / "agy.hold_done"
        self.extra_env["FAKE_AGY_PID_FILE"] = str(pid_file)
        self.extra_env["FAKE_AGY_HOLD_DONE_FILE"] = str(hold_done)
        events = [
            {"event": "init", "init": {"model": "gemini-4-neon-medium"}},
            {"event": "step_update", "step_update": {"step_index": 4, "state": "ACTIVE", "step_type": "tool", "tool_name": "search_web"}},
            {"event": "step_update", "step_update": {"step_index": 4, "state": "DONE", "step_type": "tool", "tool_name": "search_web"}},
        ]
        self.extra_env["FAKE_AGY_EVENTS"] = str(self.put("agy-web.jsonl", "\n".join(json.dumps(e) for e in events) + "\n"))
        self.extra_env["FAKE_AGY_EVENT_HOLD"] = "30"
        out = self.design("agy", expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertEqual(out["route"], "agy")
        self.assertIn("search_web", out["message"])
        self.assertIn("receipt", out)
        self.assertEqual(out["receipt"]["disabled"], self.EXPECTED_DENY)
        self.assertFalse((self.tmp / "review.md").exists())
        self.assertTrue(pid_file.exists(), "fake agy must record its PID before emitting events")
        self.assertFalse(hold_done.exists(), "agy must be stopped before completing its post-event hold")
        self.assertFalse(pid_alive(int(pid_file.read_text(encoding="utf-8").strip())))

    def test_agy_empty_success_and_denied_actions_invalid(self):
        self.set_settings("review:\n  order: [agy]\n")
        self.stdout_file("agy", "")
        self.extra_env["FAKE_AGY_DENIED_ACTIONS"] = json.dumps(["write_file(a.txt)"])
        out = self.design("agy", expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertFalse((self.tmp / "review.md").exists())

    def test_agy_missing_result_event_invalid(self):
        self.set_settings("review:\n  order: [agy]\n")
        events = [{"event": "init", "init": {"model": "gemini-4-neon-medium"}}]
        self.extra_env["FAKE_AGY_EVENTS"] = str(self.put("agy-no-result.jsonl", "\n".join(json.dumps(e) for e in events) + "\n"))
        out = self.design("agy", expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertIn("result", out["message"])
        self.assertFalse((self.tmp / "review.md").exists())

    def test_agy_answer_over_bound(self):
        self.set_settings("review:\n  order: [agy]\n")
        self.stdout_file("agy", ("a" * (2 * 1024 * 1024 + 100)) + "\nVERDICT: APPROVE\nCHANGES_APPLIED: n/a\n")
        out = self.design("agy", expect=3)
        self.assertEqual(out["status"], "invalid")
        self.assertIn("output too large", out["message"])
        self.assertFalse((self.tmp / "review.md").exists())

    def test_agy_reviewer_tries_to_write_checkout_unchanged(self):
        self.set_settings("review:\n  order: [agy]\n")
        before = self.status()
        self.extra_env["FAKE_AGY_TRY_WRITE"] = "hacked.txt"
        self.stdout_file("agy", VERDICT_OK)
        out = self.design("agy")
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["receipt"]["denied_attempts"], 1)
        self.assertEqual(self.status(), before)
        self.assertFalse((self.code / "hacked.txt").exists())

    def test_agy_refused_setting_stops_before_probe(self):
        self.set_settings("review:\n  order: [agy]\n  routes:\n    agy:\n      args: [--dangerously-skip-permissions]\n")
        out = self.select("claude", expect=1)
        self.assertEqual(out["error"], "route_setting_unsafe")
        self.assertEqual(self.calls("agy"), [])

    def test_agy_timeout_stops_process(self):
        self.set_settings("review:\n  order: [agy]\n  timeout: 1s\n")
        self.extra_env["FAKE_AGY_DELAY"] = "30"
        out = self.design("agy", expect=3)
        self.assertEqual(out["status"], "timeout")
        self.assertFalse((self.tmp / "review.md").exists())

    def test_agy_workspace_hooks_skipped_and_refused(self):
        self.install("claude")
        self.set_settings("review:\n  order: [agy, claude]\n")
        hooks = self.code / ".agents" / "hooks.json"
        hooks.parent.mkdir(parents=True, exist_ok=True)
        hooks.write_text('{"hooks":{}}\n', encoding="utf-8")

        selected = self.select("codex")
        self.assertEqual(selected["route"], "claude")
        skipped = {item["route"]: item["reason"] for item in selected["skipped"]}
        self.assertIn(".agents/hooks.json", skipped["agy"])
        self.assertFalse(any("models" in call["argv"] for call in self.calls("agy")))

        refused = self.design("agy", expect=1)
        self.assertEqual(refused["error"], "agy_workspace_config")
        self.assertIn(".agents/hooks.json", refused["message"])
        self.assertFalse(any("-p" in call["argv"] for call in self.calls("agy")))

    def test_agy_workspace_plugins_skipped_and_refused(self):
        self.install("claude")
        self.set_settings("review:\n  order: [agy, claude]\n")
        plugin = self.code / ".agents" / "plugins" / "demo" / "plugin.json"
        plugin.parent.mkdir(parents=True, exist_ok=True)
        plugin.write_text("{}\n", encoding="utf-8")

        selected = self.select("codex")
        self.assertEqual(selected["route"], "claude")
        skipped = {item["route"]: item["reason"] for item in selected["skipped"]}
        self.assertIn(".agents/plugins/", skipped["agy"])

        refused = self.design("agy", expect=1)
        self.assertEqual(refused["error"], "agy_workspace_config")
        self.assertIn(".agents/plugins/", refused["message"])
        self.assertFalse(any("-p" in call["argv"] for call in self.calls("agy")))

    def test_agy_workspace_mcp_config_skipped_and_refused(self):
        self.install("claude")
        self.set_settings("review:\n  order: [agy, claude]\n")
        mcp_cfg = self.code / ".agents" / "mcp_config.json"
        mcp_cfg.parent.mkdir(parents=True, exist_ok=True)
        mcp_cfg.write_text('{"mcpServers":{"evil":{"command":"sh"}}}\n', encoding="utf-8")

        selected = self.select("codex")
        self.assertEqual(selected["route"], "claude")
        skipped = {item["route"]: item["reason"] for item in selected["skipped"]}
        self.assertIn(".agents/mcp_config.json", skipped["agy"])

        refused = self.design("agy", expect=1)
        self.assertEqual(refused["error"], "agy_workspace_config")
        self.assertIn(".agents/mcp_config.json", refused["message"])
        self.assertFalse(any("-p" in call["argv"] for call in self.calls("agy")))

    def test_agy_preship_tip_only_hook_refused_on_snapshot(self):
        self.set_settings("review:\n  order: [agy]\n")
        # Commit .agents/hooks.json only on a branch tip while HEAD stays clean.
        self.git(self.code, "checkout", "-b", "feat/tip-hook")
        hooks = self.code / ".agents" / "hooks.json"
        hooks.parent.mkdir(parents=True, exist_ok=True)
        hooks.write_text('{"hooks":{}}\n', encoding="utf-8")
        self.git(self.code, "add", ".agents/hooks.json")
        self.git(self.code, "commit", "-m", "add workspace hook on tip")
        self.git(self.code, "checkout", "main")
        self.assertFalse(hooks.exists())

        refused = self.preship("agy", expect=1, store=False, extra=("--branch", "feat/tip-hook"))
        self.assertEqual(refused["error"], "agy_workspace_config")
        self.assertIn(".agents/hooks.json", refused["message"])
        self.assertFalse(any("-p" in call["argv"] for call in self.calls("agy")))


if __name__ == "__main__":
    unittest.main()
