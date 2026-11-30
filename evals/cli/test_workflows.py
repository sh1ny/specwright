"""The CLI build workflows: contract and artifact checks (standard library, no YAML parser).

sw-build.yml is the one build-and-check workflow that pull requests (cli.yml) and releases (release.yml) both call.
"""
import fnmatch
import os
import shutil
import subprocess
import tempfile
import textwrap
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"

TARGETS = {
    "linux-x64": "ubuntu-24.04",
    "linux-arm64": "ubuntu-24.04-arm",
    "windows-x64": "windows-latest",
    "macos-arm64": "macos-latest",
    "macos-x64": "macos-15-intel",
}


def read(name):
    return (WORKFLOWS / name).read_text(encoding="utf-8")


def block(text, header, indent):
    """The lines under `header:` at `indent` spaces, up to the next line indented no deeper than it."""
    lines = text.splitlines()
    start = None
    for number, line in enumerate(lines):
        if line == " " * indent + header + ":":
            start = number + 1
            break
    if start is None:
        return ""
    out = []
    for line in lines[start:]:
        if line.strip() and not line.startswith(" " * (indent + 1)):
            break
        out.append(line)
    return "\n".join(out)


def job(text, name):
    return block(text, name, 2)


def release_step(body, name):
    """Extract a release job's shell step for local execution."""
    step = body.split(f"      - name: {name}\n", 1)[-1]
    if step == body:
        return None
    step = re.split(r"\n      - ", step, maxsplit=1)[0]
    run = re.search(r"^        run: (.*)$", step, re.M)
    if not run:
        return None
    if run.group(1) == "|":
        return textwrap.dedent(step[run.end() + 1:])
    return run.group(1).replace("${{ github.repository }}", '"$GITHUB_REPOSITORY"')


def release_git(cwd, *args):
    return subprocess.check_output(
        ["git", "-c", "user.name=Release Test", "-c", "user.email=release@example.test",
         "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false",
         "-c", "advice.detachedHead=false", *args], cwd=cwd, text=True, timeout=120,
    ).strip()


def release_checkout(root, tag):
    origin = root / "origin"
    origin.mkdir()
    release_git(origin, "init", "-q")
    (origin / "VERSION").write_text(tag[1:] + "\n", encoding="utf-8")
    release_git(origin, "add", "VERSION")
    release_git(origin, "commit", "-qm", "release source")
    release_git(origin, "tag", "-am", tag, tag)
    release_git(root, "clone", "-q", "--branch", tag, origin.as_uri(), "release-source")
    return origin, release_git(origin, "rev-parse", "HEAD")


def run_release_step(script, cwd, **env):
    return subprocess.run(
        [shutil.which("bash"), "-e", "-c", script], cwd=cwd, capture_output=True,
        text=True, env={**os.environ, **env}, timeout=120,
    )


class SwBuildTests(unittest.TestCase):
    def package(self, version, notice=True, target="linux-x64"):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        (root / "cli/build").mkdir(parents=True)
        (root / "VERSION").write_text(version + "\n")
        ext = ".exe" if target.startswith("windows") else ""
        (root / ("cli/build/sw" + ext)).write_bytes(b"binary")
        source = ROOT / "cli/THIRD_PARTY_NOTICES.txt"
        if notice:
            (root / "cli/THIRD_PARTY_NOTICES.txt").write_bytes(source.read_bytes())
        text = read("sw-build.yml")
        step = text.split("      - name: Name the artifact and write its SHA-256\n", 1)[1].split("      - uses:", 1)[0]
        script = textwrap.dedent(step.split("run: |\n", 1)[1])
        script = script.replace("${{ matrix.target }}", target).replace("${{ matrix.ext }}", ext)
        bash = shutil.which("bash")
        self.assertIsNotNone(bash, "workflow fixture needs bash")
        result = subprocess.run([bash, "-e", "-c", script], cwd=root, capture_output=True, text=True, timeout=60)
        return root, result

    def test_build_packages_identical_notice(self):
        import hashlib
        expected = (ROOT / "cli/THIRD_PARTY_NOTICES.txt").read_bytes()
        self.assertNotIn(b"\r", expected)
        self.assertIn("cli/THIRD_PARTY_NOTICES.txt text eol=lf", (ROOT / ".gitattributes").read_text())
        for target in TARGETS:
            root, result = self.package("0.30.0", target=target)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual((root / "dist/THIRD_PARTY_NOTICES.txt").read_bytes(), expected)
            self.assertEqual((root / "dist/THIRD_PARTY_NOTICES.txt.sha256").read_text(),
                             hashlib.sha256(expected).hexdigest() + "  THIRD_PARTY_NOTICES.txt\n")
        root, result = self.package("0.30.0", notice=False)
        self.assertNotEqual(result.returncode, 0)

    def test_older_tag_build_requires_no_notice(self):
        # Numeric comparison also handles 0.9.0 correctly.
        for version in ("0.29.0", "0.9.0"):
            root, result = self.package(version, notice=False)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(sorted(p.name for p in (root / "dist").iterdir()),
                             ["sw-linux-x64", "sw-linux-x64.sha256"])

    def test_build_matrix_has_five_native_targets(self):
        text = read("sw-build.yml")
        for name in ("build", "verify"):
            body = job(text, name)
            self.assertTrue(body, "sw-build.yml has no %s job" % name)
            pairs = dict(
                (target, os_name)
                for os_name, target in re.findall(r"-\s+os:\s*(\S+)\s*\n\s+target:\s*(\S+)", body)
            )
            self.assertEqual(pairs, TARGETS, "%s job matrix" % name)

    def test_matrix_is_not_fail_fast(self):
        text = read("sw-build.yml")
        for name in ("build", "verify"):
            self.assertRegex(job(text, name), r"fail-fast:\s*false", "%s job" % name)

    def test_release_verify_checks_interface(self):
        body = job(read("sw-build.yml"), "verify")
        step = re.search(r"python cli/tool/verify_artifact\.py(?:(?!\n\s+- ).)*--interface-from skills/specwright-pr/SKILL\.md",
                         body, re.S)
        self.assertTrue(step, "the verify job passes --interface-from the specwright-pr SKILL.md to verify_artifact.py")

    def test_workflow_call_takes_a_required_ref(self):
        text = read("sw-build.yml")
        self.assertIn("workflow_call:", text)
        ref = block(block(block(block(text, "on", 0), "workflow_call", 2), "inputs", 4), "ref", 6)
        self.assertRegex(ref, r"required:\s*true")
        self.assertRegex(ref, r"type:\s*string")
        self.assertIn("ref: ${{ inputs.ref }}", text)

    def test_cli_calls_the_shared_build(self):
        text = read("cli.yml")
        self.assertRegex(text, r"uses:\s*\./\.github/workflows/sw-build\.yml")


class ReleaseTests(unittest.TestCase):
    def test_release_actions_are_pinned(self):
        for filename in ("release.yml", "sw-build.yml"):
            for action in re.findall(r"^\s*(?:-\s+)?uses:\s*(.+)$", read(filename), re.M):
                if action.startswith("./"):
                    continue
                self.assertRegex(action, r"^[^\s@]+@[a-f0-9]{40}\s+#\s+v\S+\s*$", filename)

    def test_resolve_refuses_tag_moved_since_publication(self):
        script = release_step(job(read("release.yml"), "resolve"), "Resolve the source commit")
        self.assertIsNotNone(script, "no read-only source resolution step")
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            tag = "v0.24.0"
            origin, first = release_checkout(root, tag)
            release_git(origin, "commit", "--allow-empty", "-qm", "another commit")
            output = root / "output"
            env = dict(TAG=tag, GITHUB_EVENT_NAME="release", GITHUB_OUTPUT=str(output))
            moved = run_release_step(script, origin, **env, GITHUB_SHA=first)
            self.assertNotEqual(moved.returncode, 0, moved.stdout + moved.stderr)
            self.assertIn(tag, moved.stderr)
            self.assertFalse(output.exists(), "a changed tag exported a build commit")
            commit = release_git(origin, "rev-parse", "HEAD")
            matching = run_release_step(script, origin, **env, GITHUB_SHA=commit)
            self.assertEqual(matching.returncode, 0, matching.stdout + matching.stderr)
            self.assertEqual(output.read_text().splitlines(), [f"sha={commit}"])

    def test_manual_dispatch_requires_expected_commit_input(self):
        release = read("release.yml")
        dispatch = block(block(release, "on", 0), "workflow_dispatch", 2)
        expected = block(block(dispatch, "inputs", 4), "expected_commit", 6)
        self.assertRegex(expected, r"(?m)^\s+required: true$")
        self.assertRegex(expected, r"(?m)^\s+type: string$")
        self.assertNotRegex(expected, r"(?m)^\s+default:")
        resolver = job(release, "resolve")
        self.assertRegex(resolver, r"(?m)^      EXPECTED_COMMIT: \$\{\{ inputs\.expected_commit \}\}$")
        self.assertRegex(resolver, r"(?m)^      - name: Resolve the source commit\n        id: source$")
        self.assertRegex(block(resolver, "outputs", 4), r"(?m)^      sha: \$\{\{ steps\.source\.outputs\.sha \}\}$")
        build = job(release, "build")
        self.assertRegex(build, r"(?m)^    needs: resolve$")
        self.assertNotRegex(build, r"(?m)^    if:")
        self.assertRegex(build, r"(?m)^      ref: \$\{\{ needs\.resolve\.outputs\.sha \}\}$")

    def test_manual_dispatch_checks_expected_commit(self):
        resolver = job(read("release.yml"), "resolve")
        checkout = re.search(r"(?m)^\s+ref: (.+)$", resolver)
        self.assertIsNotNone(checkout, "resolver checkout must select a ref")
        self.assertRegex(resolver, r"(?m)^      TAG: \$\{\{ github\.event\.release\.tag_name \|\| inputs\.tag \}\}$")
        script = release_step(resolver, "Resolve the source commit")
        self.assertIsNotNone(script)
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            tag = "v0.24.0"
            origin, tag_sha = release_checkout(root, tag)
            release_git(origin, "commit", "--allow-empty", "-qm", "dispatch branch advanced")
            branch_sha = release_git(origin, "rev-parse", "HEAD")
            ref = checkout.group(1).replace("${{ env.TAG }}", tag)
            self.assertEqual(ref, f"refs/tags/{tag}")
            release_git(origin, "checkout", "--detach", ref)
            output = root / "output"
            env = dict(TAG=tag, GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_SHA=branch_sha,
                       GITHUB_OUTPUT=str(output))
            self.assertNotEqual(tag_sha, branch_sha)
            for expected in (branch_sha, tag_sha[:12], "", "g" * 40, tag_sha + "0"):
                with self.subTest(expected=expected):
                    output.unlink(missing_ok=True)
                    result = run_release_step(script, origin, **env, EXPECTED_COMMIT=expected)
                    self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertFalse(output.exists(), "a refused dispatch exported a build commit")
                    if expected == branch_sha:
                        for item in (tag, tag_sha, branch_sha):
                            self.assertIn(item, result.stderr)
                    else:
                        self.assertIn("expected_commit must be a full 40-character hexadecimal commit SHA",
                                      result.stderr)
            for expected in (tag_sha, tag_sha.upper()):
                with self.subTest(expected=expected):
                    output.unlink(missing_ok=True)
                    result = run_release_step(script, origin, **env, EXPECTED_COMMIT=expected)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertEqual(output.read_text().splitlines(), [f"sha={tag_sha}"])

    def test_attach_rejects_moved_or_deleted_tag(self):
        script = release_step(job(read("release.yml"), "attach"), "Attach the binaries and seal the release")
        self.assertIsNotNone(script)
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            tag = "v0.24.0"
            origin, sha = release_checkout(root, tag)
            for checkout in (root, root / "release-workflow"):
                helper = checkout / "cli/tool/attach_release.py"
                helper.parent.mkdir(parents=True)
                helper.write_text('from pathlib import Path\nPath("attached").touch()\n', encoding="utf-8")
            attached = root / "attached"
            env = dict(TAG=tag, SOURCE_SHA=sha, RUNNER_TEMP=scratch, GITHUB_REPOSITORY="test/release")
            unchanged = run_release_step(script, root, **env)
            self.assertEqual(unchanged.returncode, 0, unchanged.stdout + unchanged.stderr)
            self.assertTrue(attached.exists())
            attached.unlink()
            release_git(origin, "commit", "--allow-empty", "-qm", "another commit")
            release_git(origin, "tag", "-fam", "moved tag", tag)
            for state in ("moved", "deleted"):
                with self.subTest(state=state):
                    rejected = run_release_step(script, root, **env)
                    self.assertNotEqual(rejected.returncode, 0, rejected.stdout + rejected.stderr)
                    self.assertIn(tag, rejected.stderr)
                    self.assertFalse(attached.exists(), "attachment ran after the tag changed")
                if state == "moved":
                    attached.unlink(missing_ok=True)
                    release_git(origin, "tag", "-d", tag)

    def test_retry_cannot_select_stale_artifact(self):
        def input_value(body, key):
            match = re.search(rf"^\s+{key}: (.*?)\s*(?:#.*)?$", body, re.M)
            self.assertIsNotNone(match, key)
            return match.group(1)

        called_build = job(read("release.yml"), "build")
        self.assertEqual(input_value(called_build, "ref"), "${{ needs.resolve.outputs.sha }}")
        self.assertEqual(input_value(called_build, "needs"), "resolve")
        workflow = read("sw-build.yml")
        build_job, verify_job = job(workflow, "build"), job(workflow, "verify")
        for build_stage in (build_job, verify_job):
            self.assertEqual(input_value(build_stage, "ref"), "${{ inputs.ref }}")
        upload = build_job.split("actions/upload-artifact@", 1)[1]
        verify = verify_job.split("actions/download-artifact@", 1)[1]
        attach_job = job(read("release.yml"), "attach")
        self.assertEqual(input_value(attach_job, "SOURCE_SHA"), "${{ needs.resolve.outputs.sha }}")
        self.assertEqual(input_value(attach_job, "ref"), "${{ env.SOURCE_SHA }}")
        attach = attach_job.split("actions/download-artifact@", 1)[1]
        first, second = "a" * 40, "b" * 40
        target = "windows-x64"
        name = input_value(upload, "name").replace("${{ matrix.target }}", target)
        verified = input_value(verify, "name").replace("${{ matrix.target }}", target)
        pattern = input_value(attach, "pattern")
        self.assertEqual(verified.replace("${{ inputs.ref }}", first), name.replace("${{ inputs.ref }}", first))
        self.assertTrue(fnmatch.fnmatchcase(name.replace("${{ inputs.ref }}", first),
                                           pattern.replace("${{ needs.resolve.outputs.sha }}", first)))
        self.assertFalse(fnmatch.fnmatchcase(name.replace("${{ inputs.ref }}", first),
                                            pattern.replace("${{ needs.resolve.outputs.sha }}", second)))
        # A same-name upload with overwrite disabled fails without replacing the verified artifact.
        overwrite = input_value(upload, "overwrite")
        self.assertIn(overwrite, ("true", "false"))
        with tempfile.TemporaryDirectory() as scratch:
            artifact = Path(scratch) / name.replace("${{ inputs.ref }}", first)
            artifact.write_bytes(b"verified")
            with self.assertRaises(FileExistsError):
                with artifact.open("wb" if overwrite == "true" else "xb") as stream:
                    stream.write(b"unverified rebuild")
            self.assertEqual(artifact.read_bytes(), b"verified")

    def test_release_concurrency_queues_per_tag(self):
        text = read("release.yml")
        concurrency = block(text, "concurrency", 0)
        group = re.search(r"group:\s*(.+)", concurrency)
        self.assertTrue(group, "release.yml has a concurrency group")
        self.assertIn("github.event.release.tag_name", group.group(1))
        self.assertIn("inputs.tag", group.group(1))
        self.assertRegex(concurrency, r"cancel-in-progress:\s*false")

    def test_attach_needs_every_verify_job(self):
        release = read("release.yml")
        self.assertRegex(job(release, "build"), r"(?m)^    uses:\s*\./\.github/workflows/sw-build\.yml$")
        self.assertRegex(job(read("sw-build.yml"), "verify"), r"(?m)^    needs: build$")
        needs = re.search(r"^    needs: \[([^\]]+)\]$", job(release, "attach"), re.M)
        self.assertIsNotNone(needs, "attachment must depend on the resolver and shared workflow")
        self.assertEqual({name.strip() for name in needs.group(1).split(",")}, {"resolve", "build"})

    def test_only_attach_can_write(self):
        text = read("release.yml")
        top = block(text, "permissions", 0)
        self.assertRegex(top, r"contents:\s*read")
        self.assertNotRegex(top, r"contents:\s*write")
        self.assertRegex(job(text, "attach"), r"contents:\s*write")
        writers = [m.start() for m in re.finditer(r"contents:\s*write", text)]
        attach_start = text.index("\n  attach:")
        attach_end = attach_start + 1 + len(job(text, "attach")) + len("  attach:")
        for position in writers:
            self.assertTrue(attach_start <= position <= attach_end + 1, "contents: write outside the attach job")


if __name__ == "__main__":
    unittest.main()
