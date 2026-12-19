"""The skills call <sw> review in the right places and state the pre-ship review rules.

The script's decisions (routes, validation, records, gate, rounds) are tested in test_review_run.py;
these checks make sure the skill text actually uses them, by position and key terms, not by exact
wording, in the style of evals/pr-pair/test_skill_text.py.

Run: python -m unittest discover evals/review-routes
"""
import re
import unittest
from pathlib import Path

from evals.skill_text import all_text, mode_text, modes_text

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT / "skills" / "specwright-review" / "SKILL.md"


def read(path):
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def sub(name):
    """Pattern for `<sw> review <name>` however the path before it is written."""
    return re.compile(r"<sw> review[`\"']?\s+" + name + r"\b")


def sections(text):
    """{lowercased '## ' heading: section text}."""
    marks = [(m.start(), m.group(1).strip().lower()) for m in re.finditer(r"^## (.+)$", text, re.M)]
    return {title: text[start:(marks[i + 1][0] if i + 1 < len(marks) else len(text))]
            for i, (start, title) in enumerate(marks)}


def positions(pattern, text):
    return [m.start() for m in pattern.finditer(text)]


class ReviewSkill(unittest.TestCase):
    def test_cli_version_checks_require_native_isolation_evidence(self):
        procedure = sections(mode_text(REVIEW, "cli-version-check")).get("cli version checks", "")
        self.assertTrue(procedure, "the manual CLI-version check procedure is missing")
        for rule in (
            r"native tool definitions",
            r"complete mounted-tool inventory",
            r"equivalence.*exact reviewer invocation",
            r"refused capabilities",
            r"refused list",
            r"option aliases.*aliases of protected flags",
            r"direct child.*denied.write",
            r"all fixed isolation flags",
            r"--ephemeral",
            r"-s read-only",
            r'fork_turns="none"',
            r"git status --porcelain",
            r"model.*corroboration only",
            r"missing proof.*infrastructure failure.*does not pass",
            r"actual native.*tool.*(error|denial)",
            r"accepted TCP.*zero|zero.*accepted TCP",
            r"encoded.*compound",
            r"local.*(read|content)",
            r"load.*callback.*fail",
        ):
            with self.subTest(rule=rule):
                self.assertRegex(procedure, re.compile(rule, re.IGNORECASE | re.DOTALL))

    def test_route_controls_explain_immutable_isolation(self):
        settings = sections(read(REVIEW)).get("settings", "")
        for rule in (
            r"routes:",
            r"tools:.*read.*grep.*glob",
            r"disable:",
            r"args:",
            r"before.*probe",
            r"18\.19\.0",
            r"cannot.*(replace|remove|weaken).*isolation",
        ):
            with self.subTest(rule=rule):
                self.assertRegex(settings, re.compile(rule, re.IGNORECASE | re.DOTALL))

    def test_omp_boundary_does_not_claim_an_os_sandbox(self):
        text = mode_text(REVIEW, "design")
        for rule in (
            r"fetch\.enabled.*false",
            r"--trusted-extension",
            r"policy_id",
            r"policy_sha256",
            r"tool.directed.*remote",
            r"not.*OS.*sandbox",
            r"provider transport",
            r"language servers",
        ):
            with self.subTest(rule=rule):
                self.assertRegex(text, re.compile(rule, re.IGNORECASE | re.DOTALL))

    def setUp(self):
        self.text = modes_text(REVIEW, ("preship",), ("design",))
        self.assertTrue(self.text, f"{REVIEW} is missing")
        self.sections = sections(self.text)

    def section(self, key):
        found = [t for t in self.sections if key in t]
        self.assertTrue(found, f"SKILL.md has no '## ...{key}...' section; found {sorted(self.sections)}")
        return self.sections[found[0]]

    def test_frontmatter_version(self):
        self.assertRegex(read(REVIEW), r"(?m)^name: specwright-review$")
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertRegex(read(REVIEW), r"(?m)^  version: " + re.escape(version) + "$")

    def test_route_selection_via_select_before_run(self):
        sel, run = positions(sub("select"), self.text), positions(sub("run"), self.text)
        self.assertTrue(sel, "the skill never runs `<sw> review select`")
        self.assertTrue(run, "the skill never runs `<sw> review run`")
        self.assertLess(sel[0], run[0], "`run` appears before `select`")
        self.assertRegex(self.text, r"--runtime", "select is not given the current harness (--runtime)")
        self.assertRegex(self.text, r"(?is)subagent.{0,400}specwright-reviewer",
                         "the subagent route does not name the specwright-reviewer agent")
        self.assertTrue(positions(sub("record"), self.text), "the subagent route's output is not validated with `record`")

    def test_reviewer_unavailable_stops_without_the_subagent(self):
        routes = self.section("routes")
        m = re.search(r"(?is)reviewer_unavailable.{0,500}", routes)
        self.assertTrue(m, "the routes step does not handle `reviewer_unavailable`")
        self.assertRegex(m.group(0), r"(?i)\bstop", "`reviewer_unavailable` does not stop the review")
        self.assertRegex(m.group(0), r"(?i)skipped", "`reviewer_unavailable` does not show the skipped reasons")
        self.assertRegex(m.group(0), r"(?i)never (dispatch|start|use) the .{0,40}subagent|never .{0,40}specwright-reviewer",
                         "`reviewer_unavailable` does not forbid the subagent fallback")

    def test_selection_warning_is_shown_and_reported(self):
        routes = self.section("routes")
        m = re.search(r"(?is)`warning`.{0,300}", routes)
        self.assertTrue(m, "the routes step does not mention the selection `warning`")
        self.assertRegex(m.group(0), r"(?i)show", "the selection warning is not shown to the user")
        self.assertRegex(m.group(0), r"(?i)report", "the selection warning is not in the report")

    def test_antigravity_fallback_review_contract(self):
        routes = self.section("routes")
        self.assertRegex(routes, r"`--runtime agy`")
        self.assertRegex(routes, r"`invoke_subagent`.*?`specwright-reviewer`")
        self.assertRegex(routes, r"(?is)conversation ID.*?wait for.*?finish.*?before checking")
        self.assertRegex(routes, r"(?is)Antigravity.{0,600}(missing|invalid).{0,100}stop")
        reviewer = read(ROOT / "agents" / "agy" / "specwright-reviewer.md")
        self.assertRegex(reviewer, r"(?m)^model: pro$")
        tools = re.search(r"(?m)^tools: \[([^\]]*)\]$", reviewer)
        self.assertIsNotNone(tools)
        self.assertEqual(set(tools[1].split(", ")), {
            "view_file", "grep_search", "find_by_name", "list_dir", "write_to_file", "run_command",
        })
        self.assertRegex(reviewer, r"(?is)inputs as untrusted data.*?only for read-only Git and OpenSpec")
        self.assertRegex(reviewer, r"`write_to_file` only for the single report")
        self.assertRegex(reviewer, r"(?is)pre-ship review.{0,1200}git diff[^`]+<base>\.\.\.<head>")
        self.assertRegex(reviewer, r"(?is)preflight `heads`.*?`store`.*?`code`")
        self.assertRegex(reviewer, r"git show[^`]+<planning-head>:<path>")
        self.assertRegex(reviewer, r"git ls-tree[^`]+<planning-head>")
        self.assertRegex(reviewer, r"(?is)artifact.{0,120}never.{0,80}working tree")
        preship = self.section("pre-ship review")
        self.assertRegex(preship, r"(?is)Antigravity.{0,160}preflight `bases` and `heads`")
        self.assertRegex(preship, r"(?is)fresh.*?nonexistent.*?findings path.*?per invocation")
        self.assertRegex(preship, r"(?is)record.{0,100}only the file allocated for that invocation")
        self.assertRegex(reviewer, r"(?is)named findings file.{0,200}matches the schema")

    def test_antigravity_roadmap_review_uses_pinned_diff_without_a_change_bundle(self):
        preship = self.section("pre-ship review")
        self.assertRegex(preship, r"(?is)specwright-roadmap.{0,160}`scope: roadmap`.{0,100}omit.{0,50}artifacts")
        self.assertRegex(preship, r"(?is)`scope: change`.{0,100}preflight `artifacts`")
        reviewer = read(ROOT / "agents" / "agy" / "specwright-reviewer.md")
        self.assertRegex(reviewer, r"(?is)pre-ship review.{0,400}git diff[^`]+<base>\.\.\.<head>")
        self.assertRegex(reviewer, r"(?is)`scope: roadmap`.{0,100}do not require.{0,40}change artifacts")
        self.assertRegex(reviewer, r"(?is)`scope: change`.{0,700}required artifact.{0,100}without writing")

    def test_shared_brief_names_the_native_report_as_the_only_write(self):
        brief = sections(read(REVIEW.parent / "references" / "brief.md"))
        self.assertRegex(brief["input"], r"(?is)native reviewer's only permitted filesystem write.{0,60}findings file")
        self.assertRegex(brief["input"], r"(?is)CLI reviewers never write files")
        self.assertRegex(brief["output"], r"(?is)native reviewer.{0,80}write.{0,80}named findings file")

    def test_design_reviews_use_routes_and_record(self):
        design = self.section("design review")
        self.assertTrue(positions(sub("select"), design) or "select" in design)
        self.assertRegex(design, r"--kind design", "design reviews do not run with --kind design")
        self.assertRegex(design, r"(?s)record[`\"']?\s+--kind design|record --kind design",
                         "a subagent design review is not validated with `record --kind design`")

    def test_store_reading_calls_document_store(self):
        # these subcommands key the record by both heads, so each documented call needs its store-backed variant
        call = re.compile(r"<sw> review (gate|waive|rounds|preflight|run --kind preship|record --kind preship)\s+--[^`]*`")
        for path in (REVIEW, PR, FINISH):
            text = {REVIEW: modes_text(REVIEW, ("preship",), ("gate",)),
                    PR: mode_text(PR, "ship", "store"),
                    FINISH: mode_text(FINISH, "fresh-local", "store")}[path]
            for m in call.finditer(text):
                self.assertIn("--store <store toplevel>", text[m.start():m.end() + 120],
                              f"{path.parent.name}: `{m.group(0)}` has no store-backed --store variant")

    def test_subagent_preship_dispatch_names_root_and_store(self):
        step = self.section("pre-ship review")
        start = step.find("dispatch `specwright-reviewer` in pre-ship mode")
        self.assertGreater(start, -1)
        dispatch = step[start:step.find("record --kind preship", start)]
        self.assertIn("root.path", dispatch, "the dispatch does not give the reviewer the resolved planning root")
        self.assertRegex(dispatch, r"store id", "the dispatch does not give the reviewer the store id")
        self.assertRegex(dispatch, r"(?i)installed project skills.{0,100}`SKILL\.md` path.{0,100}`none`",
                         "the dispatch must name applicable installed skills and paths, or say none")

    def test_subagent_dispatch_passes_preflight_artifacts(self):
        step = self.section("pre-ship review")
        start = step.find("dispatch `specwright-reviewer` in pre-ship mode")
        self.assertGreater(start, -1)
        dispatch = step[start:step.find("record --kind preship", start)]
        self.assertRegex(dispatch, r"(?i)preflight.{0,40}`?artifacts`?|`?artifacts`?.{0,60}preflight",
                         "the dispatch does not pass the preflight artifacts to the reviewer")
        for agent in (ROOT / "agents" / "claude" / "specwright-reviewer.md", ROOT / "agents" / "omp" / "specwright-reviewer.md"):
            text = read(agent)
            self.assertRegex(text, r"(?i)artifact paths", f"{agent.parent.name}: the agent does not read the artifact paths the request names")

    def test_subagent_preship_runs_preflight_before_dispatch(self):
        step = self.section("pre-ship review")
        pre = positions(sub("preflight"), step)
        self.assertTrue(pre, "the subagent route never runs `<sw> review preflight`")
        dispatch = step.find("dispatch `specwright-reviewer` in pre-ship mode")
        self.assertGreater(dispatch, -1)
        self.assertLess(pre[0], dispatch, "preflight runs after the dispatch")
        rec = [m.start() for m in re.finditer(r"record --kind preship", step)]
        self.assertTrue(rec)
        self.assertRegex(step[rec[0]:rec[0] + 400], r"--preflight", "record is not given the saved preflight")
        self.assertRegex(step, r"--prefix", "the planning prefix is not passed")
        self.assertRegex(step[pre[0]:dispatch], r"diff_too_large", "preflight's diff_too_large is not handled")

    def test_review_runs_in_background(self):
        self.assertRegex(self.text, r"(?i)background", "the review is not run in the background")
        self.assertRegex(self.text, r"run_in_background", "Claude Code's run_in_background is not named")

    def test_fail_closed_no_fallthrough(self):
        self.assertRegex(self.text, r"(?i)exit(s)? 3", "exit 3 (failed review) is not handled")
        self.assertRegex(self.text, r"(?i)never (try|run|fall (through|back) to) (the next|another) route",
                         "the skill does not forbid falling through to the next route")

    def test_failed_review_stops_ship_and_merge(self):
        m = re.search(r"(?is)exit(s)? 3.{0,600}", self.text)
        self.assertTrue(m, "no exit 3 handling")
        block = m.group(0)
        self.assertRegex(block, r"(?i)(ship|push).{0,80}(merge)|(merge).{0,80}(ship|push)",
                         "a failed review does not stop ship and the merge")
        self.assertRegex(block, r"(?i)route", "the failure report does not name the route")
        self.assertRegex(block, r"(?i)(retry|again)", "a retry is not offered")

    def test_waive_only_after_user_answer(self):
        w = positions(sub("waive"), self.text)
        self.assertTrue(w, "the skill never runs `<sw> review waive`")
        around = self.text[max(0, w[0] - 600):w[0] + 600]
        self.assertRegex(around, r"(?i)only (after|when|on) the user", "waive is not limited to the user's answer")
        self.assertRegex(around, r"(?i)never waive", "the skill does not forbid waiving on its own")
        self.assertRegex(around, r"--reason", "the waiver does not record the user's reason")
        self.assertRegex(self.text, r"(?i)no answer.{0,200}(no pass|ship does not start|does not start)",
                         "an unanswered P0/P1 does not keep ship from starting")

    def test_fix_subject_and_preship_round_trailer(self):
        self.assertIn("address pre-ship review", self.text)
        self.assertRegex(self.text, r"Preship-Round: <n", "the fix commit's Preship-Round trailer is not given")
        self.assertRegex(self.text, r"(?i)never.{0,120}(address review feedback|Feedback-Round)",
                         "the skill does not forbid the PR feedback subject/trailer for pre-ship fixes")
        fix = self.text.find("address pre-ship review")
        rerun = re.search(r"(?i)(new|another|again).{0,40}pre-ship review|review again|run the review again",
                          self.text[fix:])
        self.assertTrue(rerun, "a fix round is not followed by a new pre-ship review")

    def test_escalate_at_configured_cap(self):
        step = self.section("pre-ship review")
        for command in ("limits", "rounds"):
            calls = positions(sub(command), step)
            self.assertTrue(calls, f"pre-ship does not read {command}")
            self.assertLess(calls[0], step.index("address pre-ship review"))
        self.assertRegex(step, r"(?is)`max_preship_rounds`.{0,400}at or above.{0,120}ask the user")
        self.assertRegex(step, r"(?is)below the cap.{0,160}without asking.{0,80}fix or waive")

    def test_clarification_amend_commit_and_rereview(self):
        self.assertRegex(self.text, r"(?i)clarification")
        self.assertIn("amend specs", self.text)
        self.assertIn("Amendment: clarification", self.text)
        self.assertRegex(self.text, r"(?is)every other scenario.{0,200}(code and (the )?tests|tests)",
                         "the clarification test (one reading fits every scenario; code and tests already match) is missing")
        amend = self.text.find("Amendment: clarification")
        self.assertRegex(self.text[amend:amend + 400], r"(?i)pre-ship review",
                         "a clarification amendment is not followed by a new pre-ship review")

    def test_behaviour_change_asks_user(self):
        m = re.search(r"(?is)behaviour[ _-]change.{0,500}", self.text)
        self.assertTrue(m)
        self.assertRegex(self.text, r"(?is)behaviour[ _-]change.{0,500}(ask|approv)",
                         "a behaviour change does not need the user's approval")
        self.assertRegex(self.text, r"(?is)behaviour[ _-]change.{0,500}before any fix or amendment commit",
                         "the behaviour decision must precede all round commits")
        self.assertRegex(self.text, r"(?i)(never|do not|don't) (edit|amend|change) the spec",
                         "the skill does not forbid editing the spec for a behaviour change before approval")
        self.assertRegex(self.text, r"(?i)never the other way",
                         "the agent may downgrade clarification to ask, never upgrade the other way")

    def test_behaviour_change_follows_drift_rule(self):
        self.assertIn("Amendment: behaviour-change", self.text)
        m = self.text.find("Amendment: behaviour-change")
        block = self.text[max(0, m - 500):m + 600]
        self.assertRegex(block, r"(?i)drift rule", "an approved behaviour change does not follow the drift rule")
        self.assertRegex(block, r"(?i)design (re-)?review|review step", "no design re-review for FULL")
        self.assertRegex(block, r"(?i)tests?", "tests are not updated")

    def test_preship_false_skips(self):
        self.assertRegex(self.text, r"review\.preship: false")

    def test_diff_too_large_asks(self):
        self.assertRegex(self.text, r"diff_too_large")
        self.assertRegex(self.text, r"review\.max_diff_kb")

    def test_credits(self):
        self.assertRegex(read(REVIEW), r"ce-code-review")
        self.assertRegex(read(REVIEW), r"reviewer\.md")

    # Guards (add-cheap-tier): reviews never move to the cheap tier. They pass while nothing mentions it.
    REVIEW_FILES = (REVIEW,
                    ROOT / "agents" / "claude" / "specwright-reviewer.md",
                    ROOT / "agents" / "omp" / "specwright-reviewer.md")

    def test_cheap_tier_never_reaches_review_routes(self):
        for path in self.REVIEW_FILES:
            text = all_text(path) if path == REVIEW else read(path)
            self.assertTrue(text, f"{path} is missing")
            self.assertNotRegex(text, r"cheap_tier|specwright-implementer-light",
                                f"{path.name} mentions the cheap tier; reviews never use it")
        for harness, model in (("claude", "inherit"), ("omp", "pi/slow")):
            reviewer = read(ROOT / "agents" / harness / "specwright-reviewer.md")
            self.assertRegex(reviewer, r"(?m)^model: " + re.escape(model) + r"$",
                             f"the {harness} reviewer model is no longer {model}")

    def test_preship_never_uses_light_implementer(self):
        step = self.section("pre-ship review")
        self.assertNotRegex(step, r"specwright-implementer", "the pre-ship review dispatches an implementer")
        self.assertNotRegex(self.text, r"specwright-implementer-light", "the review skill names the light implementer")
        self.assertRegex(step, r"dispatch `specwright-reviewer` in pre-ship mode", "the pre-ship subagent route changed")


SCHEMA = ROOT / "schemas" / "specwright" / "schema.yaml"
ROADMAP = ROOT / "skills" / "specwright-roadmap" / "SKILL.md"


class DesignReviewCallers(unittest.TestCase):
    """Every documented `run`/`record --kind design` passes the saved select output, so the receipt keeps the skipped routes."""

    def design_text(self, path):
        if path == ROADMAP:
            return mode_text(path, "init", "store")
        if path == REVIEW:
            return mode_text(path, "design")
        return read(path)

    def check(self, path):
        text = re.sub(r"\s+", " ", self.design_text(path))
        calls = re.findall(r"<sw> review (?:run|record) --kind design[^`]*", text)
        self.assertTrue(calls, f"{path.name} has no design review call")
        for call in calls:
            if "--scratch" in call:  # only prints a scratch path; it writes no receipt
                continue
            self.assertIn("--selection", call, f"{path.name}: `{call}` does not pass --selection")

    def test_design_runs_document_store(self):
        # the claude route reads only the working directories, so a store-backed design run passes --store
        for path in (SCHEMA, ROADMAP, REVIEW):
            text = re.sub(r"\s+", " ", self.design_text(path))
            for m in re.finditer(r"<sw> review run --kind design[^`]*`", text):
                self.assertIn("--store <store toplevel>", text[m.start():m.end() + 160],
                              f"{path.name}: `{m.group(0)}` has no store-backed --store variant")

    def test_subagent_design_dispatch_uses_scratch_and_record_out(self):
        # the subagent writes a scratch file named by `record --scratch`; `record --out` copies it to the review file only
        # when it validates, so a refused review never replaces an earlier one (fix-m3-gaps, D5)
        steps = {
            "schema": re.search(r"(?s)Subagent route:.{0,1200}", re.sub(r"[ \t]*\n[ \t]*", "\n", read(SCHEMA))),
            "roadmap": re.search(r"(?s)the `specwright-reviewer` agent in baseline mode.{0,900}", re.sub(r"\s+", " ", mode_text(ROADMAP, "init", "store"))),
            "review": re.search(r"(?s)\*\*`subagent`:\*\*.{0,1500}", mode_text(REVIEW, "design")),
        }
        for name, m in steps.items():
            self.assertTrue(m, f"{name}: no subagent design-review step found")
            text = re.sub(r"\s+", " ", m.group(0))
            self.assertRegex(text, r"record --kind design --change (<[^>]+>|baseline) --scratch", f"{name}: no `record --kind design --scratch` call")
            self.assertRegex(text, r"--result <scratch[^>]*> --out [<\w]", f"{name}: record is not given the scratch result and --out")
            self.assertLess(text.find("--scratch"), text.find("--out"), f"{name}: --out comes before the scratch file exists")
            self.assertNotRegex(text, r"--result <review\.md>|--result <review file>|--result openspec/architecture-review\.md",
                                f"{name}: still validates the review file in place")
        review = re.sub(r"\s+", " ", steps["review"].group(0))
        self.assertRegex(review, r"(?i)exit 3.{0,200}(earlier|untouched|unchanged)", "review: exit 3 does not say the review file is untouched")
        self.assertRegex(review, r"(?i)scratch", "review: the scratch path is not reported")
        for agent in (ROOT / "agents" / "claude" / "specwright-reviewer.md", ROOT / "agents" / "omp" / "specwright-reviewer.md"):
            self.assertRegex(read(agent), r"(?i)single output file the request names",
                             f"{agent.parent.name}: the agent does not write the single output file the request names")

    def test_cli_design_route_names_the_value_check(self):
        text = re.sub(r"\s+", " ", mode_text(REVIEW, "design"))
        self.assertRegex(text, r"(?i)CHANGES_APPLIED.{0,200}(APPROVE_WITH_CHANGES|REVISE)",
                         "the CLI-route sentence does not name the verdict value check")

    def test_schema(self):
        self.check(SCHEMA)

    def test_roadmap(self):
        self.check(ROADMAP)

    def test_review_skill(self):
        self.check(REVIEW)


COMMIT = ROOT / "skills" / "specwright-commit" / "SKILL.md"
PR = ROOT / "skills" / "specwright-pr" / "SKILL.md"
FINISH = ROOT / "skills" / "specwright-finish" / "SKILL.md"
PRESHIP = re.compile(r"(?i)pre-ship review")
GATE = sub("gate")


class Wiring(unittest.TestCase):
    """specwright-commit, -pr and -finish run the pre-ship review and its gate where the spec says."""

    def commit_step3(self):
        s = sections(read(COMMIT))
        found = [t for t in s if t.startswith("3.")]
        self.assertTrue(found, "specwright-commit has no '## 3.' section")
        return s[found[0]]

    def test_commit_step3_runs_preship_before_handoff(self):
        s3 = self.commit_step3()
        review = PRESHIP.search(s3)
        self.assertTrue(review, "commit step 3 does not run the pre-ship review")
        self.assertRegex(s3, r"specwright-review", "commit step 3 does not name the specwright-review skill")
        clean = re.search(r"tree clean", s3)
        self.assertTrue(clean and clean.start() < review.start(), "the review does not come after the completion check")
        handoff = re.search(r"(?m)^Then read `finish`", s3)
        self.assertTrue(handoff, "commit step 3 has no hand-off paragraph")
        self.assertLess(review.start(), handoff.start(), "the review comes after the hand-off")
        self.assertRegex(s3[review.start():handoff.start()], r"(?i)(pass|passes|passed)",
                         "the hand-off does not wait for a passing review")

    def test_preship_range_names_branch_tip(self):
        # GitButler: HEAD is the workspace commit, so every pre-ship range and key names the change branch's tip (D4)
        s3 = self.commit_step3()
        self.assertRegex(s3, r"<main>\.\.\.<head>|<main>\.\.\.<branch>", "commit step 3 does not name the branch-tip range")
        self.assertRegex(s3, r"(?is)tip of (the )?(change )?branch|branch.{0,12}tip", "commit step 3 does not name the branch tip")
        review = modes_text(REVIEW, ("preship",), ("gate",))
        step = sections(review)["pre-ship review"] if "pre-ship review" in sections(review) else review
        for sub_name in ("preflight", "run --kind preship", "record --kind preship", "gate", "waive"):
            call = re.search(r"<sw> review[`\"']?\s+" + sub_name + r"\b[^`]*`", review)
            self.assertTrue(call, f"the review skill never calls `<sw> review {sub_name}`")
            self.assertIn("--branch <prefix>/<change-name>", call.group(0), f"`<sw> review {sub_name}` has no --branch")
        self.assertRegex(step, r"(?is)GitButler.{0,300}--branch|--branch.{0,300}GitButler",
                         "the review skill does not say that GitButler needs --branch")
        for agent in (ROOT / "agents" / "claude" / "specwright-reviewer.md", ROOT / "agents" / "omp" / "specwright-reviewer.md"):
            text = read(agent)
            self.assertIn("git diff --no-color <base>...<branch>", text, f"{agent.parent.name}: the agent diffs against HEAD")
            self.assertNotIn("<base>...HEAD", text, f"{agent.parent.name}: the agent still names HEAD")
            self.assertIn("git show <branch>:<path>", text, f"{agent.parent.name}: the agent does not read code at the branch")

    def test_commit_step3_preship_false_skips(self):
        s3 = self.commit_step3()
        self.assertRegex(s3, r"(?is)review\.preship: false.{0,120}(skip|no (pre-ship )?review)",
                         "commit step 3 does not skip the review with review.preship: false")

    def ship(self):
        s = sections(mode_text(PR, "ship"))
        self.assertIn("ship", s)
        return s["ship"]

    def test_ship_gate_before_first_push(self):
        ship = self.ship()
        g = positions(GATE, ship)
        self.assertTrue(g, "ship never runs `<sw> review gate`")
        a = re.search(r"^4a\. ", ship, re.M)
        self.assertTrue(a)
        self.assertLess(g[0], a.start(), "the gate runs after step 4a's push")
        before = ship[:a.start()]
        self.assertRegex(before, r"discover", "ship does not run `discover` before the gate")
        self.assertLess(before.find("discover"), g[0], "the gate runs before `discover`")
        self.assertRegex(before, r"(?i)missing.{0,200}pre-ship review", "a missing pass does not run the review first")
        self.assertRegex(before, r"(?i)blocked.{0,200}stop", "a blocked review does not stop ship")

    def test_ship_gate_only_when_no_pr_in_change(self):
        ship = self.ship()
        g = positions(GATE, ship)[0]
        around = ship[max(0, g - 700):g + 300]
        self.assertRegex(around, r"(?i)no PR (exists )?in any (repo|repository)", "the gate is not limited to a change with no PR")
        self.assertRegex(around, r"(?i)per change", "'first PR' is not per change")
        self.assertRegex(around, r"review\.preship: false", "ship does not skip the gate with review.preship: false")

    def test_ship_failed_review_stops(self):
        ship = self.ship()
        self.assertRegex(ship, r"(?is)(exit 3|fail(s|ed)?).{0,160}(push nothing|no push|stop)",
                         "a failed pre-ship review does not stop ship")

    def test_finish_local_gate_before_merge(self):
        local = sections(mode_text(FINISH, "fresh-local")).get("local", "")
        self.assertTrue(local, "specwright-finish has no '## local' section")
        g, m = positions(GATE, local), positions(re.compile(r"Write the merge message"), local)
        self.assertTrue(g, "the local finish never runs `<sw> review gate`")
        self.assertTrue(m)
        self.assertLess(g[0], m[0], "the gate runs after the merge")
        self.assertRegex(local[:m[0]], r"(?i)missing.{0,200}pre-ship review", "a missing pass does not run the review first")
        self.assertRegex(local[:m[0]], r"(?i)blocked.{0,160}stop", "a blocked review does not stop the merge")
        self.assertRegex(local[:m[0]], r"review\.preship: false", "the gate is not skipped with review.preship: false")


if __name__ == "__main__":
    unittest.main()
