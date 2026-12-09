"""Check the routing contract on shipped skills and small isolated route fixtures."""
import tempfile
import unittest
from pathlib import Path

from evals.skill_text import HARD_RULES_LIMIT, SkillText, check_budget, check_commit_routes, unrouted

SKILLS = Path(__file__).resolve().parents[2] / "skills"
MODES = {
    "branch": ("create",),
    "finish": ("fresh-local", "fresh-pr", "resume", "cleanup"),
    "pr": ("ship", "watch", "feedback", "cleanup"),
    "release": ("bump", "prepare", "notes", "publish", "backfill"),
    "review": ("design", "preship", "cli-version-check", "gate", "archive-only"),
    "roadmap": ("init", "next", "close", "status", "pack"),
}
PLANNING = ("branch", "commit", "finish", "pr", "roadmap")
STORE_REF = "specwright-branch/references/planning-repo.md"


def shipped(name, root=SKILLS):
    return SkillText(root / f"specwright-{name}" / "SKILL.md")


class ShippedRouting(unittest.TestCase):
    def test_modes_route_their_own_procedure(self):
        for name, modes in MODES.items():
            with self.subTest(skill=name):
                skill = shipped(name)
                for mode in modes:
                    own = skill.entry.parent / "references" / f"{mode}.md"
                    self.assertIn(own, skill.files(mode))
                    for other in modes:
                        shared = ((name, mode, other) in {("roadmap", "next", "status"),
                                                          ("roadmap", "close", "status"),
                                                          ("release", "backfill", "publish")})
                        if other != mode and not shared:
                            self.assertNotIn(own.with_name(f"{other}.md"), skill.files(mode))
                skill.check_hard_rules()
        shipped("commit").check_hard_rules()
        self.assertEqual(unrouted(shipped(name) for name in (*MODES, "commit")), [])

    def test_store_route_uses_one_installed_file(self):
        for name in PLANNING:
            with self.subTest(skill=name):
                skill = shipped(name)
                for mode in MODES.get(name, ("apply",)):
                    self.assertIn(SKILLS / STORE_REF, skill.files(mode, conditions=("store",)))

    def test_local_modes_skip_the_store_reference(self):
        for name in PLANNING:
            with self.subTest(skill=name):
                for mode in MODES.get(name, ("apply",)):
                    self.assertNotIn(SKILLS / STORE_REF, shipped(name).files(mode))

    def test_commit_uses_conditional_routes(self):
        commit = shipped("commit")
        group, reconcile = (commit.entry.parent / "references" / f"{name}.md" for name in ("group", "reconcile"))
        check_commit_routes(commit)
        self.assertEqual(commit.files("apply"), (commit.entry,))
        self.assertEqual(set(commit.files("apply", conditions=("group",))), {commit.entry, group, reconcile})
        store_paths = set(commit.files("apply", conditions=("store",)))
        self.assertIn(reconcile, store_paths)
        self.assertIn(SKILLS / STORE_REF, store_paths)
        self.assertNotIn(group, store_paths)

    def test_finish_resume_loads_archive_checks(self):
        skill = shipped("finish")
        refs = {path.name for path in skill.files("resume")}
        self.assertIn("steps.md", refs)
        self.assertNotIn("fresh-local.md", refs)
        self.assertNotIn("fresh-pr.md", refs)

    def test_finish_fresh_store_loads_first_parent_merge_evidence(self):
        skill = shipped("finish")
        proof = skill.entry.parent / "references" / "merge-evidence.md"
        self.assertIn(proof, skill.files("resume"))
        for mode in ("fresh-local", "fresh-pr"):
            with self.subTest(mode=mode):
                refs = skill.files(mode, conditions=("store",))
                self.assertIn(proof, refs)
                self.assertNotIn(skill.entry.parent / "references" / "resume.md", refs)
                self.assertNotIn(proof, skill.files(mode))

    def test_roadmap_close_and_init_share_the_review_when_needed(self):
        skill = shipped("roadmap")
        review = skill.entry.parent / "references" / "baseline-review.md"
        self.assertIn(review, skill.files("init"))
        self.assertIn(review, skill.files("close", conditions=("adr-review",)))
        self.assertNotIn(review, skill.files("close"))

    def test_roadmap_next_loads_the_store_gate_only_in_a_store(self):
        skill = shipped("roadmap")
        gate = skill.entry.parent / "references" / "project-store.md"
        self.assertIn(gate, skill.files("next", conditions=("store",)))
        self.assertNotIn(gate, skill.files("next"))

    def test_release_backfill_loads_the_publish_procedure(self):
        skill = shipped("release")
        refs = {path.name for path in skill.files("backfill")}
        self.assertIn("publish.md", refs)
        self.assertNotIn("prepare.md", refs)

    def test_repo_local_activation_budgets(self):
        cases = [
            ("pr", "ship", None, 42_000), ("pr", "watch", None, 42_000),
            *(("pr", "feedback", phase, 24_000) for phase in ("fresh", "resume", "limit")),
            ("roadmap", "status", None, 7_000), ("roadmap", "next", None, 14_000),
            ("finish", "fresh-local", None, 18_000), ("finish", "fresh-pr", None, 18_000),
        ]
        for name, mode, phase, limit in cases:
            with self.subTest(skill=name, mode=mode, phase=phase):
                exclude = {"store", "gitbutler"}
                if phase:
                    exclude |= {"fresh", "resume", "limit"} - {phase}
                check_budget(shipped(name), mode, limit, exclude=exclude)


class RouteFixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / "skills"
        self.skill = self.root / "specwright-commit"

    def file(self, rel, content=""):
        path = self.skill / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
        return path

    def entry(self, *rows, rules="Stop."):
        return self.file("SKILL.md", "## Hard rules\n" + rules + "\n## Routing\n\n"
                         "| Mode | Reference | When |\n|---|---|---|\n" + "\n".join(rows) + "\n")

    def test_missing_target_names_route(self):
        entry = self.entry("| apply/group | [Group](references/group.md) | Group mode. |")
        with self.assertRaisesRegex(ValueError, r"SKILL\.md.*apply/group.*references/group\.md"):
            SkillText(entry)

    def test_unrouted_file_is_named(self):
        entry = self.entry("| apply/group | [Group](references/group.md) | Group mode. |")
        self.file("references/group.md")
        orphan = self.file("references/orphan.md")
        self.assertEqual(unrouted([SkillText(entry)]), [orphan])

    def test_plain_apply_rejects_group_and_reconcile(self):
        for name in ("group", "reconcile"):
            self.file(f"references/{name}.md")
            for selector in ("apply", "*"):
                with self.subTest(name=name, selector=selector):
                    entry = self.entry(f"| {selector} | [Mode](references/{name}.md) | Always. |")
                    with self.assertRaisesRegex(ValueError, rf"SKILL\.md:\d+.*references/{name}\.md"):
                        check_commit_routes(SkillText(entry))

    def test_hard_rules_exact_limit(self):
        self.file("references/group.md")
        entry = self.entry("| apply/group | [Group](references/group.md) | Group mode. |",
                           rules="é" * (HARD_RULES_LIMIT // 2 - 1) + "x")
        SkillText(entry).check_hard_rules()

    def test_hard_rules_over_limit(self):
        self.file("references/group.md")
        entry = self.entry("| apply/group | [Group](references/group.md) | Group mode. |",
                           rules="é" * (HARD_RULES_LIMIT // 2))
        with self.assertRaisesRegex(ValueError, r"SKILL\.md.*4097.*4096"):
            SkillText(entry).check_hard_rules()

    def test_all_applicable_files_count_once(self):
        primary = self.file("references/group.md", "é\r\n")
        helper = self.file("references/helper.md", "abc\n")
        self.file("references/store.md", "not loaded\n")
        entry = self.entry("| apply | [Main](references/group.md) | Start. |",
                           "| apply/new-condition | [Helper](references/helper.md) | Additional check. |",
                           "| */new-condition | [Helper](references/helper.md) | Same check. |",
                           "| apply/store | [Store](references/store.md) | Separate repo. |")
        measured = check_budget(SkillText(entry), "apply", entry.stat().st_size + 7, exclude={"store"})
        self.assertEqual(measured, {entry: entry.stat().st_size, primary: 3, helper: 4})

    def test_budget_failure_lists_file_sizes(self):
        self.file("references/group.md", "abc\n")
        entry = self.entry("| apply | [Group](references/group.md) | Apply. |")
        with self.assertRaisesRegex(ValueError, r"(?s)SKILL\.md.*apply.*limit.*group\.md.*4"):
            check_budget(SkillText(entry), "apply", entry.stat().st_size + 3)

    def test_malformed_and_escaping_rows_are_refused(self):
        for cell in ("text", "[Escape](../../outside.md)", "[Absolute](/references/group.md)",
                     "[Sibling](../specwright-review/references/brief.md)"):
            with self.subTest(cell=cell):
                entry = self.entry(f"| apply | {cell} | Read. |")
                with self.assertRaisesRegex(ValueError, r"SKILL\.md:\d+.*apply"):
                    SkillText(entry)

    def test_duplicate_row_is_refused(self):
        self.file("references/group.md")
        row = "| apply/group | [Group](references/group.md) | Group mode. |"
        with self.assertRaisesRegex(ValueError, r"SKILL\.md:\d+.*duplicate.*apply/group"):
            SkillText(self.entry(row, row))


if __name__ == "__main__":
    unittest.main()
