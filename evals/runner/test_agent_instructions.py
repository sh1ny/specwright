"""The agent instructions and CONTRIBUTING.md say CI runs the suites, not the contributor (ci-os-matrix).

AGENTS.md and CONTRIBUTING.md each name the CI workflow, the single-module run, the map test and the
milestone close; CLAUDE.md imports AGENTS.md. A missing rule names the file. AGENTS.md, CONTRIBUTING.md
and README.md never tell the reader to run a whole suite locally.

Both files also carry the Dart rule (native-cli-spike): locally only the Dart test file being written runs,
through the pinned SDK, and CI runs the rest. Neither tells the reader to run every Dart test locally.
"""
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SINGLE_MODULE = "python -m unittest evals/<suite>/test_"
MAP_TEST = "evals/runner/test_suite_map.py"
WORKFLOW = ".github/workflows/evals.yml"
MILESTONE = "milestone close"
IMPORT_LINE = "@AGENTS.md"
RULE_FILES = ("AGENTS.md", "CONTRIBUTING.md")
RULES = (
    (WORKFLOW, "the CI workflow"),
    (SINGLE_MODULE, "the single-module run"),
    (MAP_TEST, "the map test"),
    (MILESTONE, "the milestone close"),
)
LOCAL_RUN_FILES = ("AGENTS.md", "CONTRIBUTING.md", "README.md", "docs/install.md", "docs/workflow.md", "docs/settings.md",
                   "docs/reference.md", "docs/packs.md", "docs/stores.md", "docs/evals.md", "docs/uninstall.md")
LOCAL_RUNS = ("python evals/run.py --changed main", "python -m unittest discover evals/")
DART_RULE = "mise exec -- dart test <file>"
DART_CI = "three OSes"
DART_WHOLE_RUNS = ("`mise exec -- dart test`", "`dart test`", "`mise run test`")


def problems(root):
    """Each rule a file under `root` lacks, as a message that names the file."""
    out = []
    for name in RULE_FILES:
        path = Path(root) / name
        if not path.is_file():
            out.append(f"{name} does not exist")
            continue
        text = path.read_text(encoding="utf-8")
        for needle, what in RULES:
            if needle not in text:
                out.append(f"{name} does not name {what} (`{needle}`)")
    path = Path(root) / "CLAUDE.md"
    if not path.is_file():
        out.append("CLAUDE.md does not exist")
    elif IMPORT_LINE not in path.read_text(encoding="utf-8").splitlines():
        out.append(f"CLAUDE.md does not hold the line `{IMPORT_LINE}`")
    return out


def local_runs(root):
    """Each whole-suite local run a file under `root` tells the reader to make, naming file and command."""
    out = []
    pages = sorted(p.name for p in (Path(root) / "docs").glob("*.md"))
    names = list(LOCAL_RUN_FILES) + [f"docs/{n}" for n in pages if f"docs/{n}" not in LOCAL_RUN_FILES]
    for name in names:
        path = Path(root) / name
        if not path.is_file():
            out.append(f"{name} does not exist")
            continue
        text = path.read_text(encoding="utf-8")
        for command in LOCAL_RUNS:
            if command in text:
                out.append(f"{name} tells the reader to run `{command}`")
    return out


def dart_problems(root):
    """Each Dart-rule gap in a rule file under `root`: a missing rule, or a whole-run instruction naming its line."""
    out = []
    for name in RULE_FILES:
        path = Path(root) / name
        if not path.is_file():
            out.append(f"{name} does not exist")
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        text = "\n".join(lines)
        if DART_RULE not in text:
            out.append(f"{name} does not name the single-file Dart run (`{DART_RULE}`)")
        elif DART_CI not in text:
            out.append(f"{name} does not say CI runs the Dart tests on the {DART_CI}")
        for number, line in enumerate(lines, 1):
            for command in DART_WHOLE_RUNS:
                if command in line:
                    out.append(f"{name}:{number} tells the reader to run every Dart test ({command})")
    return out


class TestAgentInstructions(unittest.TestCase):
    def test_dart_single_file_rule_in_both_files(self):
        self.assertEqual(dart_problems(ROOT), [])
        for name in RULE_FILES:
            with self.subTest(file=name), tempfile.TemporaryDirectory() as tmp:
                for f in RULE_FILES:
                    shutil.copy(ROOT / f, Path(tmp) / f)
                path = Path(tmp) / name
                path.write_text(path.read_text(encoding="utf-8").replace(DART_RULE, "dart"), encoding="utf-8")
                found = dart_problems(tmp)
                self.assertEqual(len(found), 1, found)
                self.assertTrue(found[0].startswith(name) and DART_RULE in found[0], found)

    def test_whole_dart_run_instruction_fails_naming_line(self):
        for name in RULE_FILES:
            for command in DART_WHOLE_RUNS:
                with self.subTest(file=name, command=command), tempfile.TemporaryDirectory() as tmp:
                    for f in RULE_FILES:
                        shutil.copy(ROOT / f, Path(tmp) / f)
                    path = Path(tmp) / name
                    text = path.read_text(encoding="utf-8")
                    if not text.endswith("\n"):
                        text += "\n"
                    line = len(text.splitlines()) + 1
                    path.write_text(text + f"Before a commit run {command} in cli/.\n", encoding="utf-8")
                    found = dart_problems(tmp)
                    self.assertIn(f"{name}:{line} tells the reader to run every Dart test ({command})", found)

    def test_agents_and_contributing_carry_the_rule(self):
        self.assertEqual(problems(ROOT), [])

    def test_a_file_without_the_rule_is_named(self):
        for name in (*RULE_FILES, "CLAUDE.md"):
            self.assertTrue((ROOT / name).is_file(), f"{name} does not exist")
        cases = (
            ("CONTRIBUTING.md", MAP_TEST, "the map test"),
            ("CONTRIBUTING.md", WORKFLOW, "the workflow"),
            ("AGENTS.md", MILESTONE, "the close"),
            ("CLAUDE.md", IMPORT_LINE, "# nothing"),
        )
        for name, needle, repl in cases:
            with self.subTest(file=name, dropped=needle), tempfile.TemporaryDirectory() as tmp:
                for f in (*RULE_FILES, "CLAUDE.md"):
                    shutil.copy(ROOT / f, Path(tmp) / f)
                path = Path(tmp) / name
                text = path.read_text(encoding="utf-8")
                self.assertIn(needle, text)
                path.write_text(text.replace(needle, repl), encoding="utf-8")
                found = problems(tmp)
                self.assertTrue(found, f"dropping {needle!r} from {name} was not caught")
                self.assertTrue(all(p.startswith(name) for p in found), found)

    def test_a_local_suite_run_is_named(self):
        self.assertEqual(local_runs(ROOT), [])
        for name in LOCAL_RUN_FILES:
            for command in LOCAL_RUNS:
                with self.subTest(file=name, command=command), tempfile.TemporaryDirectory() as tmp:
                    for f in LOCAL_RUN_FILES:
                        (Path(tmp) / f).parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy(ROOT / f, Path(tmp) / f)
                    path = Path(tmp) / name
                    path.write_text(path.read_text(encoding="utf-8") + f"\nRun `{command}pr-pair`.\n", encoding="utf-8")
                    found = local_runs(tmp)
                    self.assertEqual(len(found), 1, found)
                    self.assertTrue(found[0].startswith(name) and command in found[0], found)

    def test_an_unlisted_guide_page_is_scanned(self):
        with tempfile.TemporaryDirectory() as tmp:
            for f in LOCAL_RUN_FILES:
                (Path(tmp) / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT / f, Path(tmp) / f)
            (Path(tmp) / "docs" / "new-guide.md").write_text("Run `python -m unittest discover evals/pr-pair`.\n", encoding="utf-8")
            found = local_runs(tmp)
            self.assertEqual(len(found), 1, found)
            self.assertTrue(found[0].startswith("docs/new-guide.md"), found)


if __name__ == "__main__":
    unittest.main()
