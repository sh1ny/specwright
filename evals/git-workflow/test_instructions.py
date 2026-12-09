"""The delivered agent, schema, skill and README text carries the rules of fix-agent-skills-and-subjects.

These checks assert where a rule sits and its key terms, not exact wording, in the style of
evals/pr-pair/test_skill_text.py. They prove the rule is in the instructions, not that a live agent
follows it; branch-state and stop paths are covered by the agent evals in evals.json.

Run: python -m unittest discover evals/git-workflow -p "test_instructions.py"
"""
import re
import tomllib
import unittest
from pathlib import Path

from evals.skill_text import all_text, mode_text, modes_text

ROOT = Path(__file__).resolve().parents[2]
CLAUDE_AGENTS = [ROOT / "agents" / "claude" / f"specwright-{n}.md" for n in ("implementer", "reviewer")]
OMP_AGENTS = [ROOT / "agents" / "omp" / f"specwright-{n}.md" for n in ("implementer", "reviewer")]
AGY_AGENTS = [ROOT / "agents" / "agy" / f"specwright-{n}.md"
              for n in ("implementer", "implementer-light", "reviewer")]
CODEX_AGENTS = [ROOT / "agents" / "codex" / f"specwright-{n}.toml"
                for n in ("implementer", "implementer-light")]
SCHEMA = ROOT / "schemas" / "specwright" / "schema.yaml"
ROADMAP = ROOT / "skills" / "specwright-roadmap" / "SKILL.md"
README = ROOT / "README.md"
INSTALL = ROOT / "docs" / "install.md"
WORKFLOW = ROOT / "docs" / "workflow.md"
SETTINGS = ROOT / "docs" / "settings.md"
REFERENCE = ROOT / "docs" / "reference.md"
PACKS = ROOT / "docs" / "packs.md"
STORES = ROOT / "docs" / "stores.md"
EVALS = ROOT / "docs" / "evals.md"
UNINSTALL = ROOT / "docs" / "uninstall.md"
GUIDES = (README, INSTALL, WORKFLOW, SETTINGS, REFERENCE, PACKS, STORES, EVALS, UNINSTALL)
CONTRIBUTING = ROOT / "CONTRIBUTING.md"
COMMIT = ROOT / "skills" / "specwright-commit" / "SKILL.md"


def read(p):
    return p.read_text(encoding="utf-8")


def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return (m.group(1), text[m.end():]) if m else ("", text)


def paragraphs(text):
    """Blank-line separated blocks; list items stay with their block."""
    return [p for p in re.split(r"\n\s*\n", text) if p.strip()]


def find_block(text, *patterns):
    """First paragraph matching every pattern (case-insensitive), or None."""
    for p in paragraphs(text):
        if all(re.search(pat, p, re.I | re.S) for pat in patterns):
            return p
    return None


def section(text, heading_re):
    """Text from a markdown heading matching heading_re up to the next heading of the same or higher level."""
    m = re.search(r"^(#+) " + heading_re + r".*$", text, re.M | re.I)
    if not m:
        return None
    level = len(m.group(1))
    nxt = re.search(r"^#{1,%d} " % level, text[m.end():], re.M)
    return text[m.start(): m.end() + nxt.start()] if nxt else text[m.start():]


def schema_block(key):
    """The YAML block for a top-level-ish key (`apply:`, `- id: review`) up to the next block at its indent."""
    text = read(SCHEMA)
    m = re.search(r"^(\s*)" + key + r".*$", text, re.M)
    assert m, f"schema.yaml has no {key}"
    indent = len(m.group(1))
    nxt = re.search(r"^\s{0,%d}\S" % indent, text[m.end() + 1:], re.M)
    return text[m.start(): m.end() + 1 + nxt.start()] if nxt else text[m.start():]


def step(text, label):
    """`Step N - ...` paragraph of the install prompt, up to the next step."""
    m = re.search(r"^" + label + r"\b.*?(?=^Step \d+ |^```)", text, re.M | re.S)
    return m.group(0) if m else None


# Loading a named skill: the agent loads/invokes each skill the packet or request names.
LOAD_NAMED = r"(load|invoke)\w*\b.{0,80}\bskill.{0,80}\b(packet|request)\b.{0,40}\bnames?\b|\bskill.{0,60}\b(packet|request)\b.{0,20}\bnames?\b.{0,120}\b(load|invoke)"
NEW_SESSION = r"\bnew (agent )?session\b|session (started|that starts) after"


class AgentDelegation(unittest.TestCase):
    def test_claude_agents_list_skill_and_load_named_skills(self):
        for p in CLAUDE_AGENTS:
            fm, body = frontmatter(read(p))
            tools = re.search(r"^tools:\s*(.*)$", fm, re.M)
            self.assertTrue(tools, f"{p.name}: no tools line")
            self.assertIn("Skill", [t.strip() for t in tools.group(1).split(",")], f"{p.name}: tools lack Skill")
            block = find_block(body, LOAD_NAMED, r"`Skill`")
            self.assertTrue(block, f"{p.name}: no rule to load each named skill with `Skill`")
            self.assertRegex(block, r"(?i)before\b", f"{p.name}: named skills are not loaded before working")

    def test_omp_agents_read_the_given_skill_path(self):
        for p in OMP_AGENTS:
            fm, body = frontmatter(read(p))
            self.assertRegex(fm, r"(?m)^tools:.*\bread\b", f"{p.name}: tools lack read")
            block = find_block(body, LOAD_NAMED, r"`read`", r"SKILL\.md", r"\bpath\b")
            self.assertTrue(block, f"{p.name}: no rule to `read` the SKILL.md path each named skill comes with")
            self.assertNotRegex(block, r"\.claude/skills/<", f"{p.name}: reads a fixed skills path, not the given one")

    def test_antigravity_agents_read_the_given_skill_path(self):
        for path in AGY_AGENTS:
            with self.subTest(agent=path.name):
                self.assertTrue(path.is_file(), f"{path} is missing")
                fm, body = frontmatter(read(path))
                self.assertRegex(fm, r"(?m)^tools:.*\bview_file\b")
                block = find_block(body, LOAD_NAMED, r"`view_file`", r"`SKILL\.md`", r"\bpath\b")
                self.assertTrue(block, f"{path.name}: no rule to read the named skill path")
                self.assertRegex(block, r"(?i)\bbefore\b")
                self.assertNotRegex(block, r"\.agents/skills|\.gemini/config/skills")

    def test_agents_never_invoke_specwright_skills(self):
        for p in CLAUDE_AGENTS + OMP_AGENTS + AGY_AGENTS:
            _, body = frontmatter(read(p))
            self.assertTrue(find_block(body, r"\bonly\b.{0,60}\bskills?\b.{0,80}\bnames?\b|\bonly the skills\b"),
                            f"{p.name}: does not limit loading to the named skills")
            self.assertTrue(find_block(body, r"\bnever\b.{0,60}`specwright-\*`"),
                            f"{p.name}: does not forbid invoking `specwright-*` workflow skills")

    def test_agents_report_unloaded_skills(self):
        for p in CLAUDE_AGENTS + OMP_AGENTS + AGY_AGENTS:
            _, body = frontmatter(read(p))
            self.assertTrue(find_block(body, r"\breport\w*\b.{0,120}\bskill.{0,80}\b(could not|couldn't|not) (be )?load",
                                       ) or find_block(body, r"\bskill.{0,80}\b(could not|couldn't|not) (be )?load.{0,120}\breport"),
                            f"{p.name}: no rule to report a named skill that could not be loaded")
        for p in (CLAUDE_AGENTS[0], OMP_AGENTS[0]):
            _, body = frontmatter(read(p))
            report = body[body.find("Report, in this shape"):]
            self.assertRegex(report, r"(?m)^- Skills:", f"{p.name}: the report shape has no Skills line")

    def test_codex_role_reads_only_packet_skills(self):
        body = tomllib.loads(read(CODEX_AGENTS[0]))["developer_instructions"]
        rule = find_block(body, LOAD_NAMED, r"`SKILL\.md`", r"\bpath\b")
        self.assertIsNotNone(rule)
        self.assertRegex(rule, r"(?i)before working")
        self.assertRegex(rule, r"(?i)only the skills the packet names")
        self.assertRegex(rule, r"(?i)report any named skill.*could not be loaded")
        self.assertRegex(rule, r"(?i)never invoke.*`specwright-\*`")
        self.assertIn("Do not commit, push, tick checkboxes", body)

    def test_reviewer_fallback_requires_the_running_harness(self):
        review = mode_text(ROOT / "skills" / "specwright-review" / "SKILL.md", "design")
        fallback = flat(find_block(review, r"`subagent`.*dispatch") or "")
        self.assertRegex(fallback, r"native.*`specwright-reviewer`.*by name")
        self.assertRegex(fallback, r"running harness")
        self.assertRegex(fallback, r"stop.*another harness|another harness.*stop")
        self.assertRegex(fallback, r"external worker")
        self.assertRegex(review, r"(?i)in Codex, if no compatible fallback is installed.*enable cross-model review")

    def test_schema_packets_and_review_requests_name_skills_or_none(self):
        apply = schema_block("apply:")
        deleg = apply[apply.find("DELEGATION"):]
        deleg = deleg[: deleg.find("\n\n")]
        for name, block in (("apply DELEGATION", deleg),
                            ("design review", schema_block("- id: review")),
                            ("roadmap init step 5", mode_step("init", 5))):
            self.assertRegex(block, r"(?is)\bskills?\b.{0,160}`SKILL\.md`.{0,120}\bpath|\bskills?\b.{0,120}\bpath.{0,80}`SKILL\.md`",
                             f"{name}: does not name skills with their installed SKILL.md path")
            self.assertRegex(block, r"(?is)\bskills?\b.{0,300}`none`", f"{name}: no `none` when no skill applies")

    def test_design_reviews_use_review_routes(self):
        review = schema_block("- id: review")
        self.assertNotRegex(review, r"(?i)author on\s+Claude\s*→\s*`codex`", "the review step still has the hardcoded pairing")
        self.assertNotRegex(review, r"(?i)read its current flags", "the agent still builds the reviewer command line")
        for name, block in (("design review", review), ("roadmap init step 5", mode_step("init", 5))):
            self.assertRegex(block, r"specwright-review", f"{name}: does not use the specwright-review routes")
            self.assertRegex(block, r"<sw> review select", f"{name}: no route selection")
            self.assertRegex(block, r"(?s)run\s+--kind\s+design", f"{name}: a CLI route is not run through `<sw> review`")
            self.assertRegex(block, r"(?s)record\s+--kind\s+design", f"{name}: a subagent review is not validated")
        self.assertRegex(review, r"(?i)never try the next route", "an invalid review falls through to another route")
        self.assertRegex(review, r"review\.cross_model: false", "cross_model false no longer means the agent only")

    def test_reviewer_agents_have_preship_mode(self):
        for p in [*CLAUDE_AGENTS[1:], ROOT / "agents" / "omp" / "specwright-reviewer.md"]:
            text = read(p)
            self.assertRegex(text, r"(?m)^description:.*pre-ship", f"{p.name}: description has no pre-ship mode")
            self.assertRegex(text, r"(?i)for a pre-ship review", f"{p.name}: no pre-ship mode")
            self.assertRegex(text, r"(?is)pre-ship review.{0,900}findings file.{0,400}schema", f"{p.name}: no findings file output")

    def test_antigravity_install_prompt_targets(self):
        text = read(INSTALL)
        targets = flat(step(text, "Step 2") or "")
        update = flat(step(text, "Step 4") or "")
        self.assertRegex(targets, r"Antigravity.{0,100}`\.agents/skills/`.{0,50}`\.agents/agents/`")
        self.assertRegex(targets, r"`~/\.gemini/config/skills/`.{0,40}`~/\.gemini/config/agents/`")
        self.assertRegex(targets, r"(?i)Antigravity.{0,220}in-repo.{0,65}skill.{0,65}user-level")
        self.assertRegex(targets, r"(?i)(once|one target).{0,80}\.agents/skills/|\.agents/skills/.{0,80}(once|one target)")
        self.assertIn("openspec init --tools antigravity", targets)
        self.assertIn("--agents agy=<dir>", update)

    def test_codex_install_targets_are_native(self):
        text = read(INSTALL)
        targets = flat(step(text, "Step 2") or "")
        self.assertRegex(targets, r"Codex: skills.*?`\.agents/skills/`.*?`\.codex/agents/`")
        self.assertRegex(targets, r"`\$CODEX_HOME/agents/`.*?`~/\.codex/agents/`")
        self.assertRegex(targets, r"Codex.*?project.*?trusted")
        self.assertIn("--agents codex=<dir>", step(text, "Step 4") or "")
        check = flat(step(text, "Step 3") or "")
        self.assertRegex(check, r"download>/agents/<kind>/.*?Codex.*?missing.*?supporting tag or `main`")

    def test_omp_install_report_explains_migration(self):
        report = flat(step(read(INSTALL), "Step 8") or "")
        self.assertRegex(report, r"OMP.*?exact.*?`model: pi/smol`.*?`model: \"@default\"`")
        self.assertRegex(report, r"keep.*?`model: \"pi/smol\"`")

    def test_reviewer_examples_use_placeholders(self):
        readme = read(SETTINGS)
        settings = read(ROOT / "templates" / "openspec" / "specwright.yaml")
        for label, example in (("settings guide", readme), ("settings template", settings)):
            with self.subTest(example=label):
                self.assertIn("@tagged-bot review", example)
                self.assertIn("Commit checked: ([0-9a-f]{7,40})", example)
                self.assertNotIn("@codex review", example)
                self.assertNotIn("Reviewed commit:", example)
                self.assertRegex(example, r"order: \[codex, claude, omp\]\s+# built-in default")
                self.assertRegex(example, r"codex: high.*# example Codex reasoning effort")
        self.assertIn("provider/model-id", readme)
        self.assertIn("<model-id>", settings)
        self.assertRegex(section(read(CONTRIBUTING), "Reviews"), r"`review\.order`")

    def test_design_examples_match_stack_neutral_triggers(self):
        readme = read(WORKFLOW)
        template = read(ROOT / "schemas" / "specwright" / "templates" / "design.md")
        design = flat(read(SCHEMA))
        match = re.search(r"T3 Concurrency: (.+?) - anything that can run", design)
        self.assertIsNotNone(match)
        examples = match.group(1)
        self.assertRegex(examples, r"workers \(processes, threads or isolates\)")
        self.assertIn(f"T3 Concurrency | adds {examples} |", readme)
        self.assertIn(f"T3 Concurrency ({examples}) |", template)
        for start, end in (("T1 Components:", "T2 State"), ("T4 Boundaries:", "T5 Volume"),
                           ("use typed contracts", "keep each component")):
            clause = design.split(start, 1)[1].split(end, 1)[0]
            self.assertRegex(clause, r"processes, threads.*workers")

    def test_install_report_requires_new_session_for_agents(self):
        s8 = step(read(INSTALL), "Step 8")
        self.assertTrue(s8, "the install guide's prompt has no Step 8")
        self.assertRegex(s8, r"(?is)" + NEW_SESSION, "install Step 8 does not ask for a new session")
        self.assertRegex(s8, r"(?is)skills\b.{0,40}\bagent definitions|agent definitions\b.{0,40}\bskills",
                         "install Step 8 does not name both skills and agent definitions")
        setup = section(read(CONTRIBUTING), "Setup")
        item = re.search(r"^4\. .*$", setup or "", re.M)
        self.assertTrue(item, "CONTRIBUTING Setup has no step 4")
        self.assertRegex(item.group(0), r"(?i)" + NEW_SESSION, "CONTRIBUTING Setup step 4 does not ask for a new session")
        self.assertRegex(item.group(0), r"(?i)agent definitions", "CONTRIBUTING Setup step 4 does not mention agent definitions")

    def test_readme_probe_rejects_old_session(self):
        evals = section(read(EVALS), r"\S* ?Evals")
        self.assertTrue(evals, "docs/evals.md has no Evals section")
        probe = find_block(evals, r"specwright-implementer", r"`Skill`")
        self.assertTrue(probe, "docs/evals.md has no probe that dispatches specwright-implementer and looks for `Skill`")
        self.assertRegex(probe, r"(?is)" + NEW_SESSION, "the probe does not require a session started after install")
        self.assertRegex(probe, r"(?is)(already )?running (before|during)|started before|old session",
                         "the probe does not reject a session that was running before the install")


def commit_step2():
    text = read(COMMIT)
    s = section(text, r"2\. After each task")
    assert s, "specwright-commit SKILL.md has no '## 2. After each task' section"
    return text, s


FIT = r"<sw> commit fit-subject`?\s+<msgfile>"


class TaskCommits(unittest.TestCase):
    def test_commit_skill_reuses_fitted_message_for_store_pair(self):
        text, s2 = commit_step2()
        fit = re.search(FIT, s2)
        self.assertTrue(fit, "step 2 never runs `<sw> commit fit-subject <msgfile>`")
        self.assertRegex(s2, r"(?is)full message.{0,80}\btemp file|temp file.{0,80}full message",
                         "step 2 does not write the full message to the temp file first")
        self.assertTrue(find_block(s2, r"store", r"\bsame (message )?file\b|\bsame <msgfile>"),
                        "step 2 does not reuse the same message file for the store commit of a pair")

    def test_commit_skill_stops_on_unfittable_subject(self):
        _, s2 = commit_step2()
        block = find_block(s2, r"\bexit 1\b", r"fit-subject|the script|it exits")
        self.assertTrue(block, "step 2 does not say what to do when `fit-subject` exits 1")
        self.assertRegex(block, r"(?is)\bno commit\b|\bnever commit|do not commit|make no commit", "exit 1 does not stop the commit")
        self.assertRegex(block, r"(?is)\breport\b.{0,80}\btask\b.{0,40}\bsubject\b.{0,40}\blimit\b|\b72\b",
                         "exit 1 does not report the task, the subject and the limit")

    def test_commit_stops_on_sw_mismatch(self):
        text, s2 = commit_step2()
        block = find_block(s2, r"\bsw_mismatch\b", r"fit-subject")
        self.assertTrue(block, "step 2 does not say what to do with a sw_mismatch document from `<sw> commit fit-subject`")
        self.assertRegex(block, r"(?is)\bno commit\b|\bnever commit|do not commit|make no commit", "sw_mismatch does not stop the commit")
        self.assertIn("rerun the install prompt", block, "sw_mismatch does not report the install message")
        self.assertRegex(block, r"(?is)\bnot\b.{0,80}\b(does not fit|72)", "sw_mismatch may be read as the subject that does not fit")
        self.assertRegex(block, r"(?is)binary is missing|missing binary", "a missing binary does not stop the commit")
        reads = find_block(text, r"\bsw_mismatch\b", r"task-cover")
        self.assertTrue(reads, "the coverage read does not say what to do with a sw_mismatch document from `<sw> commit task-cover`")
        self.assertRegex(reads, r"(?is)\bno commit\b|\bnever commit|do not commit|make no commit", "sw_mismatch from task-cover does not stop")

    def test_store_backed_task_cover_reads_pass_code(self):
        for path in (COMMIT, ROOT / "skills" / "specwright-finish" / "SKILL.md", ROOT / "skills" / "specwright-pr" / "SKILL.md"):
            with self.subTest(skill=path.parent.name):
                block = find_block(mode_text(path, {"specwright-commit": "apply", "specwright-finish": "fresh-pr", "specwright-pr": "watch"}[path.parent.name], "store"), r"<sw> commit task-cover", r"--code [\"`]?<code toplevel>")
                self.assertTrue(block, "%s has no store-backed `<sw> commit task-cover` read passing --code <code toplevel>" % path.parent.name)


class FinishSwMismatch(unittest.TestCase):
    def test_finish_stops_on_sw_mismatch(self):
        text = mode_text(ROOT / "skills" / "specwright-finish" / "SKILL.md", "fresh-local")
        block = find_block(text, r"undo-archive-plan", r"\bsw_mismatch\b")
        self.assertTrue(block, "step 0 does not say what to do with a sw_mismatch document from `<sw> finish`")
        self.assertRegex(block, r"(?is)\bno commit\b|\bnever commit|do not commit|make no commit|\bstop\b",
                         "sw_mismatch does not stop finish")
        self.assertIn("rerun the install prompt", block, "sw_mismatch does not report the install message")
        self.assertRegex(block, r"(?is)show no undo steps|no undo steps", "a stopped finish still shows undo steps")
        self.assertRegex(block, r"(?is)\bnot\b.{0,80}\bundo plan\b", "sw_missing may be shown as an undo plan")
        self.assertRegex(block, r"(?is)\bno (restore|merge)\b|\bmake no\b|\brun no\b|\bno commit\b",
                         "sw_missing does not rule out a commit, merge or restore")


def committing_project_files():
    """The roadmap skill's "Committing project files" text, up to the first mode section."""
    text = mode_text(ROADMAP, "init", "store")
    start = text.find("**Committing project files**")
    assert start >= 0, "roadmap SKILL.md has no **Committing project files**"
    store = section(text, r"Committing project files in the store")
    return text[start:text.index("\n##", start)] + "\n" + store


def store_part(text):
    """From the first mention of a store-backed project on."""
    m = re.search(r"(?i)store-backed", text)
    return text[m.start():] if m else ""


BRANCH = ROOT / "skills" / "specwright-branch" / "SKILL.md"


def branch_store_section():
    """specwright-branch's "Store-backed changes" section."""
    s = section(mode_text(BRANCH, "create", "store"), r"Store-backed changes")
    assert s, "specwright-branch SKILL.md has no ## Store-backed changes"
    return s


def mode_block(text, n):
    """Numbered item `n` of a list in `text`, up to the next numbered item or blank line."""
    m = re.search(r"^%d\. .*?(?=^\d+\. |\n\n|\Z)" % n, text, re.M | re.S)
    return m.group(0) if m else ""


class PlanningStores(unittest.TestCase):
    def test_roadmap_store_branch_under_gate_lock(self):
        s = store_part(committing_project_files())
        self.assertTrue(s, "Committing project files has no store-backed part")
        lock = re.search(r"specwright-gate\.lock", s)
        take = re.search(r'<sw> --project "<code toplevel>" gate lock --store "<store toplevel>" --branch <branch>', s)
        owner = re.search(r"`token`", s)
        clean = re.search(r"(?i)clean\b.{0,40}\bmain|on (its|the store's) main.{0,60}clean", s)
        busy = re.search(r"(?i)\bbusy\b", s)
        release = re.search(r'<sw> --project "<code toplevel>" gate unlock --store "<store toplevel>" --token <token>', s)
        for name, m in (("the lock path", lock), ("the `gate lock` call", take), ("the owner token", owner),
                        ("the clean-on-main check", clean), ("the busy check", busy),
                        ("the release through `gate unlock`", release)):
            self.assertTrue(m, f"store-backed Committing project files lacks {name}")
        self.assertLess(take.start(), clean.start(), "the store is checked before the lock is taken")
        held = find_block(s, r"gate_locked", r"(?i)\bstop", r"(?i)owner")
        self.assertTrue(held, "a held lock does not stop and show its owner")
        self.assertRegex(s, r"(?i)only the lock (you|it) took|never remove.{0,60}(another|other)|not yours",
                         "the release is not limited to the lock this run took")
        self.assertNotRegex(s, r"specwright-branch`?\s+(store\S*\s+)?steps?\s+\d", "the gate cites specwright-branch step numbers")
        self.assertNotRegex(s, r"\bmkdir\b|rm -r|\$L\b|printf", "the gate still runs shell for the lock")

    def test_stale_lock_kept_without_confirmation(self):
        # a stale lock is shown and removed only on the user's confirmation; without it nothing is removed or branched
        for label, step in (("specwright-branch store step 1", mode_block(branch_store_section(), 1)),
                            ("specwright-roadmap store step 1", mode_block(store_part(committing_project_files()), 1))):
            with self.subTest(label):
                self.assertRegex(step, r"gate show", f"{label}: the stale lock is not read with `gate show`")
                self.assertRegex(step, r"(?is)never removed automatically", f"{label}: a stale lock may be removed automatically")
                self.assertRegex(step, r"(?is)ask the user to confirm.{0,200}Only on that confirmation.{0,200}gate unlock --stale",
                                 f"{label}: the stale removal does not wait for the user's confirmation")
                self.assertRegex(step, r"(?is)does not confirm.{0,40}(remove nothing|no .{0,12}unlock).{0,120}create no branch.{0,80}leave the lock",
                                 f"{label}: without a confirmation the lock is not kept")

    def test_roadmap_store_checks_code_repo_before_any_branch(self):
        s = store_part(committing_project_files())
        check = mode_block(s, 2)
        self.assertRegex(check, r"(?i)code repo", "step 2 does not check the code repo")
        self.assertRegex(check, r"(?s)(?i)code repo.{0,200}(clean|on its main).{0,200}<branch>.{0,40}exist",
                         "step 2 does not check that the code repo is clean, on main and without <branch>")

    def assert_one_rollback_rule(self, step, branch, label):
        """A store gate's branch step releases the lock, stops with the original error, and never assumes nothing was branched.
        The rollback commands themselves (create, switch back, delete) are the live evals' to judge by repo state."""
        self.assertRegex(step, r"(?s)(?i)\brelease.{0,40}lock.{0,80}\bstop.{0,60}(original )?error",
                         f"{label}: the rollback does not release the lock, then stop showing the error")
        self.assertNotRegex(step, r"(?i)nothing was branched", f"{label}: an error still assumes nothing was branched")

    def test_roadmap_store_branch_error_rolls_back_every_branched_repo(self):
        step = mode_block(store_part(committing_project_files()), 3)
        self.assert_one_rollback_rule(step, "<branch>", "roadmap step 3")
        self.assertRegex(step, r"(?i)post-checkout", "roadmap step 3 does not name the hook case")

    def test_branch_store_error_rolls_back_every_branched_repo(self):
        step = mode_block(branch_store_section(), 3)
        self.assert_one_rollback_rule(step, "<prefix>/<change-name>", "specwright-branch store step 3")
        self.assertRegex(step, r"(?i)code repo", "specwright-branch store step 3 does not cover the code repo")
        self.assertNotRegex(step, r"(?i)if the store creation fails",
                            "specwright-branch store step 3 still rolls back only a store-side failure")

    def test_gate_rollback_judges_switch_by_current_branch(self):
        for label, step, branch in (("roadmap step 3", mode_block(store_part(committing_project_files()), 3), "<branch>"),
                                    ("specwright-branch store step 3", mode_block(branch_store_section(), 3),
                                     "<prefix>/<change-name>")):
            with self.subTest(label):
                self.assertRegex(step, r"(?i)ignore its exit status|never by (its|the) exit status|not by (its|the) exit status",
                                 f"{label}: the switch is judged by its exit status")
                self.assertRegex(step, r"(?s)(?i)still on `" + re.escape(branch) + r"`.{0,80}(keeps it|delete nothing)",
                                 f"{label}: a repo that could not switch back has its branch deleted")
                self.assertRegex(step, r"(?s)(?i)still roll back the other repo",
                                 f"{label}: one stuck repo stops the other repo's rollback")
                self.assertRegex(step, r"(?s)(?i)name.{0,20}that repo.{0,40}`" + re.escape(branch) + r"`.{0,20}(its )?main",
                                 f"{label}: the stop does not name the stuck repo and both branches")

    def test_roadmap_store_writes_check_branch_and_stop_on_mismatch(self):
        s = store_part(committing_project_files())
        stop = find_block(s, r"before each step that writes project files", r"(?i)mismatch|fails|does not match|another branch", r"(?i)\bstop")
        self.assertTrue(stop, "a branch mismatch does not stop")
        self.assertRegex(stop, r"(?i)\bboth branch|expected.{0,60}found|name.{0,30}(expected|both)",
                         "the stop does not name both the expected and the found branch")


class BranchGateStoreVersion(unittest.TestCase):
    """The change gate compares the project's install version with the store's, and meets the update lock (D5, D6)."""

    def step2(self):
        return mode_block(branch_store_section(), 2)

    def test_gate_compares_major_minor(self):
        s = self.step2()
        self.assertRegex(s, r"openspec/\.specwright/VERSION", "store step 2 does not read the project's VERSION")
        self.assertRegex(s, r"openspec/\.specwright/STORE", "store step 2 does not read the store's STORE record")
        self.assertRegex(s, r"(?is)\bVERSION\b.{0,200}\bSTORE\b.{0,80}file tool", "VERSION and STORE are not read with the file tool")
        self.assertNotRegex(s, r"\bsed -n\b|\btest -f\b", "VERSION and STORE are read with shell tools")
        self.assertRegex(s, r"major\.minor", "store step 2 does not compare major.minor")
        self.assertRegex(s, r"(?is)mismatch.{0,200}(both versions|name\w* both).{0,80}owner|(both versions).{0,80}owner",
                         "a mismatch does not name both versions and the owner")
        self.assertRegex(s, r"(?is)no `?STORE`?.{0,80}pass|`?STORE`? (is )?(absent|missing).{0,80}pass|pass\w*.{0,60}no `?STORE`?",
                         "a store with no STORE record does not pass")
        self.assertRegex(s, r"(?is)unreadable `?STORE`?|`?STORE`? (is )?unreadable", "an unreadable STORE does not stop")
        self.assertRegex(s, r"(?is)release.{0,40}lock", "a version stop does not release the lock")
        self.assertRegex(s, r"(?is)update this project to", "a project behind the store is not told to update itself")

    def test_gate_says_owner_updates_store_first(self):
        self.assertRegex(self.step2(), r"(?is)store.{0,30}behind.{0,300}owner.{0,60}updates? the store first",
                         "a store behind the project does not say its owner updates the store first")

    def test_gate_stops_without_version_file(self):
        s = self.step2()
        self.assertRegex(s, r"(?is)missing `?VERSION`?|no `?VERSION`?", "a missing VERSION does not stop")
        self.assertRegex(s, r"(?is)(missing|no) `?VERSION`?.{0,300}run the (install|update) in this project",
                         "a missing VERSION does not say to run the install or update in this project")
        self.assertRegex(s, r"(?is)missing `?VERSION`?.{0,300}before any lock is taken", "a missing VERSION may still take the lock")

    def test_gate_names_update_lock_without_removal(self):
        for label, step in (("specwright-branch store step 1", mode_block(branch_store_section(), 1)),
                            ("specwright-roadmap store step 1", mode_block(store_part(committing_project_files()), 1))):
            with self.subTest(label):
                self.assertRegex(step, r"(?is)`change:` starts with `specwright-update`|change.{0,40}starts with `specwright-update`",
                                 f"{label}: the update lock is not recognised by its change")
                self.assertRegex(step, r"(?is)specwright-update.{0,400}rerun the update from",
                                 f"{label}: the update lock does not say to rerun the update")
                self.assertRegex(step, r"(?is)rerun the update from.{0,200}(no|not|never)[^.]{0,30}(offer|removal|remov)",
                                 f"{label}: the update lock still offers removal")


PR_SKILL = ROOT / "skills" / "specwright-pr" / "SKILL.md"


def mode_step(mode, n):
    """Numbered step `n` of a roadmap mode section (`init`, `close`), up to the next numbered step."""
    heading = "status" if (mode, n) == ("next", 3) else mode
    text = mode_text(ROADMAP, mode)
    if (mode, n) == ("init", 5):
        return section(text, r"Baseline review")
    sec = section(text, heading + r"\b")
    assert sec, f"roadmap SKILL.md has no ## {mode}"
    m = re.search(r"^%d\. .*?(?=^\d+\. |\Z)" % n, sec, re.M | re.S)
    return m.group(0) if m else ""


class ProjectPlanning(unittest.TestCase):
    def test_roadmap_writes_adrs_proposed(self):
        s4 = mode_step("init", 4)
        self.assertRegex(s4, r"Status: proposed", "init step 4 does not write ADRs as `Status: proposed`")
        self.assertNotRegex(s4, r"Status: accepted", "init step 4 writes ADRs already accepted")
        s45 = s4 + mode_step("init", 5)
        self.assertRegex(s45, r"(?i)(proposed|REVISE).{0,160}\bedit\w*\b.{0,40}\bin place|in place.{0,120}proposed",
                         "a proposed ADR is not edited in place when the review asks to change it")

    def test_roadmap_accepts_adrs_only_after_gate(self):
        text = mode_text(ROADMAP, "init")
        sec = section(text, r"init\b")
        baseline = section(text, r"Baseline review")
        gate = re.search(r"Gate:", baseline)
        accept = re.search(r"Status: accepted", baseline)
        handoff = re.search(r"^\d+\. Follow \*\*Baseline review\*\*", sec, re.M)
        roadmap = re.search(r"^\d+\. \*\*Roadmap\*\*", sec, re.M)
        self.assertTrue(gate and accept and handoff and roadmap, "init lacks the gate, the acceptance or the roadmap step")
        self.assertLess(gate.start(), accept.start(), "ADRs are accepted before the review gate")
        self.assertLess(handoff.start(), roadmap.start(), "the roadmap is written before the ADRs are accepted")
        block = find_block(baseline, r"Status: accepted")
        self.assertRegex(block, r"(?i)\bdate\b", "acceptance does not record the date")
        self.assertRegex(block, r"(?i)\bindex\b", "acceptance does not add the in-force index rows")
        self.assertRegex(block, r"(?i)(does not|never) void|not void", "the acceptance edit is not exempt from voiding the verdict")

    def test_roadmap_close_reviews_superseding_adr(self):
        s5 = mode_step("close", 5)
        self.assertRegex(s5, r"Status: proposed", "close does not write the superseding ADR as proposed")
        self.assertRegex(s5, r"Supersedes", "close's new ADR does not name what it supersedes")
        self.assertRegex(s5, r"(?i)review\w*.{0,80}(init step 5|like the baseline|as the baseline|architecture-review\.md)",
                         "close does not review the superseding ADR like the baseline")
        self.assertRegex(s5, r"(?i)accept\w*.{0,60}only after|only after.{0,80}accept",
                         "close accepts the superseding ADR before the gate passes")
        self.assertRegex(s5, r"(?i)never edit an accepted ADR|superseded (ADR|file).{0,40}(unchanged|untouched|not touched)",
                         "close may edit the superseded ADR")

    def test_roadmap_next_offers_close_at_milestone_end(self):
        s3 = mode_step("next", 3)
        end = find_block(s3, r"(?i)every change of the Now milestone is done", r"(?i)milestone end")
        self.assertTrue(end, "next step 3 has no milestone end for when every Now change is done")
        self.assertRegex(end, r"(?i)offer\w* \*\*close\*\*", "the milestone end does not offer close")
        for what in ("change", "branch", "file"):
            self.assertRegex(end, r"(?i)\b(start|create|edit)\w* no %s\b|no %s (is )?(started|created|edited)" % (what, what),
                             f"the milestone end does not rule out a new {what}")

    def test_roadmap_next_starts_only_now_changes(self):
        s3 = mode_step("next", 3)
        self.assertRegex(s3, r"(?i)starts only changes of the Now milestone", "next may start a change outside Now")
        self.assertRegex(s3, r"(?s)(?i)Next.{0,120}(agreed split|lists).{0,120}\*\*close\*\* promotes",
                         "next does not leave an already split Next to close")

    def test_roadmap_status_names_milestone_end(self):
        sec = section(mode_text(ROADMAP, "status"), r"status\b")
        self.assertRegex(sec, r"`milestone end: run close`", "status does not name the milestone end as what next would do")
        self.assertRegex(sec, r"(?s)`milestone end: run close`.{0,160}unless an exit criterion was shown failing by \*\*close\*\* or reported failing by the user",
                         "status names the milestone end even after close found a criterion failing")
        self.assertRegex(sec, r"(?i)what it waits for when no change is ready to start",
                         "status does not name what next waits for when no change is ready")

    def test_roadmap_next_reports_what_it_waits_for(self):
        s3 = mode_step("next", 3)
        self.assertRegex(s3, r"(?s)When no planned change is ready to start.{0,200}report what it waits for.{0,80}start nothing",
                         "next does not say what to report when every planned change waits on a prerequisite")

    def test_roadmap_milestone_end_names_both_gap_triggers(self):
        end = find_block(mode_step("next", 3), r"(?i)milestone end")
        self.assertRegex(end, r"unless an exit criterion was shown failing by \*\*close\*\* or reported failing by the user",
                         "the milestone end does not name who shows a criterion failing")

    def test_roadmap_milestone_end_needs_every_change_done(self):
        end = find_block(mode_step("next", 3), r"(?i)milestone end")
        self.assertTrue(end, "next step 3 has no milestone end")
        self.assertRegex(end, r"(?s)(?i)planning merged, code pending.{0,80}not done",
                         "a planning-merged, code-pending change may count toward a milestone end")

    def test_finish_offers_close_after_last_change(self):
        offer = find_block(mode_text(FINISH, "fresh-local", "store"), r"project\.roadmap", r"(?i)\boffer")
        self.assertTrue(offer, "finish has no roadmap offer")
        self.assertRegex(offer, r"(?s)(?i)\*\*close\*\*.{0,40}when every change of the Now milestone is (then )?done",
                         "finish does not offer close when the milestone's changes are all done")
        self.assertRegex(offer, r"(?i)otherwise \*\*next\*\*", "finish does not offer next otherwise")
        self.assertRegex(offer, r"(?i)never (offer )?both", "finish may offer next and close together")
        self.assertNotRegex(offer, r"\*\*next\*\* \(or \*\*close\*\*", "finish still offers next or close as alternatives")

    def test_roadmap_init_records_agreed_next_split(self):
        s6 = mode_step("init", 6)
        self.assertRegex(s6, r"(?i)only the current milestone is split", "init splits more than the current milestone")
        self.assertRegex(s6, r"(?s)(?i)explicitly agree\w*.{0,80}split.{0,40}Next.{0,200}`\*\*Split agreed:\*\* <YYYY-MM-DD>`",
                         "init does not record an explicitly agreed Next split with a `Split agreed:` line")
        self.assertRegex(s6, r"(?i)never add the line", "init may mark a split the author did not agree")
        tpl = read(ROOT / "skills" / "specwright-roadmap" / "references" / "roadmap.md")
        nxt = section(tpl, r"Next:")
        self.assertRegex(nxt or "", r"\*\*Split agreed:\*\* <YYYY-MM-DD>", "the roadmap template does not document the line")

    def test_roadmap_close_records_agreed_split_for_new_next(self):
        s5 = mode_step("close", 5)
        self.assertRegex(s5, r"(?s)(?i)new Next.{0,200}explicitly agree\w*.{0,200}`\*\*Split agreed:\*\* <today>`",
                         "close does not record a split agreed for the new Next")

    def test_roadmap_close_keeps_agreed_split(self):
        s5 = mode_step("close", 5)
        marked = find_block(s5, r"Split agreed:", r"(?i)\bkeep")
        self.assertTrue(marked, "close does not keep a marked Next split")
        self.assertRegex(marked, r"(?i)names.{0,30}order|order.{0,30}names", "close may rename or reorder an agreed split")
        self.assertRegex(marked, r"(?i)drop\w* the line", "close does not drop the line on promotion")
        self.assertRegex(s5, r"(?s)(?i)no changes.{0,60}split it into changes", "a Next without changes is no longer split")
        self.assertNotRegex(s5, r"(?i)promote Next to Now and split it into changes",
                            "close still re-splits every Next unconditionally")

    def test_roadmap_close_proposes_split_amendments(self):
        s5 = mode_step("close", 5)
        self.assertRegex(s5, r"(?s)(?i)amendment.{0,160}propose it to the user.{0,80}only if they agree",
                         "close may amend an agreed split without the user")
        self.assertRegex(s5, r"(?i)never re-plan an agreed split silently", "close may re-plan an agreed split silently")

    def test_roadmap_close_asks_about_unmarked_split(self):
        s5 = mode_step("close", 5)
        unmarked = find_block(s5, r"(?i)without that line")
        self.assertTrue(unmarked, "close has no rule for a Next that lists changes without the line")
        self.assertRegex(unmarked, r"(?i)ask the user whether", "close does not ask about an unmarked split")
        self.assertRegex(unmarked, r"(?s)(?i)yes.{0,40}keep.{0,80}no.{0,40}split", "the yes and no answers are not both covered")

    def test_roadmap_gap_change_needs_a_shown_failure(self):
        s3 = mode_step("next", 3)
        self.assertRegex(s3, r"(?s)(?i)shown failing.{0,40}by \*\*close\*\*.{0,40}reported failing by the user",
                         "the gap path is not limited to a criterion close or the user showed failing")
        self.assertRegex(s3, r"(?i)never propose a gap-closing change for criteria nobody has shown failing",
                         "next may invent a gap-closing change at an unwalked milestone end")
        self.assertNotRegex(s3, r"(?i)if none is left but exit criteria still fail", "the old gap trigger is still there")

    def test_roadmap_review_escalates_at_configured_cap(self):
        s5 = mode_step("init", 5)
        self.assertNotRegex(s5, r"(?i)at most two rounds", "init step 5 still caps the review at two rounds")
        self.assertRegex(s5, r"(?is)`max_revise_rounds`.{0,160}consecutive.{0,30}REVISE",
                         "init step 5 does not escalate from the configured consecutive REVISE cap")
        self.assertRegex(s5, r"(?i)escalat|ask the user", "init step 5 does not escalate to the user")
        self.assertRegex(s5, r"USER_OVERRIDE", "init step 5 does not record the user's decision as USER_OVERRIDE")
        self.assertRegex(s5, r"(?i)\bvoids?\b|new round", "a later edit does not void a passing verdict")

    def test_baseline_edit_after_pass_reruns_review(self):
        fb = mode_text(PR_SKILL, "feedback", "fresh")
        block = find_block(fb, r"docs/project-baseline", r"docs/close-")
        self.assertTrue(block, "PR feedback has no rule for the baseline and close branches")
        self.assertRegex(block, r"(?i)strategy.{0,40}architecture.{0,40}ADR", "the rule does not name strategy, architecture and ADRs")
        self.assertRegex(block, r"(?i)(re-?run|run again).{0,60}baseline review|baseline review.{0,60}(again|re-?run)",
                         "the rule does not re-run the baseline review")
        self.assertRegex(block, r"(?i)before.{0,60}(reply|report|done)", "the review is not re-run before the fix is reported done")

    def test_roadmap_next_skips_parked_change(self):
        s2 = re.sub(r"\s+", " ", mode_step("next", 2))
        self.assertRegex(s2, r"(?i)review\.md", "next step 2 does not read the active changes' review.md")
        self.assertIn("`VERDICT: DEFERRED`", s2, "next step 2 does not name VERDICT: DEFERRED")
        self.assertRegex(s2, r"(?i)DEFERRED.{0,200}parked", "next step 2 does not call a DEFERRED change parked")
        self.assertRegex(s2, r"(?i)never offer\w* (to resume )?(it|the parked)", "next step 2 may offer to resume a parked change")
        self.assertRegex(s2, r"(?i)continu\w* (to )?step 3 as if (it were|the change were) not active", "next does not go on to step 3 as if the parked change were not active")

    def test_roadmap_status_lists_parked_with_targets(self):
        sec = re.sub(r"\s+", " ", section(mode_text(ROADMAP, "status"), r"status\b"))
        self.assertRegex(sec, r"(?i)`parked`", "status has no `parked` state")
        self.assertRegex(sec, r"(?i)`parked`.{0,120}`Deferred to:`", "status does not list the Deferred to: targets of a parked change")
        self.assertRegex(sec, r"(?i)never as active|not as active", "status may list a parked change as active")

    def test_roadmap_next_resumes_non_parked_change(self):
        s2 = re.sub(r"\s+", " ", mode_step("next", 2))
        self.assertRegex(s2, r"(?i)every other active change.{0,120}(offer|resume)", "next does not offer every other active change for resume")
        self.assertRegex(s2, r"(?i)(with no|without a|no) `review\.md`.{0,80}(offer|resume)|including one with no `review\.md`", "an active change with no review.md is not offered for resume")

    def test_roadmap_next_and_status_on_parking_branch(self):
        s2 = re.sub(r"\s+", " ", mode_step("next", 2))
        self.assertRegex(s2, r"(?i)parking change.{0,40}on its own branch", "next does not say the parking change is on its own branch")
        self.assertRegex(s2, r"(?i)starts? from main once it has merged", "next does not say it starts from main once the parking change has merged")
        self.assertRegex(s2, r"(?i)start\w* nothing.{0,60}no branch.{0,20}no change", "next may create a branch or change on the parking branch")
        sec = re.sub(r"\s+", " ", section(mode_text(ROADMAP, "status"), r"status\b"))
        self.assertRegex(sec, r"(?i)parking change.{0,40}on its own branch.{0,120}starts? from main once it has merged", "status does not say the same on the parking branch")

    # A parking change is never a milestone change (#105).
    def assert_parked_listed(self, text, where):
        self.assertIn("`parked (listed in error)`", text, f"{where} does not report a listed parked change as `parked (listed in error)`")
        self.assertRegex(text, r"(?i)`parked \(listed in error\)`.{0,200}neither start\w* (it )?nor count\w* (it )?done", f"{where} may start a listed parked change or count it done")
        self.assertRegex(text, r"(?i)removing it from (the milestone's )?Changes is the user's planning edit", f"{where} does not say removing it from Changes is the user's planning edit")

    def test_close_stops_on_parked_listed_change(self):
        s1 = re.sub(r"\s+", " ", mode_step("close", 1))
        self.assertIn("`VERDICT: DEFERRED`", s1, "close step 1 does not check listed changes for VERDICT: DEFERRED")
        self.assert_parked_listed(s1, "close step 1")
        self.assertRegex(s1, r"(?i)parked \(listed in error\).{0,400}\bstop", "close does not stop on a listed parked change")
        self.assertRegex(s1, r"(?i)never edit\w* the roadmap|roadmap (stays|is left) unchanged", "close may edit the roadmap to remove a parked change")

    def test_next_never_starts_parked_listed_change(self):
        s3 = re.sub(r"\s+", " ", mode_step("next", 3))
        self.assertIn("`VERDICT: DEFERRED`", s3, "next step 3 does not check listed changes for VERDICT: DEFERRED")
        self.assert_parked_listed(s3, "next step 3")
        self.assertRegex(s3, r"(?i)parked \(listed in error\).{0,400}\bstop", "next does not stop on a listed parked change")
        self.assertRegex(s3, r"(?i)no branch.{0,40}no change", "next may create a branch or change for a listed parked change")
        self.assertRegex(s3, r"(?i)never edit\w* the roadmap|roadmap (stays|is left) unchanged", "next may edit the roadmap to remove a parked change")

    def test_status_lists_parked_listed_in_error(self):
        sec = re.sub(r"\s+", " ", section(mode_text(ROADMAP, "status"), r"status\b"))
        self.assert_parked_listed(sec, "status")
        self.assertRegex(sec, r"(?i)`milestone end: run close`.{0,400}(unless|never|not).{0,200}parked \(listed in error\)|parked \(listed in error\).{0,300}(never|not)\b.{0,60}`milestone end: run close`",
                         "status may report milestone end while a parked change is listed")

    def test_parking_note_says_never_listed(self):
        rules = re.sub(r"\s+", " ", section(read(ROADMAP), r"Rules\b"))
        self.assertRegex(rules, r"(?i)parking change.{0,400}never listed in a milestone's Changes", "the parking-change note does not say it is never listed in a milestone's Changes")

    def test_baseline_gate_lists_own_verdicts_without_deferred_or_waived(self):
        s5 = re.sub(r"\s+", " ", mode_step("init", 5))
        self.assertNotRegex(s5, r"(?i)same precheck as tasks", "init step 5 still borrows the tasks precheck")
        self.assertIn("`VERDICT: APPROVE`", s5, "the baseline gate does not list VERDICT: APPROVE")
        self.assertRegex(s5, r"(?i)`VERDICT: APPROVE_WITH_CHANGES`.{0,60}`CHANGES_APPLIED: yes`", "the baseline gate does not tie APPROVE_WITH_CHANGES to CHANGES_APPLIED: yes")
        self.assertRegex(s5, r"(?i)`VERDICT: USER_OVERRIDE`.{0,40}after escalation", "the baseline gate does not list USER_OVERRIDE after escalation")
        self.assertRegex(s5, r"(?i)DEFERRED, WAIVED and SKIPPED_LIGHT never pass the baseline", "the baseline gate does not refuse DEFERRED, WAIVED and SKIPPED_LIGHT")
        self.assertRegex(s5, r"(?i)never pass the baseline.{0,300}no roadmap.{0,200}Status: proposed.{0,200}needs a review", "a refused verdict does not leave the ADRs proposed, write no roadmap and tell the user")


def prerequisites():
    """The install guide's **Prerequisites:** paragraph."""
    return find_block(read(INSTALL), r"\*\*Prerequisites:\*\*") or ""


def prompt():
    """The install guide's prompt: its ```text block."""
    text = read(INSTALL)
    start = text.index("```text\n") + len("```text\n")
    return text[start:text.index("\n```", start)]


def first_text_block(text):
    """The first ```text block, read the way evals/update/test_bootstrap.py reads the prompt, or None."""
    i = text.find("```text\n")
    if i < 0:
        return None
    start = i + len("```text\n")
    end = text.find("\n```", start)
    return text[start:] if end < 0 else text[start:end]


def install_prompt_problem(text):
    """Why the install guide `text` does not hold the whole prompt as its first text block, or None."""
    block = first_text_block(text)
    if block is None:
        return "docs/install.md has no ```text block"
    opened = text.index("```text\n") + len("```text\n")
    if text.find("\n```", opened) < 0:
        return "the first ```text block of docs/install.md is not closed"
    if not block.startswith("Install/Update Specwright"):
        head = block.splitlines()[0] if block else ""
        return f"the first ```text block of docs/install.md is not the whole install prompt: it starts {head!r}"
    seen = [int(n) for n in re.findall(r"^Step (\d+) - ", block, re.M)]
    for n in range(1, 9):
        if n not in seen:
            return f"the install prompt in docs/install.md has no `Step {n} - ` in its first text block"
    if seen != sorted(seen):
        return f"the install prompt in docs/install.md has its steps out of order: {seen}"
    # an outline above the prompt, or a second copy, would let a reader take the wrong block
    rest = text[text.index("\n```", opened) + 4:]
    for later in re.findall(r"```text\n(.*?)\n```", rest, re.S):
        if later.startswith("Install/Update Specwright") or re.search(r"^Step \d+ - ", later, re.M):
            return "a second ```text block holds install steps: docs/install.md must hold the prompt once"
    return None


class InstallGuidePrompt(unittest.TestCase):
    """Requirement: The install guide holds the whole prompt."""

    def test_install_guide_prompt_is_first_text_block(self):
        self.assertIsNone(install_prompt_problem(read(INSTALL)))

    def test_text_block_above_prompt_is_named(self):
        text = read(INSTALL)
        i = text.index("```text\n")
        above = text[:i] + "```text\nsw version --json\n```\n\n" + text[i:]
        self.assertRegex(install_prompt_problem(above) or "", r"is not the whole install prompt")

    def test_outline_above_prompt_is_named(self):
        text = read(INSTALL)
        i = text.index("```text\n")
        outline = "Install/Update Specwright\n" + "".join(f"Step {n} - step {n}\n" for n in range(1, 9))
        above = text[:i] + "```text\n" + outline + "```\n\n" + text[i:]
        self.assertRegex(install_prompt_problem(above) or "", r"second ```text block holds install steps")

    def test_unrelated_text_block_below_prompt_passes(self):
        text = read(INSTALL) + "\n```text\nsw version --json\n```\n"
        self.assertIsNone(install_prompt_problem(text))

    def test_unclosed_prompt_fence_is_named(self):
        text = read(INSTALL)
        start = text.index("```text\n")
        end = text.index("\n```", start + len("```text\n"))
        self.assertRegex(install_prompt_problem(text[:end] + "\n") or "", r"not closed")

    def test_cut_prompt_is_named(self):
        text = read(INSTALL)
        closed = text.replace("\nStep 5 - ", "\n```\n\nStep 5 - ", 1)
        self.assertIn("`Step 5 - `", install_prompt_problem(closed) or "")
        start, end = text.index("\nStep 5 - "), text.index("\n```", text.index("```text\n"))
        self.assertIn("`Step 5 - `", install_prompt_problem(text[:start] + text[end:]) or "")


def install_bullet(s1, *patterns):
    """The first top-level `- ` bullet of an install step matching every pattern, or None."""
    for b in re.split(r"\n(?=- )", s1 or ""):
        if all(re.search(p, b, re.I | re.S) for p in patterns):
            return b
    return None


class PrScriptRuntime(unittest.TestCase):
    def test_install_checks_core_and_pr_prerequisites(self):
        pre = prerequisites()
        self.assertRegex(pre, r"`git`", "the prerequisites do not list git")
        self.assertRegex(pre, r"`curl`", "the prerequisites do not list curl")
        self.assertRegex(pre, r"(?i)\bcore\b", "the prerequisites do not mark the core requirements")
        core_part, _, pr_part = pre.partition("PR skills")
        self.assertRegex(core_part, r"(?i)Get-FileHash.{0,80}sha256sum.{0,20}shasum", "the prerequisites do not list the SHA-256 tools")
        self.assertRegex(core_part, r"(?i)install needs no bash and no Python", "the prerequisites do not say the install needs no bash or Python")
        self.assertRegex(pr_part, r"gh`? 2\.48", "the prerequisites do not list gh 2.48+ for the PR skills")
        self.assertNotRegex(pr_part, r"Python", "Python is still listed as a PR-only requirement")
        s1 = step(read(INSTALL), "Step 1")
        self.assertTrue(s1, "the install guide has no install Step 1")
        core = install_bullet(s1, r"git --version", r"curl --version")
        self.assertTrue(core, "Step 1 does not check git and curl")
        self.assertRegex(core, r"STOP", "a missing core requirement does not stop the install")
        self.assertRegex(s1, r"(?s)gh --version.{0,80}2\.48", "Step 1 does not check gh 2.48+")
        dep = find_block(read(PR_SKILL), r"needs git and `gh` 2\.48\+")
        self.assertTrue(dep, "specwright-pr does not state that it needs git and gh 2.48+")
        self.assertNotRegex(dep, r"(?i)\bbash\b|\bpython\b|\bPOSIX\b", "specwright-pr still lists bash, Python or a POSIX userland")

    def test_install_reports_pr_workflow_not_ready(self):
        s1 = step(read(INSTALL), "Step 1")
        pr = install_bullet(s1, r"gh --version")
        self.assertTrue(pr, "Step 1 has no PR prerequisite check")
        self.assertNotRegex(pr, r"(?i)python", "the PR prerequisite check still covers Python")
        self.assertRegex(pr, r"(?i)(not|never|does not) (block|stop)|without (blocking|stopping)|continue",
                         "a missing PR requirement blocks the install")
        self.assertRegex(pr, r"(?i)record|Step 8", "a missing PR requirement is not carried to the report")
        s8 = step(read(INSTALL), "Step 8")
        self.assertRegex(s8 or "", r"PR workflow not ready: <missing>", "Step 8 does not report `PR workflow not ready: <missing>`")
        self.assertRegex(s8 or "", r"PR workflow not ready: gh 2\.48\+", "Step 8's example still names Python")

    def test_readme_step1_checks_hash_tool_not_bash_or_python(self):
        s1 = step(read(INSTALL), "Step 1")
        self.assertTrue(s1, "the install guide has no install Step 1")
        hashing = install_bullet(s1, r"SHA-256 tool")
        self.assertTrue(hashing, "Step 1 does not look for a SHA-256 tool")
        self.assertRegex(hashing, r"Get-Command Get-FileHash", "Step 1 does not check PowerShell's Get-FileHash on Windows")
        self.assertRegex(hashing, r"(?s)`sha256sum --version`.{0,80}`shasum --version`", "Step 1 does not try sha256sum, then shasum")
        self.assertRegex(hashing, r"(?is)name both", "the stop does not name both tools on Linux and macOS")
        self.assertRegex(hashing, r"(?is)STOP before any download", "a missing hash tool does not stop before any download")
        self.assertRegex(hashing, r"(?is)write no file", "a missing hash tool does not rule out writes")
        core = install_bullet(s1, r"curl --version")
        self.assertRegex(core, r"curl\.exe --version", "Step 1 does not check curl.exe on Windows")
        self.assertRegex(core, r"(?is)naming the tool", "a missing tool is not named")
        # no step of the prompt checks for or runs bash or Python
        p = prompt()
        for command in re.findall(r"`([^`\n]+)`", p):
            self.assertNotRegex(command, r"(?i)^(bash|sh|python3?|py)\b|\bupdate\.sh\b|\binstall-sw\.sh\b",
                                f"the prompt runs a script or an interpreter: `{command}`")
        # Step 8 names the retired resolver only as the file an older tag's interface is read from, never as a command
        for mention in re.findall(r"[^.]*\bsw-path\b[^.]*\.", p):
            self.assertRegex(mention, r"SW_INTERFACE=", f"the prompt names the resolver for another reason: {mention}")
        self.assertNotRegex(p, r"(?i)\bbash\b|\bpython\b|version_info", "the prompt still mentions bash or Python")


    def test_install_reports_git_missing(self):
        s1 = step(read(INSTALL), "Step 1")
        core = install_bullet(s1, r"git --version")
        self.assertTrue(core, "Step 1 does not check git")
        self.assertRegex(core, r"STOP", "a missing git does not stop the install")
        self.assertRegex(core, r"(?is)naming the tool", "a missing git is not named")
        self.assertRegex(core, r"(?is)write no file|before any", "a missing git does not stop before any write")

    def test_install_needs_no_python(self):
        p = prompt()
        self.assertNotRegex(p, r"(?i)\bpython\b|version_info|\bpy -3\b", "the install prompt still mentions Python")
        self.assertRegex(prerequisites(), r"(?i)install needs no bash and no Python")

    def test_docs_list_no_bash_or_python_prerequisite(self):
        # the prerequisites, install Step 1 and the PR skill name neither bash, a POSIX userland nor Python
        s1 = step(read(INSTALL), "Step 1") or ""
        for name, text in (("install guide prerequisites", re.sub(r"(?i)(the install|they|it) needs? no `?bash`? and no `?Python`?|"
                                                            r"need no `?bash`? and no `?Python`?|"
                                                            r"no `?bash`? and no Python", "", prerequisites())),
                           ("install Step 1", re.sub(r"(?i)no bash and no Python", "", s1)),
                           ("specwright-pr", find_block(read(PR_SKILL), r"needs git and `gh` 2\.48\+") or "")):
            with self.subTest(name):
                self.assertNotRegex(text, r"(?i)\bbash\b|\bpython\b|\bPOSIX\b|Git Bash", f"{name} lists bash, a POSIX userland or Python")
        self.assertRegex(prerequisites(), r"(?i)no `bash` and no Python|no bash and no Python")


FINISH = ROOT / "skills" / "specwright-finish" / "SKILL.md"


def resume_section():
    s = section(mode_text(FINISH, "resume", "store", "gitbutler"), r"Resume\b")
    assert s, "specwright-finish SKILL.md has no ## Resume section"
    return s


def resume_row(s, facts):
    """The next-step table row whose first cell is `facts`, as its second cell; '' when there is none."""
    m = re.search(r"^\|\s*" + facts + r"\s*\|(.*)\|\s*$", s, re.M)
    return m.group(1) if m else ""


class ChangeFinishResume(unittest.TestCase):
    def test_archive_checks_recorded_branch_before_moving(self):
        context = read(ROOT / "templates" / "openspec" / "config.yaml")
        self.assertRegex(context, r"Branch record gate before moving an active change")
        gate = find_block(read(FINISH), r"Branch record gate[.]", r"Before OpenSpec archive") or ""
        self.assertIn("specwright-branch.txt", gate)
        self.assertRegex(gate, r"record is absent.+active branch differs from `legacy_branch`, stop")
        self.assertIn("or syncing its specs", context)

    def test_finish_resume_deletes_a_merged_branch_without_merging(self):
        text, s = mode_text(FINISH, "resume", "store", "gitbutler"), resume_section()
        self.assertLess(text.index("## Resume"), text.index("1. **Branch:**"), "Resume does not sit before the normal steps")
        for fact in ("A", "M", "B"):
            self.assertRegex(s, r"\*\*%s\*\*" % fact, f"Resume does not define fact {fact}")
        proof = section(text, r"Local merge evidence")
        self.assertRegex(proof, r"git log --first-parent[^\n]+Specwright-Merge", "M is not read from main's first-parent history")
        self.assertRegex(proof, r"merge: <change-name>", "M does not name the exact merge subject")
        row = resume_row(s, "M and B")
        self.assertRegex(row, r"(?i)no (new )?merge", "M and B may merge again")
        self.assertTrue(resume_row(s, "M, not B"), "no row for a repo that is done (M, not B)")

    def test_resume_merge_requires_branch_tip_on_main(self):
        s = resume_section()
        m = re.search(r"\*\*M\*\*[^\n]*", s)
        self.assertTrue(m, "Resume does not define fact M")
        fact = m.group(0)
        self.assertIn("git merge-base --is-ancestor <branch> <main>", fact,
                      "M does not require the branch tip to be on main, so an archive-recovery branch made after the merge counts as merged")
        self.assertRegex(fact, r"(?i)\bB\b|exists", "the tip check is not limited to a branch that exists")

    def test_finish_resume_pr_mode_ships_without_a_second_archive_commit(self):
        s = resume_section()
        self.assertRegex(s, r"(?i)never repeat|not repeat", "Resume does not forbid repeating a done step")
        row = resume_row(s, r"`pr`, A on branch[^|]*")
        self.assertRegex(row, r"(?i)\bship\b", "pr mode with A on the branch does not go to ship")
        self.assertRegex(row, r"(?i)idempotent", "the ship row does not say push and PR are idempotent")
        self.assertNotRegex(row, r"(?i)archive commit", "the pr row repeats the archive commit")
        merged = resume_row(s, r"`pr`, [^|]*PR merged[^|]*")
        self.assertRegex(merged, r"After the PR is merged", "a merged PR does not go to the cleanup")
        self.assertRegex(merged, r"(?i)not ship", "a merged PR may be shipped again")

    def test_resume_pr_mode_keeps_an_open_code_pr(self):
        s = resume_section()
        local = resume_row(s, r"store done[^|]*code branch with commits[^|]*")
        self.assertRegex(s, r"(?m)^\|\s*store done[^|]*code branch with commits[^|]*`local`", "the code-merge row is not restricted to local mode")
        self.assertRegex(local, r"(?i)code merge", "the local row no longer merges the code branch")
        open_pr = resume_row(s, r"`pr`, store done[^|]*code branch with commits[^|]*(?:no PR|open PR)[^|]*")
        self.assertTrue(open_pr, "no pr-mode row for a store done, code branch with commits, no PR or an open PR")
        self.assertRegex(open_pr, r"`fresh-pr`", "the open-PR row does not hand off to fresh-pr ship")
        self.assertRegex(open_pr, r"(?i)\bship\b", "the open-PR row does not ship")
        self.assertRegex(open_pr, r"(?i)merge nothing|no merge|not merge", "the open-PR row may merge the code branch")
        self.assertRegex(open_pr, r"(?i)delete nothing|no delet|not delete", "the open-PR row may delete the code branch")
        closed = resume_row(s, r"`pr`, store done[^|]*code branch with commits[^|]*closed[^|]*")
        self.assertTrue(closed, "no pr-mode row for a code PR closed unmerged")
        self.assertRegex(closed, r"(?i)\breport\b.*\bask\b", "the closed-PR row does not report and ask")
        self.assertRegex(closed, r"(?i)merge nothing|no merge|not merge", "the closed-PR row may merge")
        self.assertRegex(closed, r"(?i)delete nothing|no delet|not delete", "the closed-PR row may delete the branch")

    def test_finish_resume_stops_on_dirty_archive_paths(self):
        s = resume_section()
        block = find_block(s, r"<P>/changes/<change-name>/", r"archive directory", r"\bstop\b")
        self.assertTrue(block, "Resume does not stop on uncommitted changes under the change or archive directory")
        self.assertRegex(block, r"(?i)\blist", "the stop does not list the files")
        self.assertRegex(block, r"(?i)\bask\b", "the stop does not ask the user")
        self.assertNotRegex(s, r"(?i)planning-only marker.{0,80}(write|add)s? ", "Resume writes the planning-only marker")

    def test_finish_resume_reports_nothing_to_finish_only_when_all_done(self):
        text, s = mode_text(FINISH, "resume", "store", "gitbutler"), resume_section()
        block = find_block(s, r"Nothing to finish")
        self.assertTrue(block, "Resume never reports Nothing to finish")
        self.assertRegex(block, r"(?i)only when every repo", "Nothing to finish is not limited to every repo being done")
        rest = text.replace(s, "")
        line = next((l for l in rest.splitlines() if "Nothing to finish" in l), "")
        self.assertRegex(line, r"(?i)resume|every repo", "step 1 still reports Nothing to finish without checking every repo")
        self.assertTrue(resume_row(s, r"store done[^|]*code branch with commits[^|]*"), "no row for a store done and the code merge pending")

    def test_resume_runs_the_planning_only_test_before_the_archive_commit(self):
        text, s = all_text(FINISH), resume_section()
        self.assertRegex(s, r"(?i)top to bottom", "Resume does not say the rows are checked top to bottom")
        self.assertRegex(s, r"(?i)first match wins", "Resume does not say the first matching row wins")
        row = resume_row(s, r"archive paths uncommitted, no A")
        self.assertTrue(row, "no Resume row for archive paths uncommitted and no A")
        self.assertRegex(row, r"steps 1-3 in order", "the no-A row does not run steps 1-3 in order")
        self.assertRegex(row, r"(?is)planning-only test.*archive commit", "the no-A row does not run the planning-only test before the archive commit")
        self.assertLess(s.index("archive paths uncommitted, no A"), s.index("| A on branch, not M"), "the no-A row is not the first row")
        self.assertNotIn("step 3, as today", s, "the no-A row still skips the planning-only test")
        self.assertNotRegex(text, r"A resume writes no planning-only marker", "the old no-marker sentence contradicts the no-A row")
        self.assertRegex(s, r"(?i)once A exists, a resume never writes the marker", "a resume that finds A may write the marker")

    def test_resume_planning_only_finished_is_done(self):
        s = resume_section()
        done = resume_row(s, r"code repo with no A, M or B[^|]*`code_changes: none`[^|]*")
        self.assertTrue(done, "no Resume row for a code repo with no A, M or B beside a finished store whose archive is marked planning-only")
        self.assertRegex(done, r"(?i)\bdone\b", "the planning-only row does not finish the code repo")
        ask = resume_row(s, r"code repo with no A, M or B[^|]*no such marker[^|]*")
        self.assertTrue(ask, "no Resume row for a code repo with no A, M or B and no planning-only marker")
        self.assertRegex(ask, r"(?i)\breport\b.*\bask\b", "without the marker the row does not report and ask")
        self.assertLess(s.index("`code_changes: none`"), s.index("no such marker"), "the marker row is not checked before the ask row")
        self.assertIn("git show --name-only --format= <A>", s, "the marker path is not read from the store's A")
        self.assertRegex(s, r"git show <main>:<", "the marker is not read from <main>")
        self.assertIn(r"^code_changes:\s*none\s*$", s, "the marker test is not the one find_marker uses")

    def test_resume_store_only_recovery_leaves_the_code_repo(self):
        text, s = mode_text(FINISH, "resume", "store", "gitbutler"), resume_section()
        row = resume_row(s, r"code repo, [^|]*`Archive-Scope: store-only`[^|]*")
        self.assertTrue(row, "no Resume row for a store archive marked Archive-Scope: store-only")
        self.assertRegex(row, r"(?i)\breport\b", "the store-only row does not report the code branch's state")
        self.assertRegex(row, r"(?i)touch nothing", "the store-only row may touch the code repo")
        self.assertRegex(row, r"(?i)\bdone\b", "the store-only row does not count as done")
        bullet = find_block(s, r"Archive-Scope: store-only", r"Nothing to finish", r"touches? nothing|no code merge")
        self.assertTrue(bullet, "Resume never says a store-only archive counts as done for Nothing to finish")
        self.assertLess(s.index("`Archive-Scope: store-only`"), s.index("| M and B"), "the store-only row is not above M and B")
        self.assertIn("git log -1 --format=%B <A>", s, "Resume does not read the marker from the newest store A's body")
        steps = section(text, r"Steps")
        step1 = steps[:steps.index("2. **Planning-only test**")]
        step3 = steps[steps.index("3. **Archive commit**"):steps.index("4. **Finish**")]
        self.assertIn("Archive-Scope: store-only", step1, "step 1's store-backed recovery does not mention the marker line")
        self.assertRegex(step3, r"Archive-Scope: store-only", "step 3 never writes the marker line")
        self.assertRegex(step3, r"(?is)store-backed.*chore/archive-<change-name>.*Archive-Scope: store-only|"
                                r"Archive-Scope: store-only.*store-backed.*chore/archive-<change-name>",
                         "step 3 does not tie the marker line to a store-backed change on the recovery branch")

    def test_finish_resume_reports_no_archive_found(self):
        s = resume_section()
        block = find_block(s, r"no archive of", r"(?i)do nothing|no commit")
        self.assertTrue(block, "Resume does not report that no archive of the change was found")
        self.assertRegex(block, r"(?i)none of|no fact|not found", "the no-archive report is not tied to finding no fact")
        self.assertRegex(s, r"\^\[a-z\]\+\\\(<change-name>\\\): archive change\$", "the archive subject regex is missing")
        self.assertRegex(s, r"chore/archive-<change-name>.{0,120}\*/<change-name>", "the branch lookup lacks the recovery and glob fallbacks")

    def fact_a(self):
        m = re.search(r"\*\*A\*\*[^\n]*", resume_section())
        self.assertTrue(m, "Resume does not define fact A")
        return m.group(0)

    def test_finish_resume_finds_archive_directory_on_main(self):
        a = self.fact_a()
        self.assertIn("git ls-tree -d --name-only <main> -- <P>/changes/archive/", a, "fact A does not look for the archive directory on main with ls-tree")
        self.assertRegex(a, r"(?i)last path component", "fact A does not match the ls-tree output on its last path component")
        self.assertRegex(a, r"<archived-name>", "fact A does not match the archived name")
        self.assertIn(r"^[a-z]+\(<change-name>\): archive change$", a, "fact A lost the archive subject match")

    def test_finish_resume_archive_match_is_exact(self):
        a = self.fact_a()
        self.assertIn(r"^\d{4}-\d{2}-\d{2}-<change-name>$", a, "the dated-name match is not anchored on both ends")
        self.assertRegex(a, r"(?i)never a substring", "fact A does not forbid a substring match")
        self.assertRegex(a, r"(?i)dated name itself|as is", "a change name that already has a date is not matched as is")

    def test_finish_resume_merged_pr_without_branch_is_done(self):
        s = resume_section()
        row = resume_row(s, r"`pr`, the branch's PR merged, not B[^|]*")
        self.assertTrue(row, "no Resume row for a merged PR with no branch")
        self.assertRegex(row, r"closed-check", "the row does not run the issues-left-open backstop")
        self.assertIn("discover", row + s, "the merged PR is not found with discover")
        self.assertRegex(s, r"`newest`[^\n]*discover|discover[^\n]*`newest`", "the branch's PR is not the newest one discover lists")
        self.assertNotRegex(row, r"git branch -[dD]", "the row deletes a branch that is already gone")
        self.assertRegex(row, r"(?i)no branch delet", "the row does not forbid a branch deletion")
        self.assertRegex(row, r"(?i)repo done|\bdone\b", "the row does not count the repo as done")

    def test_finish_resume_merged_pr_with_branch_runs_cleanup(self):
        s = resume_section()
        row = resume_row(s, r"`pr`, the branch's PR merged, B[^|]*")
        self.assertTrue(row, "no Resume row for a merged PR whose branch exists")
        self.assertRegex(row, r"After the PR is merged", "the B row does not keep the cleanup")
        self.assertRegex(row, r"(?i)not ship", "the B row may ship again")
        self.assertLess(s.index("PR merged, B |"), s.index("PR merged, not B |"), "the B row is not checked before the not-B row")

    def test_finish_resume_merged_pr_rows_come_before_m_rows(self):
        """First match wins: a pr-mode merged PR must reach its rows even when main has `merge: <change-name>` (a merged
        PR that kept that subject, or cleanup interrupted after the branch was deleted), or the backstop is skipped."""
        s = resume_section()
        for m_row in ("| M and B |", "| M, not B |"):
            for pr_row in ("PR merged, B |", "PR merged, not B |"):
                self.assertLess(s.index(pr_row), s.index(m_row), f"{pr_row!r} is checked after {m_row!r}")

    def test_finish_resume_backstop_exit_3_is_not_done(self):
        s = resume_section()
        row = resume_row(s, r"`pr`, the branch's PR merged, not B[^|]*")
        self.assertRegex(row, r"exits? 3", "the not-B row does not handle closed-check exit 3")
        self.assertRegex(row, r"(?i)not done", "closed-check exit 3 does not leave the repo not done")
        self.assertRegex(row, r"(?i)backstop did not run", "the report does not say the backstop did not run")
        block = find_block(s, r"Nothing to finish", r"exit 3")
        self.assertTrue(block, "the Nothing to finish rule does not count a backstop exit 3 as not done")

    def test_finish_resume_local_bulk_archive_on_main_is_done(self):
        s = resume_section()
        row = resume_row(s, r"`local`, A on main through the archive directory, not M, not B[^|]*")
        self.assertTrue(row, "no Resume row for a local archive that reached main through another change's merge")
        self.assertRegex(row, r"(?i)repo done", "the local bulk-archive row does not finish the repo")
        self.assertLess(s.index("| M, not B"), s.index("`local`, A on main through the archive directory"), "the local row is not after M, not B")

    def test_finish_resume_pulls_main_before_no_archive(self):
        """A cleanup can delete the branch before main is pulled: locally A, M and B are all false although the PR merged.
        pr mode looks for the merged PR and pulls main before it reports that no archive was found."""
        text = mode_text(FINISH, "resume", "store", "gitbutler")
        at = text.index("None of A, M, B in any repo")
        rule = text[at:text.index("\n", at)]
        no_archive = rule.index("no archive of `<change-name>` was found")
        before = rule[:no_archive]
        self.assertRegex(before, r"`pr` mode", "the no-archive rule has no pr-mode check")
        self.assertRegex(before, r"discover", "the branch's PR is not looked up before reporting no archive")
        self.assertRegex(before, r"newest PR is merged", "main is pulled for an older merged PR, not the newest one")
        self.assertRegex(before, r"read the three facts again", "the facts are not read again after the pull")

    def test_finish_resume_merged_pr_is_the_newest_of_any_state(self):
        """A reused branch name can leave an older generation's merged PR behind a newer open one: `--state merged` would
        hide the newer PR and finish the new change on the old archive. The branch's PR is the newest of any state."""
        s = resume_section()
        at = s.index("The branch's PR is")
        rule = s[at:s.index("\n", at)]
        self.assertRegex(rule, r"discover[^`]*--base <main>`", "the branch's PR is not found with discover")
        self.assertNotRegex(rule, r"discover[^`]*--state merged", "discover filters out a newer open or closed PR")
        self.assertRegex(rule, r"`newest`", "the branch's PR is not discover's newest")
        self.assertRegex(rule, r"(?i)reused", "a newer unmerged PR beside an older merged one is not treated as a reused name")
        self.assertRegex(rule, r"(?i)\bask", "a reused branch name does not ask the user")
        self.assertRegex(rule, r"(?i)never `closed-check` the older", "the older merged PR still gets the backstop")

    def test_finish_resume_reused_branch_rule_takes_precedence(self):
        """First match wins in the table, so the reused-name stop must say it comes first, except that a branch with an
        open newest PR is the current change in progress and still ships."""
        s = resume_section()
        at = s.index("The branch's PR is")
        rule = s[at:s.index("\n", at)]
        self.assertRegex(rule, r"checked before[^.]*any table row", "the reused-name rule does not take precedence over the table")
        self.assertRegex(rule, r"no-archive report", "a reused name can still reach the no-archive report")
        self.assertRegex(rule, r"B holds and the newest PR is open", "an in-progress branch with an open newest PR no longer ships")

    def test_finish_resume_merged_pr_without_branch_refreshes_main(self):
        """A stale local main has no archive although the merged PR brought it: the not-B row refreshes main (guarded) and
        reads A again in the planning repo only."""
        s = resume_section()
        row = resume_row(s, r"`pr`, the branch's PR merged, not B[^|]*")
        self.assertRegex(row, r"(?i)already pulled", "the row pulls a repo twice in one run")
        self.assertRegex(row, r"(?i)read A again", "A is not read again on the refreshed main")
        self.assertRegex(row, r"(?i)planning repo", "the A re-read is not limited to the planning repo")
        self.assertRegex(row, r"A present[^;.]*closed-check", "A present does not lead to closed-check")

    def test_finish_resume_merged_pr_without_archive_after_refresh_not_done(self):
        row = resume_row(resume_section(), r"`pr`, the branch's PR merged, not B[^|]*")
        self.assertRegex(row, r"(?i)A absent", "the row has no A-absent outcome")
        self.assertRegex(row, r"(?i)did not bring the archive to `?<?main", "the report does not say the PR missed the archive")
        self.assertRegex(row, r"(?i)no backstop", "the A-absent outcome still runs the backstop")
        self.assertRegex(row, r"(?i)repo not done", "the A-absent outcome counts the repo as done")

    def test_finish_resume_store_code_repo_needs_no_archive(self):
        row = resume_row(resume_section(), r"`pr`, the branch's PR merged, not B[^|]*")
        self.assertRegex(row, r"(?i)store-backed code repo never has A", "the row does not exempt the store-backed code repo from A")
        self.assertRegex(row, r"(?i)code repo[^;]*closed-check`?, repo done", "the store-backed code repo is not done after closed-check")

    def test_finish_resume_reused_check_precedes_no_archive_report(self):
        s = resume_section()
        at = s.index("The branch's PR is")
        self.assertLess(at, s.index("None of A, M, B in any repo"), "the reused-name rule is not before the no-archive rule")
        self.assertLess(at, s.index("\n| Facts |"), "the reused-name rule is not before the table")
        rule = s[at:s.index("\n", at)]
        self.assertRegex(rule, r"(?i)once per repo", "discover is not run once per repo")
        self.assertRegex(rule, r"(?i)same result", "the reused-name check does not read the same discover result")
        self.assertRegex(rule, r"(?i)before the no-archive report, any pull, or any table row", "the reused-name stop does not precede the no-archive report, a pull and the table")
        self.assertRegex(rule, r"(?i)newer closed-unmerged PR", "a newer closed PR is not a reused name")
        self.assertRegex(rule, r"(?i)newer open PR with B false", "a newer open PR with no branch is not a reused name")

    def test_finish_resume_closed_pr_row_defers_to_reused_rule(self):
        m = re.search(r"^\|\s*(`pr`, store done; code branch with commits, the newest PR closed unmerged[^|]*)\|", resume_section(), re.M)
        self.assertTrue(m, "no Resume row for a code branch whose newest PR was closed")
        self.assertRegex(m.group(1), r"no older merged PR", "the closed-PR row does not exclude a reused name")
        self.assertRegex(m.group(1), r"reused-name rule above", "the closed-PR row does not defer to the reused-name rule")

    def test_finish_resume_closed_pr_row_reports_closed_pr(self):
        row = resume_row(resume_section(), r"`pr`, store done; code branch with commits, the newest PR closed unmerged[^|]*")
        self.assertTrue(row, "no Resume row for a code branch whose newest PR was closed")
        self.assertRegex(row, r"report the closed PR and ask", "the closed-PR row does not report the PR")
        self.assertRegex(row, r"Merge nothing, delete nothing", "the closed-PR row may merge or delete")

    def test_finish_resume_local_archive_directory_alone_asks(self):
        """A reused change name can match an older generation's archive directory, so the directory alone does not finish
        the repo: the row shows the directory and the commit that added it and asks."""
        row = resume_row(resume_section(), r"`local`, A on main through the archive directory, not M, not B[^|]*")
        self.assertRegex(row, r"(?i)\bask", "the row declares the repo done on the directory alone")
        self.assertRegex(row, r"the commit that added it", "the row does not show the commit that added the directory")
        self.assertRegex(row, r"git log -1[^`]*<main> -- ", "the row does not find that commit with git log on main")
        self.assertRegex(row, r"(?i)reused", "the row does not say why it asks (a reused change name)")
        self.assertRegex(row, r"(?i)\bno\b[^|]*touch nothing", "a no does not leave the repo untouched")

    def merged_bullet(self):
        text = mode_text(FINISH, "cleanup", "store", "gitbutler")
        at = text.index("- **After the PR is merged**")
        return text[at:text.index("\n\n", at)]

    def test_finish_cleanup_runs_branch_check_before_deleting(self):
        b = self.merged_bullet()
        check = re.search(r"branch-check", b)
        self.assertTrue(check, "After the PR is merged never runs `branch-check`")
        self.assertRegex(b, r"delete: true", "the cleanup does not delete only on `delete: true`")
        self.assertRegex(b, r"`lacking`", "the cleanup does not report the `lacking` commits")
        self.assertRegex(b, r"`head_unknown`", "the cleanup does not report `head_unknown`")
        self.assertRegex(b, r"--head <head_sha>", "`branch-check` is not given `--head`")
        self.assertRegex(b, r"discover[^`]*--state merged", "`--head` does not come from `discover --state merged`")
        self.assertRegex(b, r"`head_sha`", "`--head` is not `discover`'s `head_sha`")
        self.assertNotRegex(b, r"-D` only when the PR is MERGED and its `headRefOid` equals the local branch tip",
                            "the cleanup still deletes with -D when headRefOid equals the local tip")
        self.assertNotIn("force_delete_allowed", all_text(FINISH), "finish still mentions `force_delete_allowed`")

    def test_finish_resume_m_and_b_in_pr_mode_needs_no_pr(self):
        """A merged PR matches an earlier row, so pr mode reaches M and B only after a local merge, with no PR to give
        `--head`. M already puts the tip on main, so `branch-check` runs without `--head` and still decides the deletion."""
        row = resume_row(resume_section(), "M and B")
        self.assertRegex(row, r"`pr` mode", "the M and B row has no pr-mode path")
        self.assertNotRegex(row, r"After the PR is merged", "M and B in pr mode still needs a merged PR's head")
        check = re.search(r"branch-check[^;]*without `--head`", row)
        self.assertTrue(check, "M and B in pr mode does not run `branch-check` without `--head`")
        self.assertRegex(row, r"`lacking`", "the row does not report the `lacking` commits")
        self.assertRegex(row, r"(?i)no `closed-check`", "the row runs the backstop for a PR that does not exist")

    def test_finish_resume_archive_directory_is_planning_repo_only(self):
        s = resume_section()
        a = self.fact_a()
        self.assertRegex(a, r"(?i)planning repo only", "the archive-directory source is not limited to the planning repo")
        self.assertRegex(a, r"(?i)never[^.;]*code repo", "fact A does not say the directory never gives the code repo an A")
        self.assertTrue(resume_row(s, r"code repo with no A, M or B; store done; no such marker"), "the code repo's existing no-A rows are gone")


class FinishAgentMerge(unittest.TestCase):
    """add-agent-merge: with `pr.merge: agent` finish hands the PR to watch and deletes the remote branch at the merged head."""

    def pr_bullets(self):
        pr = section(mode_text(FINISH, "fresh-pr"), r"pr\b")
        self.assertTrue(pr, "specwright-finish has no `## pr` section")
        return pr

    def handback_bullet(self):
        b = find_block(self.pr_bullets(), r"hand back")
        self.assertTrue(b, "the pr path has no hand-back bullet")
        return b

    def test_finish_pr_agent_mode_starts_watch(self):
        b = self.handback_bullet()
        self.assertRegex(b, r"pr\.merge: agent", "the pr path does not branch on `pr.merge: agent`")
        agent = re.search(r"pr\.merge: agent[^.]*\bwatch\b", b, re.S)
        self.assertTrue(agent, "agent mode does not start watch")
        self.assertRegex(b, r"(?i)start\w* .{0,40}\*\*watch\*\*.{0,60}run login|run login.{0,60}\*\*watch\*\*",
                         "watch is not started with the run login")
        ready = b.index("Ready to merge on GitHub")
        self.assertGreater(ready, b.index("pr.merge: agent"), "`Ready to merge on GitHub` is not placed after the agent-mode branch")
        self.assertRegex(b[b.index("pr.merge: agent"):ready], r"(?i)\bnot\b|never|instead|only",
                         "agent mode is not kept apart from `Ready to merge on GitHub`")
        self.assertRegex(b, r"pr\.merge: user", "the user-mode report is not tied to `pr.merge: user`")
        self.assertRegex(b, r"(?i)do(es)? not (print|report)[^.]*Ready to merge on GitHub|no `Ready to merge on GitHub`|without `Ready to merge on GitHub`",
                         "agent mode does not say it prints no `Ready to merge on GitHub`")

    def test_finish_pr_agent_mode_hands_back_to_watch_that_started_it(self):
        b = self.handback_bullet()
        self.assertRegex(b, r"\*\*watch\*\* started this archive", "the hand-back to the watch that started the archive is gone")
        self.assertIn("pr.merge: agent", b, "the hand-back bullet has no agent-mode branch")
        self.assertLess(b.index("started this archive"), b.index("pr.merge: agent"),
                        "the hand-back to a watch that started the archive does not come first")

    def test_finish_pr_agent_mode_ship_failure_no_watch(self):
        pr = self.pr_bullets()
        ship = pr.index("**ship**")
        b = self.handback_bullet()
        self.assertRegex(b, r"(?i)failed \*\*ship\*\*[^.]*starts? no \*\*watch\*\*",
                         "a failed ship does not start no watch")
        self.assertLess(ship, pr.index("pr.merge: agent"), "the ship bullet does not come before the agent-mode watch")

    def test_finish_never_merge_is_scoped_to_user_mode(self):
        pr = self.pr_bullets()
        never = re.search(r"Never merge the PR", pr)
        self.assertTrue(never, "the pr path lost its `Never merge the PR` rule")
        around = pr[max(0, never.start() - 160):never.end() + 80]
        self.assertRegex(around, r"pr\.merge: user", "`Never merge the PR` is not scoped to `pr.merge: user`")
        self.assertRegex(pr, r"(?i)agent.{0,80}\bwatch\b.{0,80}merg|\bwatch\b.{0,80}merges", "finish does not say that in agent mode watch merges")

    def test_finish_resume_delete_remote_agent_mode_only(self):
        b = ChangeFinishResume.merged_bullet(self)
        self.assertRegex(b, r"delete-remote", "After the PR is merged never runs `delete-remote`")
        d = b.index("delete-remote")
        self.assertLess(b.index("branch-check"), d, "`delete-remote` does not run after `branch-check`")
        tail = b[d - 300:d + 700]
        self.assertRegex(tail, r"pr\.merge: agent", "`delete-remote` is not limited to `pr.merge: agent`")
        self.assertRegex(tail, r"delete_branch", "`delete-remote` ignores `delete_branch`")
        self.assertRegex(b, r"delete-remote[^`]*--head <head_sha>|--head <head_sha>[^`]*delete-remote",
                         "`delete-remote` is not given the merged head")
        self.assertRegex(b[d - 100:], r"<sw> as <run login> <sw> pr delete-remote", "`delete-remote` is not run fenced")
        for status in ("deleted", "gone", "moved", "based_on", "kept"):
            self.assertRegex(b[d:], r"`%s`" % status, "`delete-remote` status `%s` is not handled" % status)
        self.assertRegex(b[d:], r"(?i)exit 3", "`delete-remote` exit 3 is not handled")
        self.assertRegex(b, r"pr\.merge: user", "user mode is not said to keep the remote branch")

    def test_finish_local_merge_ignores_pr_merge(self):
        local = section(mode_text(FINISH, "fresh-local"), r"local\b")
        self.assertTrue(local, "specwright-finish has no `## local` section")
        self.assertNotRegex(local, r"pr\.merge|delete-remote|merge_method", "the local path reads `pr.merge`")
        self.assertRegex(mode_text(FINISH, "fresh-local", "store"), r"(?i)`local`[^.]*(ignores|never reads)[^.]*`pr\.merge`|`pr\.merge`[^.]*(ignored|not read)[^.]*`local`|local[^.]*never[^.]*`pr\.merge`",
                         "finish does not say that `local` ignores `pr.merge`")


class FencedGitHubCalls(unittest.TestCase):
    """default-identity-fencing: main refreshes and pulls from GitHub run fenced, decided by the fetch URL."""

    def roadmap_status_bullet(self):
        b = find_block(mode_text(ROADMAP, "status", "store"), r"\*\*Main branches\.\*\*")
        self.assertTrue(b, "roadmap has no Main branches rule")
        return b

    def pull_bullet(self):
        text = mode_text(FINISH, "cleanup", "store", "gitbutler")
        at = text.index("- **After the PR is merged**")
        return text[at:text.index("\n\n", at)]

    def test_local_finish_never_resolves(self):
        # PR #82: finish: local makes no GitHub call, so with no gh account it hands `run login: none` instead of stopping
        finish = mode_text(FINISH, "resume", "store", "gitbutler")
        run_login = finish[finish.index("**Run login.**"):].split("\n", 1)[0]
        self.assertRegex(run_login, r"(?is)--resolve[^.]*only when a GitHub call[^.]*first needs it",
                         "finish resolves the run login before any GitHub call needs it")
        self.assertRegex(run_login, r"(?is)`local` merge[^.]*never resolves", "the local merge may resolve the run login")
        self.assertRegex(run_login, r"(?is)failed `--resolve` on that path is not a stop", "a failed resolve stops a local finish")
        offer = find_block(finish, r"project\.roadmap", r"(?i)\boffer")
        self.assertRegex(offer, r"`run login: none`", "finish -> roadmap cannot hand a run with no login")
        self.assertRegex(self.roadmap_status_bullet(), r"(?is)handed `run login: none` means local refs only",
                         "roadmap has no meaning for a handed `run login: none`")
        step4 = next((l for l in mode_text(ROADMAP, "next").splitlines() if l.startswith("4. Start `/opsx:propose")), "")
        self.assertRegex(step4, r"(?is)`run login: none` as this step was handed it",
                         "roadmap next does not pass a handed `run login: none` on to the gate")

    def test_roadmap_init_close_pulls_fenced(self):
        c = committing_project_files()
        self.assertRegex(c, r"(?is)github\.com[^.]*\[as\] git pull|\[as\] git pull[^.]*github\.com|fetch URL", "the pull is not tied to a github.com fetch URL")
        self.assertRegex(c, r"(?is)(refus|non-zero|fail)[^.]*\bstop", "a refused or failed pull does not stop")
        self.assertRegex(c, r"(?i)nothing (is )?branched|branch nothing|before (any )?branch", "a failed pull may still branch")

    def test_finish_post_merge_check_fenced_with_repo(self):
        b = self.pull_bullet()
        self.assertNotRegex(b, r"(?<!<run login> )gh pr view <branch>", "finish still runs plain `gh pr view <branch>`")
        view = re.search(r"<sw> as <run login> gh pr view <branch>[^`]*", b)
        disc = re.search(r"<sw> as <run login> <sw> pr[^`]*discover[^`]*", b)
        self.assertTrue(view or disc, "the post-merge check is neither a fenced `gh pr view` nor a fenced `discover`")
        if view:
            self.assertIn("--repo <owner>/<name>", view.group(0), "the fenced `gh pr view` does not name the repository")

    def test_finish_post_merge_check_exit3_stops(self):
        b = self.pull_bullet()
        m = re.search(r"(?i)exit 3[^.;]*", b)
        self.assertTrue(m, "the post-merge check never handles exit 3")
        self.assertRegex(m.group(0), r"(?i)stop", "exit 3 does not stop")
        self.assertRegex(b, r"(?is)exit 3.{0,200}(neither|not)[^.]*merged", "exit 3 may be read as merged or unmerged")

    def test_finish_pull_fenced_stops_on_failure(self):
        b = self.pull_bullet()
        self.assertRegex(b, r"(?is)non-zero[^.;]*stop|stop[^.;]*non-zero", "a failed post-merge pull does not stop")
        self.assertRegex(b, r"(?i)delete no branch", "a failed pull may still delete a branch")
        self.assertRegex(b, r"(?i)show the error|report the error", "a failed pull does not show the error")

    def test_finish_non_github_pull_runs_plain(self):
        self.assertRegex(self.pull_bullet(), r"(?i)plain[^;]*outside the configured GitHub host",
                         "finish does not run a non-GitHub pull plain")

    def test_commit_and_finish_handoffs_pass_run_login(self):
        commit = read(COMMIT)
        pr = next((l for l in commit.splitlines() if l.startswith("- `pr` →")), "")
        self.assertTrue(pr, "commit has no `pr` hand-off")
        self.assertRegex(pr, r"(?i)run login", "commit -> ship does not pass the run login")
        finish = modes_text(FINISH, ("fresh-pr",), ("fresh-local",))
        ship = next((l for l in finish.splitlines() if l.startswith("- Run `specwright-pr` **ship**")), "")
        self.assertRegex(ship, r"(?i)run login", "finish -> ship does not pass the run login")
        offer = find_block(finish, r"project\.roadmap", r"(?i)\boffer")
        self.assertRegex(offer, r"(?i)run login", "finish -> the roadmap offer does not pass the run login")
        self.assertRegex(finish, r"(?s)\*\*Run login\.\*\*.{0,1200}(cannot|can't) find[^.]*stop", "finish does not stop when a handed-off step has no run login")

    def test_roadmap_next_hands_off_run_login(self):
        step4 = next((l for l in mode_text(ROADMAP, "next").splitlines() if l.startswith("4. Start `/opsx:propose")), "")
        self.assertRegex(step4, r"run login: <login>", "roadmap next does not hand its run login to the branch gate")
        self.assertRegex(step4, r"(?i)with fencing off .*`ambient`; do not look up a stored account",
                         "ambient mode must not try to bind a stored login")
        self.assertRegex(step4, r"(?i)user-started step has no binding yet.*--resolve.*`run login: none`",
                         "only a user-started, unbound fenced step resolves the account")
        self.assertNotRegex(step4, r"(?i)gate resolves", "roadmap next leaves the resolve to the handed-off gate")

    def test_store_login_chosen_per_repo(self):
        # PR #82: a handed run login is the code repo's; the store keeps planning_store.login.
        finish = mode_text(FINISH, "fresh-pr", "store", "gitbutler")
        run_login = finish[finish.index("**Run login.**"):].split("\n", 1)[0]
        self.assertRegex(run_login, r"(?is)store[^.]*`planning_store\.login`[^.]*else[^.]*run login",
                         "finish does not use planning_store.login, else the code repo's run login")
        pr = mode_text(PR_SKILL, "ship", "store")
        settings = next((l for l in pr.splitlines() if "**Settings per repo:**" in l), "")
        self.assertTrue(settings, "specwright-pr has no Settings per repo block")
        self.assertRegex(settings, r"(?i)empty store login means the run login", "specwright-pr: an empty store login has no fallback")
        self.assertRegex(settings, r"(?i)handed run login never replaces a set `planning_store\.login`",
                         "specwright-pr: a handed run login may replace planning_store.login")


class InstallSettingsKeys(unittest.TestCase):
    """Install Steps 6-7 compare settings by dotted path; commented-out template keys are optional (#78)."""

    def s6(self):
        s = step(read(INSTALL), "Step 6")
        self.assertTrue(s, "the install guide's prompt has no Step 6")
        return s

    def test_install_compares_dotted_paths(self):
        s6 = self.s6()
        self.assertRegex(s6, r"(?i)dotted path", "Step 6 does not compare keys by dotted path")
        self.assertRegex(s6, r"(?i)never by (the )?bare (key )?name", "Step 6 does not forbid comparing bare names")
        self.assertRegex(s6, r"planning_store\.login", "Step 6 gives no example of the same name at two paths")

    def test_install_step6_commented_paths_optional(self):
        s6 = self.s6()
        self.assertRegex(s6, r"(?is)comment(ed)?[- ]out.{0,300}optional", "commented-out template paths are not optional")
        self.assertRegex(s6, r"(?is)comment(ed)?[- ]out.{0,600}never (list|listed).{0,40}remov",
                         "a commented-out path the project sets may still be listed as removed")
        self.assertRegex(s6, r"(?is)indentation.{0,80}#|#.{0,80}indentation", "the path of a commented-out line is not read from its indentation after #")

    def test_install_step6_never_adds_commented(self):
        s6 = self.s6()
        self.assertRegex(s6, r"(?is)comment(ed)?[- ]out.{0,600}never add", "Step 6 may add a commented-out key")

    def test_install_reviewer_entries_user_data(self):
        s6 = self.s6()
        self.assertRegex(s6, r"pr\.reviewers\.", "pr.reviewers entries are not named")
        self.assertRegex(s6, r"planning_store\.reviewers\.", "planning_store.reviewers entries are not named")
        self.assertRegex(s6, r"(?is)user data.{0,200}never (compared|compare)", "reviewer entries are still compared")

    def test_install_step7_uncommented_only(self):
        s7 = step(read(INSTALL), "Step 7")
        self.assertTrue(s7, "the install guide's prompt has no Step 7")
        self.assertRegex(s7, r"(?is)every uncommented (dotted )?path", "Step 7 requires keys the template only has commented out")
        self.assertRegex(s7, r"(?is)every uncommented (dotted )?path.{0,200}unless the user chose otherwise in Step 6",
                         "Step 7's compared-path rule lost the consent exemption")
        self.assertRegex(s7, r"(?is)(skip|do not check).{0,200}user data.{0,120}`release\.version_files\.`|`release\.version_files\.`.{0,120}user data",
                         "Step 7's compared-path rule does not exempt the user data entries")

    def test_install_step6_asks_before_removing(self):
        s6 = self.s6()
        self.assertRegex(s6, r"(?is)no longer has.{0,120}(list|ask).{0,80}before removing",
                         "the removed-key question is gone")


OPENSPEC_PIN_FILE = ROOT / "OPENSPEC_VERSION"


def openspec_pin():
    """The pinned OpenSpec version from OPENSPEC_VERSION."""
    assert OPENSPEC_PIN_FILE.is_file(), "OPENSPEC_VERSION is missing at the repo root"
    pin = read(OPENSPEC_PIN_FILE).strip()
    assert re.fullmatch(r"\d+\.\d+\.\d+", pin), f"OPENSPEC_VERSION does not hold a version: {pin!r}"
    return pin


def next_patch(pin):
    """The patch release after `pin` (1.16.0 -> 1.16.1): Step 3's newer-patch example."""
    major, minor, patch = pin.split(".")
    return f"{major}.{minor}.{int(patch) + 1}"


def pin_drift(readme, contributing, pin, extra=(), badge=True):
    """The README and CONTRIBUTING lines (and `extra` (name, text) pairs) that disagree with the OpenSpec pin, as `file:line: text`.

    The README keeps the OpenSpec badge; the install commands and pin prose live on the pages `pin_pages()` lists."""
    out = []

    def name(fname, text, pos):
        n = text.count("\n", 0, pos) + 1
        out.append(f"{fname}:{n}: {text.splitlines()[n - 1].strip()}")

    for fname, text in (("README.md", readme), ("CONTRIBUTING.md", contributing), *extra):
        for m in re.finditer(r'npm i -g @fission-ai/openspec(@\S+?)?(?=[`\s)"\\,]|\.(?:\s|$)|$)', text):
            if m.group(1) not in ("@" + pin, "@<pin>"):
                name(fname, text, m.start())
        for m in re.finditer(r"`spec-driven`\s*\((\d[^)\s]*)\)", text):
            if m.group(1) != pin:
                name(fname, text, m.start())
        # Prose that spells the pin out: Step 1's comparison, the override note and report, examples, Stores note.
        for m in re.finditer(r"(?:\bnot\s+|`OPENSPEC_VERSION`,\s+|\(pinned\s+|\ba\s+pin\s+of\s+|pinned\s+OpenSpec,\s+)"
                             r"(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?)(?=[\s,)])", text):
            if m.group(1) != pin:
                name(fname, text, m.start(1))
        # OpenSpec uses an exact pin. A version floor for another tool is valid.
        for m in re.finditer(r"\bOpenSpec(?: CLI)?(?: version)?[ \t]+\d+\.\d+\.\d+\s+or\s+later", text):
            name(fname, text, m.start())
    if badge:
        b = re.search(r"badge/OpenSpec-([^-]+)-", readme)
        if not b or b.group(1) != pin:
            name("README.md", readme, b.start() if b else 0)
    return out


def pin_pages():
    """The docs pages that carry OpenSpec install commands or spell the pin out, as `pin_drift` extras."""
    return tuple((page.relative_to(ROOT).as_posix(), read(page)) for page in (INSTALL, REFERENCE, STORES))


class TestOpenSpecPin(unittest.TestCase):
    def test_install_commands_and_badge_match_pin(self):
        pin = openspec_pin()
        readme, contributing = read(README), read(CONTRIBUTING)
        self.assertEqual(pin_drift(readme, contributing, pin, pin_pages()), [], "lines disagree with OPENSPEC_VERSION")
        self.assertIn(f"npm i -g @fission-ai/openspec@{pin}", prerequisites(), "the prerequisites do not install the pin")
        s1 = step(read(INSTALL), "Step 1")
        self.assertIn(f"npm i -g @fission-ai/openspec@{pin}", s1 or "", "Step 1 does not install the pin")
        self.assertIn(f"npm i -g @fission-ai/openspec@{pin}", contributing, "CONTRIBUTING does not install the pin")
        self.assertRegex(contributing, r"(?s)upgrade.{0,200}OPENSPEC_VERSION", "the upgrade rule does not name OPENSPEC_VERSION")

    def test_pin_drift_names_disagreeing_line(self):
        pin = openspec_pin()
        install = read(INSTALL)
        drift = pin_drift(read(README), read(CONTRIBUTING), "1.15.0", pin_pages())
        line = next(i for i, l in enumerate(install.splitlines(), 1) if "**Prerequisites:**" in l)
        self.assertIn(f"npm i -g @fission-ai/openspec@{pin}", install.splitlines()[line - 1])
        self.assertTrue(any(d.startswith(f"docs/install.md:{line}:") for d in drift),
                        f"a pin bumped only in OPENSPEC_VERSION does not name docs/install.md line {line}: {drift}")
        self.assertTrue(any(d.startswith("README.md:") and "badge/OpenSpec-" in d for d in drift),
                        f"a pin bumped only in OPENSPEC_VERSION does not name the README badge: {drift}")

    def test_pin_drift_names_every_literal_pin_mention(self):
        # Prose that spells the pin out (not only install commands) goes stale on an upgrade too.
        pin = openspec_pin()
        drift = pin_drift(read(README), read(CONTRIBUTING), "0.0.0", pin_pages())
        v = re.escape(pin)
        for label, page, pat in (("Step 1 comparison", INSTALL, rf"not\s+{v}\s+\(the\s+pin"),
                                 ("override note", INSTALL, rf"OPENSPEC_VERSION`,\s+{v}\)"),
                                 ("override report", INSTALL, rf"\(pinned\s+{v},\s+override\)"),
                                 ("Step 3 example", INSTALL, rf"a\s+pin\s+of\s+{v}"),
                                 ("Stores note", STORES, rf"pinned\s+OpenSpec,\s+{v}\)")):
            fname = page.relative_to(ROOT).as_posix()
            n = next((i for i, l in enumerate(read(page).splitlines(), 1) if re.search(pat, l)), None)
            self.assertTrue(n, f"{fname} has no {label} naming {pin}; update this test")
            self.assertTrue(any(d.startswith(f"{fname}:{n}:") for d in drift),
                            f"a stale {label} ({fname} line {n}) is not named: {drift}")

    def test_upgrade_rule_names_pin_prose(self):
        contributing = read(CONTRIBUTING)
        rule = next(l for l in contributing.splitlines() if "OpenSpec upgrade" in l)
        self.assertRegex(rule, r"(?i)every\s+.{0,40}mention|spells?\s+out", "the upgrade rule does not cover pin prose")

    # Install prompt: the version check (Step 1 records, Step 3 compares before Step 4 writes).

    def s3_check(self):
        s3 = step(read(INSTALL), "Step 3")
        self.assertTrue(s3, "the install guide's prompt has no Step 3")
        check = install_bullet(s3, r"openspec --version", r"OPENSPEC_VERSION|<pin>")
        self.assertTrue(check, "Step 3 has no OpenSpec version check bullet")
        return s3, check

    def stop_branch(self, check, *patterns):
        """The nested `  - ` bullet of the check matching every pattern."""
        for b in re.split(r"\n(?=\s+- )", check):
            if all(re.search(p, b, re.I | re.S) for p in patterns):
                return b
        self.fail(f"the Step 3 check has no branch matching {patterns}")

    def assert_stops(self, b):
        self.assertRegex(b, r"STOP", "the branch does not STOP")
        self.assertRegex(b, r"(?i)before\s+Step\s+4", "the branch does not stop before Step 4")
        self.assertRegex(b, r"<found>", "the branch does not name the version found")
        self.assertRegex(b, r"<pin>", "the branch does not name the pin")
        self.assertIn("npm i -g @fission-ai/openspec@<pin>", b, "the branch does not name the pinned install command")
        self.assertRegex(b, r"(?i)delete\s+the\s+temporary\s+(directory|clone)", "the branch does not delete the temporary clone")
        self.assertRegex(b, r"(?i)write\s+no\s+file|no\s+file\s+is\s+written|writes?\s+nothing", "the branch does not rule out writes")

    def test_step3_compares_with_downloaded_pin_before_step4(self):
        readme = read(INSTALL)
        s3, check = self.s3_check()
        self.assertRegex(s3, r"(?s)downloaded `VERSION`.{0,80}`OPENSPEC_VERSION`", "Step 3 does not read the downloaded OPENSPEC_VERSION")
        self.assertRegex(check, r"(?i)before\s+Step\s+4", "the check does not sit before Step 4")
        self.assertIn(r"\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?", check, "the check does not name the version token")
        self.assertRegex(check, r"(?i)exact", "the check does not require an exact match")
        self.assertLess(readme.index(check), readme.index("Step 4 - "), "the check is not before Step 4")
        s8 = step(readme, "Step 8")
        self.assertIn("OpenSpec <found> (pinned)", s8 or "", "Step 8 does not report `OpenSpec <found> (pinned)`")

    def test_mismatch_stops_before_any_write(self):
        _, check = self.s3_check()
        self.assert_stops(self.stop_branch(check, r"(?i)mismatch", r"STOP"))

    def test_exact_match_counts_prerelease_as_mismatch(self):
        _, check = self.s3_check()
        self.assertRegex(check, r"(?is)whole token.{0,80}pre-release|pre-release.{0,80}whole token",
                         "the check does not compare the whole token, pre-release included")
        pin = openspec_pin()
        v = re.escape(pin)
        self.assertRegex(check, rf"(?s){v}-beta\.1.{{0,80}}mismatch|mismatch.{{0,80}}{v}-beta\.1",
                         f"a pre-release of the pin ({pin}-beta.1) is not named as a mismatch")
        self.assertIn(next_patch(pin), check, f"a newer patch release ({next_patch(pin)}) is not named as a mismatch")

    def test_exact_match_counts_build_metadata_as_mismatch(self):
        # A token cut before `+build` would turn <pin>+vendor.1 into <pin> and pass.
        token = r"`\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?`"
        _, check = self.s3_check()
        self.assertIn(token, check, "the Step 3 token drops build metadata")
        self.assertRegex(check, r"(?is)whole token.{0,80}build metadata", "the check does not keep build metadata in the token")
        pin = openspec_pin()
        v = re.escape(pin)
        self.assertRegex(check, rf"(?s){v}\+vendor\.1.{{0,80}}mismatch|mismatch.{{0,80}}{v}\+vendor\.1",
                         f"a build of the pin ({pin}+vendor.1) is not named as a mismatch")
        root = install_bullet(step(read(INSTALL), "Step 1"), r"openspec list --json")
        self.assertIn(token, root or "", "the Step 1 token drops build metadata")

    def test_unreadable_version_stops(self):
        _, check = self.s3_check()
        b = self.stop_branch(check, r"(?i)no version (number|token)")
        self.assertRegex(b, r"(?i)raw output", "the unreadable output is not shown")
        self.assert_stops(b)

    def test_missing_pin_file_stops(self):
        _, check = self.s3_check()
        b = self.stop_branch(check, r"(?i)no `OPENSPEC_VERSION`", r"(?i)empty")
        self.assertRegex(b, r"(?i)names\s+no\s+pinned\s+OpenSpec\s+version", "the stop does not say the copy names no pin")
        self.assert_stops(b)

    def test_step1_root_failure_on_unpinned_cli_names_pin_not_init(self):
        pin = openspec_pin()
        s1 = step(read(INSTALL), "Step 1")
        root = install_bullet(s1, r"openspec list --json")
        self.assertTrue(root, "Step 1 has no root check")
        unpinned = re.search(rf"(?is)version.{{0,40}}recorded.{{0,200}}?(not|differs).{{0,400}}?STOP", root)
        self.assertTrue(unpinned, "the root-check failure has no branch for an unpinned OpenSpec")
        b = unpinned.group(0)
        self.assertRegex(b, r"(?i)(name|naming)\s+the\s+version\s+found", "the unpinned branch does not name the version found")
        self.assertIn(f"npm i -g @fission-ai/openspec@{pin}", b, "the unpinned branch does not name the pinned install command")
        self.assertNotRegex(b, r"run\s+`openspec init`", "the unpinned branch tells the user to run openspec init")
        self.assertRegex(root, r"(?is)(do not|never) suggest\s+`openspec init`", "the unpinned branch does not rule out openspec init")
        self.assertRegex(root, r"(?is)pinned version.{0,120}`openspec init`", "openspec init advice is not limited to the pinned version")

    def test_step1_root_failure_compares_version_token(self):
        # Step 1 compares the same token Step 3 takes, not the whole `--version` output.
        root = install_bullet(step(read(INSTALL), "Step 1"), r"openspec list --json")
        unpinned = re.search(r"(?is)version.{0,40}recorded.{0,200}?\bnot\s+\d", root or "")
        self.assertTrue(unpinned, "the root-check failure has no comparison with the pin")
        self.assertIn(r"\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?", unpinned.group(0), "Step 1 does not take the version token")
        self.assertRegex(unpinned.group(0), r"(?is)as\s+Step\s+3\s+takes\s+it", "Step 1 does not take the token as Step 3 does")

    def test_step3_run_on_token_is_unreadable(self):
        _, check = self.s3_check()
        self.assertRegex(check, r"(?is)directly\s+followed\s+by\s+a\s+digit,\s+(a\s+)?letter,\s+`\.`,\s+`\+`\s+or\s+`-`.{0,120}unreadable",
                         "Step 3 does not call a run-on token unreadable output")
        pin = openspec_pin()
        self.assertIn(f"{pin}.0", check, f"Step 3 does not give {pin}.0 as an example")
        self.assertIn(f"{pin}vendor", check, f"Step 3 does not give {pin}vendor as an example")
        self.assertNotIn("(?!", check, "Step 3 uses a negative lookahead")

    def test_step1_run_on_token_is_unreadable(self):
        root = install_bullet(step(read(INSTALL), "Step 1"), r"openspec list --json")
        unpinned = re.search(r"(?is)version.{0,40}recorded.{0,200}?\bnot\s+\d.{0,400}?STOP", root or "")
        self.assertTrue(unpinned, "the root-check failure has no comparison with the pin")
        self.assertRegex(unpinned.group(0), r"(?is)as\s+Step\s+3\s+takes\s+it", "Step 1 does not refer to Step 3's rule")
        self.assertRegex(unpinned.group(0), r"(?is)unreadable", "Step 1 does not treat a run-on token as unreadable")
        self.assertNotIn("(?!", root, "Step 1 uses a negative lookahead")

    def test_readme_token_rule_on_sample_outputs(self):
        # Run the rule as the install guide states it: first match of its own token pattern, then the boundary character.
        _, check = self.s3_check()
        m = re.search(r"`(\\d\+\\\.\\d\+\\\.\\d\+[^`]*)`", check)
        self.assertTrue(m, "Step 3 states no token pattern")
        token = re.compile(m.group(1))
        rule = re.search(r"directly\s+followed\s+by\s+a\s+digit,\s+(?:a\s+)?letter,\s+`(.)`,\s+`(.)`\s+or\s+`(.)`", check)
        self.assertTrue(rule, "Step 3 states no boundary rule")
        bound = "0-9A-Za-z" + "".join(re.escape(c) for c in rule.groups())

        def read_version(out):
            t = token.search(out)
            if not t:
                return "unreadable"
            if re.match(rf"[{bound}]", out[t.end():t.end() + 1]):
                return "unreadable"
            return t.group(0)

        p = openspec_pin()
        for out, want in ((p, p), (f"openspec {p}\n", p), (f"{p}+vendor.1", f"{p}+vendor.1"),
                          (f"{p}.0", "unreadable"), (f"{p}vendor", "unreadable")):
            self.assertEqual(read_version(out), want, f"the install guide rule reads {out!r} wrongly")

    def test_eval_scaffolding_matches_pin(self):
        # The pin evals spell the pin out too; the fake must report another version, or the refusal tests nothing.
        pin, here = openspec_pin(), Path(__file__).resolve().parent
        files = [(f"evals/git-workflow/{n}", read(here / n)) for n in ("grade.py", "test_grade.py", "evals.json")]
        self.assertEqual(pin_drift("", "", pin, files, badge=False), [], "eval scaffolding disagrees with OPENSPEC_VERSION")
        stale = pin_drift("", "", "0.0.0", files, badge=False)
        for n in ("grade.py", "test_grade.py", "evals.json"):
            self.assertTrue(any(d.startswith(f"evals/git-workflow/{n}:") for d in stale), f"pin_drift does not read {n}")
        fake = re.search(r'install_fake_openspec\(repo,\s*"([^"]+)"\)', read(here / "fixtures.py"))
        self.assertTrue(fake, "fixtures.py does not install the fake openspec")
        self.assertNotEqual(fake.group(1), pin, "the fake openspec reports the pin, so the refusal eval tests nothing")
        self.assertRegex(read(CONTRIBUTING), r"(?s)OpenSpec upgrade.{0,900}the two OpenSpec-pin evals",
                         "the upgrade rule does not name the pin evals")

    def test_step1_missing_openspec_names_pinned_install(self):
        pin = openspec_pin()
        s1 = step(read(INSTALL), "Step 1")
        b = install_bullet(s1, r"openspec --version")
        self.assertTrue(b, "Step 1 does not run openspec --version")
        self.assertRegex(b, r"(?i)record", "Step 1 does not record the openspec --version output")
        self.assertIn(f"npm i -g @fission-ai/openspec@{pin}", b, "a missing OpenSpec does not name the pinned install command")
        self.assertRegex(b, r"STOP", "a missing OpenSpec does not stop the install")

    # The explicit override: the user's own words, naming the found version.

    def override(self):
        s3 = step(read(INSTALL), "Step 3")
        b = install_bullet(s3 or "", r"^- Override\b")
        self.assertTrue(b, "Step 3 has no override bullet")
        return b

    def test_override_requires_found_version_and_is_reported(self):
        readme, b = read(INSTALL), self.override()
        self.assertIn("continue with OpenSpec <found>", b, "the override does not require `continue with OpenSpec <found>`")
        self.assertRegex(b, r"(?i)own\s+words", "the override does not require the user's own words")
        self.assertRegex(b, r"(?is)(request|reply)", "the override does not say where the user may state it")
        self.assertRegex(b, r"(?is)never\s+(offer|recommend).{0,60}default|not\s+.{0,20}default", "the override may be offered as a default")
        self.assertRegex(b, r"(?is)(this|one)\s+run\s+only|nothing\s+is\s+(stored|saved)", "the override is not limited to one run")
        _, check = self.s3_check()
        mismatch = self.stop_branch(check, r"(?i)mismatch", r"STOP")
        self.assertRegex(mismatch, r"(?i)unless\s+the\s+(user\s+states\s+the\s+)?override", "the mismatch stop does not yield to a stated override")
        s8 = step(readme, "Step 8")
        self.assertIn("OpenSpec <found> (pinned <pin>, override)", s8 or "", "Step 8 does not report the override")
        docs = readme[readme.index("**Prerequisites:**"): readme.index("```text")]
        self.assertRegex(docs, r"continue with OpenSpec <(found|version)>|continue with OpenSpec \d",
                         "the install guide does not document the override next to the prerequisites")

    def test_general_confirmation_is_not_override(self):
        b = self.override()
        self.assertRegex(b, r"(?is)(plain|general)\s+.{0,40}(yes|confirmation).{0,120}\bnot\b.{0,20}override",
                         "a general confirmation is not ruled out as an override")
        self.assertRegex(b, r"(?is)install\s+<pin>.{0,120}state\s+the\s+override|state\s+the\s+override.{0,120}install\s+<pin>",
                         "a general confirmation does not ask to install the pin or state the override")

    def test_override_for_other_version_stops(self):
        b = self.override()
        self.assertRegex(b, r"(?is)(different|another|other)\s+version.{0,120}\bnot\b.{0,20}override",
                         "an override naming another version is not ruled out")
        self.assertRegex(b, r"(?is)as\s+on\s+a\s+mismatch", "an override for another version does not stop as on a mismatch")

    def test_override_in_reply_downloads_again(self):
        # The mismatch stop deletes the temporary directory, so a later override must fetch it again.
        b = self.override()
        self.assertRegex(b, r"(?is)reply.{0,200}(clone|download).{0,40}again|(clone|download).{0,40}again.{0,200}reply",
                         "an override given in a reply does not download the copy again")


DEBUG = ROOT / "skills" / "specwright-debug" / "SKILL.md"


class DebugStash(unittest.TestCase):
    """specwright-debug names, reports and finds its stash (debugging spec)."""

    def text(self):
        return read(DEBUG)

    def test_stash_is_named_and_ref_reported(self):
        t = self.text()
        self.assertIn('git stash push -u -m "specwright-debug: <topic>"', t, "the test stash is not named")
        self.assertRegex(t, r"(?is)report\w*\s+(the\s+)?(stash\s+)?ref", "the stash ref is not reported")
        self.assertRegex(t, r"(?is)git stash apply.{0,300}git stash drop", "restore is not apply then drop")
        self.assertRegex(t, r"(?is)drop.{0,120}(only\s+)?(after|once).{0,80}(files|verif)", "the drop does not wait for the files to be verified")

    def test_ref_resolved_by_message_before_apply_and_drop(self):
        t = self.text()
        self.assertRegex(t, r"(?is)(look\w*\s+up|find|resolve)\w*.{0,60}(ref\s+)?again.{0,80}message|(ref|stash).{0,60}by\s+(its\s+)?(exact\s+)?message",
                         "the ref is not looked up again by its message")
        self.assertRegex(t, r"(?is)before\s+each\s+`?apply`?\s+and\s+(each\s+)?`?drop", "the lookup does not precede each apply and drop")
        self.assertRegex(t, r"(?is)not\s+found,\s+or\s+found\s+twice,\s+stops", "a missing or doubled message does not stop")

    def test_start_of_run_lists_leftover_stash_and_offers_restore(self):
        t = self.text()
        self.assertIn("git stash list", t)
        self.assertIn("specwright-debug: ", t)
        self.assertRegex(t, r"(?is)offer.{0,80}restore", "no restore offer for a leftover stash")
        self.assertRegex(t, r"(?is)(not|no)\s+(stash\w*\s+)?(again|new\s+stash).{0,80}(user\s+decides|decides)|until\s+the\s+user\s+decides",
                         "the run may stash again before the user decides")

    def test_conflicting_restore_keeps_stash_and_stops(self):
        t = self.text()
        self.assertRegex(t, r"(?is)conflict.{0,160}keep.{0,40}stash.{0,80}stop|conflict.{0,160}stop.{0,80}keep.{0,40}stash",
                         "a conflicting restore does not keep the stash and stop")

    def test_marker_is_matched_after_git_prefix(self):
        # `git stash list` prints `stash@{n}: On <branch>: <message>`, so the marker is never at the start of a line
        t = self.text()
        self.assertIn("On <branch>: ", t, "the list format with Git's branch prefix is not named")
        self.assertRegex(t, r"(?is)after\s+(Git's\s+)?`On <branch>: `", "the marker is not matched after Git's prefix")
        self.assertNotRegex(t, r"(?i)messages that start with `specwright-debug: `", "the marker is still matched at the start of the line")

    def test_no_leftover_reported_and_continues(self):
        self.assertRegex(self.text(), r"(?is)no\s+leftover\s+stash\s+and\s+continue", "no leftover stash is not reported")

    def test_only_specwright_debug_stashes_are_offered(self):
        self.assertRegex(self.text(), r"(?is)other\s+stashes.{0,80}(alone|untouched|never)|(never|not).{0,60}other\s+stash",
                         "other stashes are not left alone")


class InstallUpdateLifecycle(unittest.TestCase):
    """Install Steps 3-8 pick a release tag and drive `sw update` (safe-update-lifecycle, native-cli-update)."""

    def s(self, n):
        text = step(read(INSTALL), f"Step {n}")
        self.assertTrue(text, f"the install guide's prompt has no Step {n}")
        return text

    def branch(self, s, *patterns):
        """The first bullet (top-level or nested) of a step matching every pattern."""
        for b in re.split(r"\n(?=\s*- )", s):
            if all(re.search(p, b, re.I | re.S) for p in patterns):
                return b
        self.fail(f"no bullet matches {patterns}")

    def assert_stops_before_staging(self, b):
        self.assertRegex(b, r"STOP", "the bullet does not STOP")
        self.assertRegex(b, r"(?i)before\s+Step\s+4", "the bullet does not stop before Step 4")
        self.assertRegex(b, r"(?i)write\s+no\s+file", "the bullet does not rule out writes")

    # Step 3: which ref is installed.

    def test_readme_default_is_latest_tag(self):
        s3 = self.s(3)
        self.assertRegex(s3, r"git ls-remote --tags --refs \S+ 'v\*'", "Step 3 does not list the release tags")
        self.assertRegex(s3, r"(?is)highest.{0,60}(semver|semantic)", "Step 3 does not take the highest semver tag")
        self.assertRegex(s3, r"git clone --depth 1 --branch <tag>", "Step 3 does not clone the chosen tag")
        self.assertRegex(s3, r"(?is)latest.{0,40}tag|tag.{0,60}default", "the latest tag is not the default")
        self.assertRegex(self.s(8), r"(?is)\bref\b.{0,20}installed", "Step 8 does not report the ref installed")

    def test_readme_missing_tag_stops(self):
        b = self.branch(self.s(3), r"named", r"does not exist")
        self.assert_stops_before_staging(b)
        self.assertRegex(b, r"(?is)list.{0,40}tags.{0,40}exist|tags that (do )?exist", "the stop does not list the tags that exist")

    def test_readme_minimum_release_is_0_37_0(self):
        # the first release with `sw update`; an older tag is installed by its own README prompt, and no write happens
        # C4 (docs-readme-split): keep the `blob/<tag>/README.md` link even though the prompt now lives in docs/install.md.
        # Every release tag before 0.37.0 carries the whole prompt in its own README.md, checked with `git show` for each tag.
        s3 = self.s(3)
        self.assertRegex(flat(s3), r"(?i)needs release 0\.37\.0 as its minimum", "Step 3 does not name the minimum release 0.37.0")
        self.assertNotRegex(s3, r"0\.6\.0", "Step 3 still names the old minimum release")
        raw = self.branch(s3, r"minimum release, named", r"0\.37\.0")
        self.assert_stops_before_staging(raw)
        b = flat(raw)
        self.assertRegex(b, r"(?i)cannot be installed", "the stop does not say versions before 0.37.0 cannot be installed")
        self.assertRegex(b, r"(?i)README prompt of that tag installs it", "the stop does not name the tag's own README prompt")
        self.assertRegex(b, r"blob/<tag>/README\.md", "the stop does not link the tag's README")
        self.assertRegex(b, r"(?i)name the tag and the minimum release 0\.37\.0", "the stop does not name the tag and the minimum")
        # an older tag stops before any fetch, so nothing is written under <home>/.specwright/bin
        self.assertLess(s3.index("Minimum release, named"), s3.index("POSIX fetch:"), "the minimum is checked after the fetch")

    def test_readme_latest_below_minimum_offers_main(self):
        raw = self.branch(self.s(3), r"minimum release, latest", r"0\.37\.0")
        self.assert_stops_before_staging(raw)
        b = flat(raw)
        self.assertRegex(b, r"(?i)highest tag is below 0\.37\.0", "the stop does not apply to the highest tag")
        self.assertRegex(b, r"(?i)offer to install `main`", "the stop does not offer main")
        self.assertRegex(b, r"(?i)only if the user then says so", "main is installed without the user's word")

    def test_readme_accepts_interface_3(self):
        s3 = flat(self.s(3))
        self.assertRegex(s3, r"(?i)drives `sw update` interface 3", "Step 3 does not drive interface 3")
        self.assertRegex(s3, r'(?i)`update interface`.{0,200}must print `"interface":3`', "Step 3 does not require interface 3")
        self.assertNotRegex(s3, r"(?i)interface [12]\b", "Step 3 still names interface 1 or 2")
        self.assertRegex(flat(self.s(4)), r"(?i)`sw update` below is `<sw> update`", "Step 4 does not run the placed sw update")

    def test_readme_interface_mismatch_stops_before_sw_install(self):
        s3 = self.s(3)
        raw = self.branch(s3, r"check the interface", r"update interface")
        self.assert_stops_before_staging(raw)
        b = flat(raw)
        self.assertRegex(b, r"(?i)name the ref, the interface found.{0,60}and interface 3", "the stop does not name the ref and both interfaces")
        self.assertRegex(b, r"(?i)\(or that there is none\)", "a missing `update` command is not named")
        self.assertRegex(b, r"(?i)delete\s+`<tmp>`", "the stop does not delete the temporary directory")
        self.assertRegex(b, r"(?i)nothing is recovered, placed or written", "the check does not say it writes nothing")
        place = self.branch(s3, r"place it", r"sw-install")
        self.assertLess(s3.index(raw), s3.index(place), "the interface is checked after sw-install")
        self.assertRegex(flat(place), r"update sw-install --code", "Step 3 does not run `sw update sw-install` with the project options")
        self.assertRegex(flat(place), r"never moves the copy it runs", "the place step may move the checked temporary copy")
        self.assertLess(s3.index("POSIX run:"), s3.index(raw), "the interface is checked before the binary is run")

    def test_readme_step3_version_must_match_tag(self):
        s3 = self.s(3)
        raw = self.branch(s3, r"run the checked file", r"version")
        self.assert_stops_before_staging(raw)
        b = flat(raw)
        self.assertRegex(b, r"(?i)`version` must be the tag's version", "the run step does not compare the version with the tag")
        self.assertRegex(b, r"(?i)name both versions", "the stop does not name both versions")
        self.assertRegex(b, r"(?i)delete\s+`<tmp>`", "the stop does not delete the temporary directory")
        self.assertRegex(s3, r"POSIX run: `<boot>/<asset> version --json`", "Step 3 does not run `version --json` on the checked file")
        self.assertRegex(s3, r"PowerShell run: `<boot>\\<asset> version --json`", "Step 3 has no PowerShell run command")
        self.assertRegex(flat(s3), r"(?i)call operator, as `& \"<path>\" <arguments>`",
                         "Step 3 does not say a quoted path runs through PowerShell's call operator")

    def test_readme_step3_curl_is_bounded_and_https_only(self):
        s3 = self.s(3)
        fetches = re.findall(r"^\s*- (?:POSIX|PowerShell) fetch: `([^`\n]+)`", s3, re.M)
        self.assertEqual(len(fetches), 2, "Step 3 gives one fetch command for POSIX and one for PowerShell")
        self.assertTrue(fetches[0].startswith("curl "), "the POSIX fetch is not curl")
        self.assertTrue(fetches[1].startswith("curl.exe "), "the Windows fetch is not curl.exe")
        for cmd in fetches:
            self.assertEqual(cmd.split()[1], "-q", f"`{cmd}` does not skip the curl config file first")
            for opt in ("-fL", "--proto =https", "--proto-redir =https", "--max-time 120", "--max-filesize 64M"):
                self.assertIn(opt, cmd, f"`{cmd}` lacks {opt}")
            self.assertNotRegex(cmd, r"http://", "a fetch names an http URL")
            self.assertNotRegex(cmd, r"\s-k\b|--insecure|--proto-default", "a fetch weakens TLS or the protocol check")
        fetch = flat(self.branch(s3, r"fetch .{0,40}THIRD_PARTY_NOTICES\.txt.{0,40}SHA256SUMS", r"https"))
        self.assertRegex(fetch, r"(?i)first URL and on every redirect", "the fetch is not https-only on redirects")
        self.assertRegex(fetch, r"(?i)120 seconds or 64 MiB", "the fetch does not state the 120 s and 64 MiB bounds")
        raw = self.branch(s3, r"fetch that fails or passes a bound")
        self.assert_stops_before_staging(raw)
        stop = flat(raw)
        self.assertRegex(stop, r"(?i)name the file and the cause", "the stop does not name the file and the cause")
        self.assertRegex(stop, r"(?i)delete its partial file", "the stop does not delete the partial file")
        self.assertRegex(stop, r"(?i)run nothing", "the stop may run the partial file")
        self.assertRegex(stop, r"(?i)no `THIRD_PARTY_NOTICES\.txt` or no `SHA256SUMS`", "a release without the notice or sums does not stop")
        # both hashes are checked, in the install guide's order: before chmod, quarantine and the first run
        marks = ("POSIX fetch:", "POSIX hash:", "POSIX chmod:", "POSIX quarantine check:", "POSIX quarantine:", "POSIX run:")
        order = [s3.index(m) for m in marks]
        self.assertEqual(order, sorted(order), "the POSIX commands are not in the order fetch, hash, chmod, quarantine, run")
        hashes = flat(self.branch(s3, r"check both hashes"))
        self.assertRegex(hashes, r"(?i)the asset's and the notice's, before anything runs", "both hashes are not checked before anything runs")
        raw = self.branch(s3, r"hash that differs from its line")
        self.assert_stops_before_staging(raw)
        mismatch = flat(raw)
        self.assertRegex(mismatch, r"(?i)name the file and both hashes", "a hash mismatch does not name the file and both hashes")
        self.assertRegex(mismatch, r"(?i)delete the file without running it", "a hash mismatch does not delete the file unrun")
        for label in ("POSIX hash", "POSIX hash fallback", "PowerShell hash"):
            self.assertIn(f"- {label}: `", s3, f"Step 3 has no {label} command")
        self.assertRegex(s3, r"PowerShell hash: `\(Get-FileHash -Algorithm SHA256 <boot>\\<file>\)\.Hash`", "the PowerShell hash is not Get-FileHash -Algorithm SHA256")
        self.assertRegex(s3, r"POSIX hash fallback: `shasum -a 256 ", "the POSIX fallback is not shasum -a 256")
        chmod = flat(self.branch(s3, r"only when both hashes match"))
        self.assertRegex(s3, r"POSIX chmod: `chmod 0755 ", "the executable bit is not set with chmod 0755")
        self.assertRegex(chmod, r"(?i)com\.apple\.quarantine", "macOS quarantine is not cleared")
        self.assertRegex(chmod, r"(?i)a fresh download is not", "the install guide does not say why chmod is needed")
        # no bash syntax in any Step 3 command
        for cmd in re.findall(r"^\s*- (?:POSIX|PowerShell) [a-z ]+: `([^`\n]+)`", s3, re.M):
            plain = re.sub(r"<[a-z]+>", "", cmd)
            if "Get-FileHash" not in cmd:
                self.assertNotRegex(plain, r"[|&;<>$`()]", f"`{cmd}` holds shell syntax")
            self.assertNotRegex(cmd, r"(?i)\b(bash|python3?)\b", f"`{cmd}` runs bash or Python")

    def test_readme_main_needs_mise(self):
        s3 = self.s(3)
        raw = self.branch(s3, r"^\s*- `main`: no release carries a binary", r"mise --version")
        self.assert_stops_before_staging(raw)
        b = flat(raw)
        self.assertRegex(b, r"(?i)`mise --version`; if it fails, STOP", "a missing mise does not stop")
        self.assertRegex(b, r"(?i)a `main` install builds `sw` with `mise run install-sw`", "the stop does not say what a main install needs")
        self.assertRegex(b, r"(?i)name `mise`", "the stop does not name mise")
        self.assertRegex(b, r"(?i)delete `<tmp>`", "the stop does not delete the temporary directory")
        self.assertRegex(b, r"mise run install-sw -- --expect-update-interface 3", "main is not built with the interface check")
        self.assertRegex(b, r"(?i)checks that its `update interface` is 3 before placing anything", "the build's interface is not checked before placement")
        self.assertRegex(b, r"(?i)interface other than 3 \(or none\), is a stop", "a build with another interface does not stop")
        self.assertLess(b.index("mise --version"), b.index("install-sw"), "mise is not checked before the build")

    def test_readme_main_reports_sw_built_from_main(self):
        s3, s8 = flat(self.s(3)), flat(self.s(8))
        self.assertRegex(s3, r"(?i)Record `sw built from main` and the path for Step 8", "Step 3 does not record the main build")
        self.assertRegex(s8, r"(?i)for `main`, `sw built from main` and its path", "Step 8 does not report `sw built from main` with the path")
        for page in GUIDES:
            self.assertNotIn("sw not installed", read(page), f"the old `sw not installed` lines are still in {page.name}")

    def test_readme_no_tag_installs_main(self):
        s3 = self.s(3)
        self.assertIn("main (no release tag)", s3, "Step 3 does not name the no-tag report")
        self.assertRegex(s3, r"(?is)`main`.{0,120}(asks|request)", "Step 3 does not limit main to a request")
        self.assertRegex(s3, r"(?is)no release tag.{0,200}`main`|`main`.{0,200}no release tag", "Step 3 does not fall back to main without tags")
        self.assertIn("main (no release tag)", self.s(8), "Step 8 does not report `main (no release tag)`")

    # Step 4: the script does the file work.

    def test_step4_runs_update_script_and_acts_on_refusals(self):
        s4 = self.s(4)
        for sub in ("plan", "stage", "swap"):
            self.assertRegex(s4, rf"sw update.{{0,300}}`{sub}`|`{sub}`.{{0,300}}sw update", f"Step 4 does not run sw update {sub}")
        self.assertRegex(flat(s4), r"(?i)placed for the downloaded version.{0,120}never an `sw` found on `PATH`", "Step 4 may run an sw that is not the download's")
        self.assertNotRegex(s4, r"update\.sh", "Step 4 still runs the update script")
        self.assertRegex(s4, r"(?is)refus.{0,300}STOP", "Step 4 does not stop on a refusal")
        self.assertRegex(s4, r"(?is)refus.{0,300}(unchanged|nothing (was )?changed)", "a refusal does not say the installation is unchanged")
        self.assertRegex(s4, r"`swapped`", "Step 4 does not record the swapped flag")
        self.assertRegex(s4, r"`store_written`", "Step 4 does not read store_written")
        self.assertRegex(s4, r"(?is)`recover`.{0,400}resumed update to", "Step 4 does not run recover and say what it did")
        self.assertRegex(s4, r"(?is)orphans.{0,200}ask", "Step 4 does not ask about installed skills with no downloaded counterpart")
        self.assertRegex(s4, r"(?is)do not write.{0,80}VERSION", "Step 4 may write the stamp")

    # Step 5: only the project that writes the store's config merges it.

    def test_step5_runs_only_for_role_none_or_store_written_then_note_config(self):
        s5 = self.s(5)
        self.assertRegex(s5, r"(?is)only.{0,200}role\s+`none`.{0,200}`store_written: true`", "Step 5 is not gated on role none or store_written")
        self.assertRegex(s5, r"(?is)otherwise.{0,40}skip|skip.{0,80}otherwise|any other role.{0,80}skip", "Step 5 does not skip for other roles")
        self.assertRegex(s5, r"(?is)leave.{0,60}config\.yaml", "a skipped Step 5 may touch the store's config.yaml")
        self.assertIn("note-config", s5, "Step 5 does not run note-config")
        self.assertGreater(s5.rindex("note-config"), s5.index("`context:`"), "note-config does not come after the merge")

    def test_step5_failed_note_config_stops(self):
        s5 = self.s(5)
        self.assertNotRegex(s5, r"(?is)note-config.{0,300}go on to Step 7", "a failed note-config still goes on to Step 7")
        self.assertRegex(s5, r"(?is)`\"ok\": false`.{0,120}stop", "a failed note-config does not stop")
        self.assertRegex(s5, r"(?is)stop.{0,120}`note-config` again.{0,120}`\"ok\": true`", "Step 5 does not rerun note-config until it succeeds")

    def test_step4_resumed_swap_takes_store_written_from_recovered(self):
        s4, s5 = self.s(4), self.s(5)
        self.assertRegex(s4, r"(?is)skip `stage` and `swap`.{0,300}recovered\.store_written", "Step 4 does not take store_written from recovered after a resumed swap")
        self.assertRegex(s5, r"(?is)recovered\.store_written", "Step 5 does not name recovered.store_written as the other source")
        self.assertRegex(s5, r"(?is)`swap`.{0,200}`store_written: true`.{0,300}recovered\.store_written", "Step 5 does not name both sources")

    def test_step4_refusal_with_unchanged_false_is_not_reported_unchanged(self):
        b = self.branch(self.s(4), r'"unchanged": false')
        self.assertRegex(b, r"(?is)not (report|say).{0,60}unchanged", "an unchanged:false refusal may be reported as unchanged")
        self.assertRegex(b, r"(?is)installed but not stamped", "the refusal does not say the files are installed but not stamped")
        self.assertRegex(b, r"(?is)restart notice", "the refusal does not give the restart notice")
        self.assertRegex(b, r"(?is)rerunning this prompt.{0,120}completes the update", "the refusal does not say a rerun completes the update")

    # Step 7: the stamp, the store config line, finish.

    def test_step7_reports_store_config_managed_and_runs_finish(self):
        s7 = self.s(7)
        self.assertIn("store config managed by owner <id>", s7, "Step 7 does not report the skipped config.yaml check")
        self.assertRegex(s7, r"(?is)store config managed by owner <id>.{0,200}(not|never).{0,40}fail|(not|never).{0,40}fail.{0,200}store config managed",
                         "the skipped config.yaml check may count as a failure")
        self.assertRegex(s7, r"(?is)still.{0,40}stamp|stamp.{0,200}still|VERSION.{0,80}still", "a managed store config blocks the stamp")
        self.assertRegex(s7, r"update\.sh.{0,80}`finish`|`finish`", "Step 7 does not run finish")
        self.assertGreater(s7.index("`finish`"), s7.index("openspec/.specwright/VERSION"), "finish does not run after the stamp")
        self.assertRegex(s7, r"recover --rollback", "Step 7 does not offer the rollback after a failed check")

    # Step 8: the restart notice follows a swap only.

    def test_step8_restart_notice_after_swap(self):
        s8 = self.s(8)
        self.assertRegex(s8, r"(?is)only.{0,40}(after|when).{0,60}swap|swapped", "Step 8 does not tie the notice to a swap")
        notice = re.search(r"(?is)(started before|still run).{0,300}restart.{0,300}", s8)
        self.assertTrue(notice, "Step 8 has no restart notice for running sessions")
        self.assertRegex(notice.group(0), r"(?s)<old>.{0,200}<new>", "the notice does not name the previous and the new version")
        self.assertRegex(s8, r"(?is)" + NEW_SESSION, "Step 8 does not keep the new-session instruction")
        self.assertRegex(s8, r"(?is)store role.{0,80}owner", "Step 8 does not report the store role and owner")
        self.assertRegex(s8, r"(?is)remote.{0,120}(not validated|warning)", "Step 8 does not report remote-only changes as warnings")

    def test_step8_no_restart_notice_when_unchanged(self):
        s8 = self.s(8)
        self.assertRegex(s8, r"(?is)no restart notice", "Step 8 does not rule out the notice without a swap")
        self.assertRegex(s8, r"(?is)(refus|stop|fail).{0,300}installed version is unchanged", "a refused update does not say the installed version is unchanged")

    # Docs around the prompt.

    def test_docs_name_staging_ignore_and_update_evals(self):
        self.assertIn(".specwright-update-*/", read(INSTALL), "the install guide does not name the staging directories")
        self.assertIn(".specwright-update-*/", read(ROOT / ".gitignore"), ".gitignore does not ignore the staging directories")
        self.assertRegex(section(read(STORES), r"\S* ?Stores") or "", r"(?s)STORE.{0,1500}manual commit|manual commit.{0,1500}STORE", "Stores does not explain the transfer")
        self.assertIn("`evals/update`", read(EVALS), "docs/evals.md does not name evals/update")
        testing = section(read(CONTRIBUTING), "Testing")
        self.assertIn("CI runs the `update` suite", testing or "", "CONTRIBUTING Testing does not name the update suite")


REVIEW_TEMPLATE = ROOT / "schemas" / "specwright" / "templates" / "review.md"


class DesignReviewDispositions(unittest.TestCase):
    """DEFERRED and WAIVED are user-owned design-review verdicts (record-review-dispositions)."""

    @classmethod
    def setUpClass(cls):
        text = read(SCHEMA)

        def flat(chunk):
            return re.sub(r"\s+", " ", chunk)  # instruction lines wrap; phrases must not depend on where

        cls.review = flat(text[text.index("  - id: review"):text.index("  - id: tasks")])
        cls.precheck = flat(text[text.index("PRECHECK:"):text.index("Before writing tasks")])
        cls.gate = flat(text[text.index("GATE:"):text.index("Work through pending tasks")])

    def test_tasks_precheck_accepts_deferred_with_target(self):
        p = self.precheck
        self.assertIn("`VERDICT: DEFERRED`", p, "tasks PRECHECK does not name VERDICT: DEFERRED")
        self.assertRegex(p, r"(?is)DEFERRED.{0,400}Deferred to:.{0,200}(at least one|a) target", "DEFERRED does not require a Deferred to: line naming a target")
        self.assertRegex(p, r"(?is)DEFERRED.{0,400}CHANGES_APPLIED: n/a", "DEFERRED is not tied to CHANGES_APPLIED: n/a")

    def test_tasks_precheck_accepts_waived_with_user_words(self):
        p = self.precheck
        self.assertIn("`VERDICT: WAIVED`", p, "tasks PRECHECK does not name VERDICT: WAIVED")
        self.assertRegex(p, r"(?is)WAIVED.{0,500}User decision:.{0,200}quoted", "WAIVED does not require a quoted User decision: line")
        self.assertIn("No design review ran.", p, "WAIVED does not require the 'No design review ran.' line")
        self.assertRegex(p, r"(?is)WAIVED.{0,600}CHANGES_APPLIED: n/a", "WAIVED is not tied to CHANGES_APPLIED: n/a")

    def test_tasks_precheck_ignores_commented_and_placeholder_records(self):
        # The template carries the three DEFERRED/WAIVED record lines inside comments, so an unedited one must not pass (PR #104 review).
        p = self.precheck
        self.assertIn("`Deferred to:`, `User decision:` and `No design review ran.` lines count only outside", p,
                      "PRECHECK does not name which record lines must sit outside a comment")
        self.assertRegex(p, r"(?is)outside an HTML comment", "PRECHECK counts a record line inside an HTML comment")
        self.assertIn("<changes or milestones>", p, "PRECHECK accepts the Deferred to: placeholder")
        self.assertIn("<the user's words>", p, "PRECHECK accepts the User decision: placeholder")
        self.assertRegex(p, r"(?is)placeholder.{0,200}missing|missing.{0,200}placeholder", "PRECHECK does not treat a placeholder as missing")

    def test_tasks_precheck_matches_whole_lines_for_new_verdicts(self):
        p = self.precheck
        self.assertRegex(p, r"(?is)whole lines", "PRECHECK lost whole-line matching")
        self.assertIn("DEFERRED_LATER", p, "PRECHECK does not name DEFERRED_LATER as a non-match")
        self.assertIn("WAIVED?", p, "PRECHECK does not name WAIVED? as a non-match")

    def test_apply_gate_refuses_deferred_and_says_review_needed(self):
        g = self.gate
        self.assertRegex(g, r"(?is)tasks precheck", "apply GATE does not reuse the tasks precheck")
        self.assertRegex(g, r"(?is)`VERDICT: DEFERRED`.{0,300}STOP", "apply GATE does not stop on VERDICT: DEFERRED")
        self.assertRegex(g, r"(?is)before any task is implemented.{0,40}ticked.{0,40}committed", "apply does not stop before implementing, ticking or committing")
        self.assertRegex(g, r"(?is)deferred", "apply does not say the change is deferred")
        self.assertIn("Deferred to:", g, "apply does not name the Deferred to: targets")
        self.assertRegex(g, r"(?is)design review.{0,60}first|first.{0,60}design review", "apply does not say a design review is needed first")
        self.assertRegex(g, r"(?is)(not|never) rewrites? the verdict", "apply does not forbid rewriting the verdict")

    def test_tasks_precheck_stops_on_deferred_without_target(self):
        p = self.precheck
        self.assertRegex(p, r"(?is)DEFERRED.{0,600}STOP", "no stop for DEFERRED without a target")
        self.assertRegex(p, r"(?is)where each part.{0,40}review will happen", "precheck does not ask where each part's review will happen")

    def test_waiver_records_user_words_and_no_review_ran(self):
        r = self.review
        self.assertRegex(r, r'(?is)WAIVED.{0,900}\*\*User decision:\*\* "<the user\'s words>"', "WAIVED does not record the quoted User decision line")
        self.assertIn("No design review ran.", r, "WAIVED does not record 'No design review ran.'")
        self.assertRegex(r, r"(?is)WAIVED.{0,1200}CHANGES_APPLIED: n/a", "WAIVED does not carry CHANGES_APPLIED: n/a")
        self.assertRegex(r, r"(?is)DEFERRED.{0,900}\*\*Deferred to:\*\*", "DEFERRED does not record the Deferred to: line")
        self.assertRegex(r, r"(?is)DEFERRED.{0,600}(parking|never applied)", "DEFERRED is not limited to a parking change")

    def test_waiver_without_user_words_refused_at_tasks_and_apply(self):
        p, g = self.precheck, self.gate
        self.assertRegex(p, r"(?is)WAIVED.{0,900}STOP", "tasks precheck does not stop on a WAIVED without its record")
        self.assertRegex(g, r"(?is)WAIVED.{0,300}(without|missing|lacks?).{0,200}(STOP|stops?)|WAIVED.{0,300}fails? the tasks precheck", "apply does not stop on a WAIVED without its record")

    def test_agent_never_offers_waiver_or_deferral(self):
        r = self.review
        self.assertRegex(r, r"(?is)never (offer|suggest)s?.{0,300}(DEFERRED|WAIVED|deferral|waiver)", "review instruction does not forbid offering the new verdicts")
        self.assertRegex(r, r"(?is)never (offer|suggest).{0,400}(route fails|failed route)", "offering after a failed route is not ruled out")
        self.assertRegex(r, r"(?is)never (offer|suggest).{0,400}REVISE", "offering after REVISE rounds is not ruled out")
        self.assertRegex(r, r"(?is)never (offer|suggest).{0,500}(way past|missing review)", "offering as a way past a missing review is not ruled out")
        self.assertIn("If no route works, STOP and tell the user", r, "the no-route STOP rule was lost")

    def test_waiver_does_not_waive_preship(self):
        r = self.review
        self.assertRegex(r, r"(?is)WAIVED.{0,1500}pre-ship.{0,120}(not waived|still runs|does not waive|never waive)", "WAIVED does not keep the pre-ship review")

    def test_change_checkpoint_does_not_issue_override(self):
        self.assertRegex(self.review, r"(?is)choice never alters the verdict, grants approval or creates `USER_OVERRIDE`")
        self.assertRegex(self.review, r"(?is)(deferral|DEFERRED).{0,200}(waiver|WAIVED).{0,100}never.{0,80}USER_OVERRIDE")
        self.assertIn("`VERDICT: USER_OVERRIDE`", self.precheck)

    def test_review_template_and_readme_list_new_verdicts(self):
        t = read(REVIEW_TEMPLATE)
        self.assertRegex(t, r"DEFERRED \| WAIVED", "template verdict comment does not list DEFERRED | WAIVED")
        self.assertIn("none (DEFERRED by the user)", t)
        self.assertIn("none (WAIVED by the user)", t)
        self.assertIn("**Deferred to:**", t)
        self.assertIn("**User decision:**", t)
        readme = read(WORKFLOW)
        table = readme[readme.index("Review verdicts"):]
        table = table[:table.index("</details>")]
        self.assertRegex(table, r"\| `DEFERRED` \|", "docs/workflow.md has no DEFERRED row")
        self.assertRegex(table, r"\| `WAIVED` \|", "docs/workflow.md has no WAIVED row")
        self.assertRegex(table, r"(?is)USER_OVERRIDE.{0,400}rewrit.{0,100}DEFERRED|rewrit.{0,200}DEFERRED.{0,200}USER_OVERRIDE", "docs/workflow.md lacks the note on rewriting a deferral recorded as USER_OVERRIDE")

    # Archive refusal (task group 2).

    @staticmethod
    def _context_lines(path):
        text = read(path)
        block = text[text.index("context: |"):]
        lines = []
        for ln in block.splitlines()[1:]:
            if not ln.startswith("  "):
                break
            lines.append(ln.strip())
        return lines

    def test_config_context_refuses_archive_of_deferred(self):
        own = ROOT / "openspec" / "config.yaml"  # git-ignored: absent in a fresh clone
        for path in (ROOT / "templates" / "openspec" / "config.yaml", *([own] if own.exists() else [])):
            lines = [ln for ln in self._context_lines(path) if ln.startswith("MANDATORY: Before archiving a change")]
            where = str(path.relative_to(ROOT))
            self.assertEqual(len(lines), 1, f"{where} does not carry exactly one archive-refusal context line")
            ln = lines[0]
            for name in ("/opsx:archive", "/opsx:bulk-archive", "openspec-archive-change", "'openspec archive'"):
                self.assertIn(name, ln, f"{where} refusal line does not name {name}")
            self.assertIn("review.md", ln, f"{where} refusal line does not read review.md")
            self.assertIn("`VERDICT: DEFERRED`", ln, f"{where} refusal line does not name VERDICT: DEFERRED")
            self.assertRegex(ln, r"(?is)do not archive", f"{where} does not say do not archive")
            self.assertRegex(ln, r"(?is)move nothing", f"{where} does not say move nothing")
            self.assertRegex(ln, r"(?is)sync no spec", f"{where} does not say sync no spec")
            self.assertIn("`Deferred to:`", ln, f"{where} does not name the Deferred to: targets")
            self.assertRegex(ln, r"(?is)bulk archive.{0,80}skip.{0,80}archive the rest", f"{where} does not skip the change in a bulk archive")

    def test_finish_resume_runs_deferred_check_on_committed_archive(self):
        # A committed but unmerged deferred archive must not reach the merge/ship rows unchecked (PR #104 review).
        flat = re.sub(r"\s+", " ", mode_text(FINISH, "resume", "store", "gitbutler"))
        resume = flat[flat.index("## Resume"):flat.index("| Facts | Next |")]
        self.assertRegex(resume, r"(?is)before any (table )?row.{0,200}step 0", "resume does not run step 0 before the table rows")
        self.assertIn("a committed archive gets the same check", resume, "resume skips step 0 for a committed archive")
        s0 = flat[flat.index("0. **"):flat.index("1. **Branch")]
        self.assertRegex(s0, r"(?is)committed archive is one new commit.{0,80}never a revert, a reset or a force-push", "step 0 does not undo a committed archive by one forward commit")

    def test_finish_bulk_archive_commit_is_found_by_path(self):
        # A bulk archive commit names several changes, so its subject cannot identify A; the archive path does (PR #104 review).
        flat = re.sub(r"\s+", " ", mode_text(FINISH, "resume", "store", "gitbutler"))
        find = "git log --diff-filter=A --format=%H <main>..<branch> -- <P>/changes/archive/<archived-name>/review.md"
        a = flat[flat.index("- **A** - "):flat.index("- **M** - ")]
        self.assertIn("the commit that added the archive directory", a, "A is not found by the commit that added the archive directory")
        self.assertIn(find, a, "A does not give the path lookup on the branch")
        self.assertRegex(a, r"(?is)bulk archive commit", "A does not cover a bulk archive commit")

    def test_finish_archive_commit_is_the_newest_add(self):
        # An older add of the archive directory was reverted and archived again; the newest add is the live archive (#106).
        text = mode_text(FINISH, "resume", "store", "gitbutler")
        self.assertNotIn("git log -1 --format=%H <main>..<branch>", text, "A is still the newest commit touching the archive, not the one that added it")
        flat = re.sub(r"\s+", " ", text)
        a = flat[flat.index("- **A** - "):flat.index("- **M** - ")]
        self.assertRegex(a, r"(?is)newest.{0,40}several", "A does not take the newest add when the lookup prints several")
        self.assertRegex(a, r"(?is)older add.{0,80}reverted", "A does not say an older add was reverted")
        self.assertNotRegex(flat, r"(?is)oldest line", "finish still takes the oldest add line")

    def test_finish_step0_runs_undo_plan_and_runs_nothing(self):
        # The undo of a deferred archive is printed by `<sw> finish`, never prose and never run by finish (#106).
        text = mode_text(FINISH, "resume", "store", "gitbutler")
        fm, _ = frontmatter(text)
        self.assertRegex(fm, r"(?m)^allowed-tools:.*Bash\(\*/\.specwright/bin/\*/sw \*\)", "finish may not run sw")
        flat = re.sub(r"\s+", " ", text)
        s0 = flat[flat.index("0. **"):flat.index("1. **Branch")]
        self.assertIn("`VERDICT: DEFERRED`", s0, "step 0 does not check VERDICT: DEFERRED")
        self.assertRegex(s0, r"(?is)every one", "step 0 does not check every change of a bulk archive")
        self.assertIn("no commit, no merge, no push", s0, "step 0 does not stop before commit, merge and push")
        self.assertRegex(s0, r"(?is)run no restore yourself", "step 0 does not forbid restoring itself")
        self.assertIn("<sw> finish undo-archive-plan --change <change-name> --archived-name <archived-name> --prefix <P> --main <main> --branch <branch>", s0, "step 0 does not run the undo plan")
        self.assertRegex(s0, r"(?is)--dir <store toplevel>", "step 0 does not point the plan at the store")
        for f in ("`steps`", "`cwd`", "`argv`", "`after_rerun_steps`", "`warnings`"):
            self.assertIn(f, s0, f"step 0 does not show {f}")
        self.assertRegex(s0, r"(?is)one by one.{0,80}stopping at the first one that exits non-zero",
                         "step 0 does not say how the user runs the steps")
        self.assertNotRegex(s0, r"`script`|`after_rerun`|bash <file>", "step 0 still shows a script")
        self.assertRegex(s0, r"(?is)run none of the steps yourself", "step 0 may run the printed steps")
        self.assertRegex(s0, r"(?is)exit 1.{0,40}`message`.{0,20}stop", "step 0 does not show a refusal and stop")
        self.assertRegex(s0, r"(?is)never restoring only the deferred change", "step 0 allows restoring only the deferred change's files")
        for gone in ("git revert", "git restore -- <file>", "three groups"):
            self.assertNotIn(gone, s0, f"step 0 still prescribes {gone}")
        row = next((r for r in text.splitlines() if r.startswith("| archive paths uncommitted, no A")), "")
        self.assertRegex(row, r"(?i)steps 0-3|starts? at step 0", "the Resume table's first row does not reach step 0")

    def test_finish_resume_deferred_check_reads_branch_review(self):
        # Resuming on main with the archive committed only on the branch must still run step 0 (PR #104 review).
        flat = re.sub(r"\s+", " ", mode_text(FINISH, "resume", "store", "gitbutler"))
        resume = flat[flat.index("## Resume"):flat.index("| Facts | Next |")]
        self.assertRegex(resume, r"(?is)uncommitted.{0,120}or A (is )?on the branch|A (is )?on the branch.{0,120}uncommitted", "resume gate is not based on A on the branch")
        self.assertNotIn("whenever this change's archive directory exists there", resume, "resume gate still needs the archive in the working tree")
        s0 = flat[flat.index("0. **"):flat.index("1. **Branch")]
        self.assertIn("git show <branch>:<P>/changes/archive/<archived-name>/review.md", s0, "step 0 cannot read review.md from the branch")

    def test_template_context_lines_use_managed_prefixes(self):
        readme = re.sub(r"\s+", " ", read(INSTALL))
        start = readme.index("is Specwright-managed when it starts with")
        end = readme.index("Remove every managed line", start)
        prefixes = re.findall(r"`([^`]+)`", readme[start:end])
        self.assertIn("MANDATORY: Before archiving a change", prefixes, "install Step 5 does not list the archive-refusal prefix")
        for ln in self._context_lines(ROOT / "templates" / "openspec" / "config.yaml"):
            self.assertTrue(any(ln.startswith(p) for p in prefixes), f"context line is not covered by a managed prefix: {ln[:60]}")

    # Watch and parked changes (task group 3).

    @staticmethod
    def _archive_before_merge():
        watch = section(mode_text(PR_SKILL, "watch"), r"watch\b")
        m = re.search(r"^   - \*\*Archive before merge:\*\*.*?(?=^   - \*\*Merge:\*\*)", watch or "", re.M | re.S)
        assert m, "watch has no Archive before merge bullet"
        return re.sub(r"\s+", " ", m.group(0))

    def test_watch_skips_archive_for_deferred_and_reports_parked(self):
        b = self._archive_before_merge()
        self.assertIn("`VERDICT: DEFERRED`", b, "Archive before merge does not name VERDICT: DEFERRED")
        self.assertRegex(b, r"(?i)review\.md.{0,80}whole line.{0,40}`VERDICT: DEFERRED`", "Archive before merge does not read review.md for a whole DEFERRED line")
        self.assertRegex(b, r"(?i)DEFERRED.{0,300}archive nothing", "watch archives a DEFERRED change")
        self.assertRegex(b, r"(?i)DEFERRED.{0,400}ready as a parked change.{0,80}user (merges|to merge)", "watch does not report the PR ready as a parked change for the user to merge")
        self.assertRegex(b, r"(?i)DEFERRED.{0,500}(sends?|send) no merge request", "watch may send a merge request for a parked change")

    def test_watch_archive_before_merge_kept_for_other_verdicts(self):
        b = self._archive_before_merge()
        self.assertIn("ask `Ready. Archive <change-name> on this branch now?`", b, "the user-mode archive question was lost")
        self.assertRegex(b, r"main's `merge` is `agent`.{0,120}?, archive without asking", "the agent-mode archive was lost")
        self.assertRegex(b, r"(?i)every other change \(any other verdict, or no `review\.md`\) archives", "the DEFERRED skip is not scoped to DEFERRED only")
        self.assertNotRegex(b, r"(?i)APPROVE.{0,40}(skip|parked)", "the skip names a verdict other than DEFERRED")


def apply_delegation():
    """The apply DELEGATION paragraph of schema.yaml, whitespace-normalised."""
    apply = schema_block("apply:")
    deleg = apply[apply.find("DELEGATION"):]
    return re.sub(r"\s+", " ", deleg[: deleg.find("\n\n")])


def light_drift(light, base):
    """Problems that make the light implementer differ from the implementer beyond name, description and model."""
    lfm, lbody = frontmatter(read(light))
    bfm, bbody = frontmatter(read(base))
    problems = []
    if lbody != bbody:
        problems.append(f"{light.name} and {base.name} have different bodies")

    def keep(fm):
        return [ln for ln in fm.splitlines() if not re.match(r"(name|description|model):", ln)]

    if keep(lfm) != keep(bfm):
        problems.append(f"{light.name} and {base.name} differ in frontmatter beyond name, description and model "
                        f"(tools, spawns)")
    return problems


class TestCheapTier(unittest.TestCase):
    HARNESSES = (("claude", "model: haiku"), ("omp", "model: pi/smol"), ("agy", "model: flash"))

    def pair(self, harness):
        d = ROOT / "agents" / harness
        return d / "specwright-implementer-light.md", d / "specwright-implementer.md"

    def test_light_implementer_matches_implementer(self):
        for harness, model in self.HARNESSES:
            with self.subTest(harness):
                light, base = self.pair(harness)
                self.assertTrue(light.is_file(), f"{light} is missing")
                self.assertEqual(light_drift(light, base), [], f"{harness}: the light implementer drifted")
                fm, _ = frontmatter(read(light))
                self.assertRegex(fm, r"(?m)^name: specwright-implementer-light$", f"{harness}: wrong name")
                self.assertRegex(fm, r"(?m)^description:.*\bcheaper model\b.*\bLIGHT\b.*cheap_tier\.enabled", f"{harness}: description")
                self.assertRegex(fm, r"(?m)^" + re.escape(model) + "$", f"{harness}: model is not pinned to {model}")
                tools = lambda p: re.search(r"(?m)^tools:.*$", frontmatter(read(p))[0])
                self.assertEqual(tools(light).group(0), tools(base).group(0), f"{harness}: tools line differs")
                if harness == "agy":
                    self.assertRegex(frontmatter(read(base))[0], r"(?m)^model: pro$")
        omp_light, omp_base = self.pair("omp")
        self.assertRegex(frontmatter(read(omp_light))[0], r"(?m)^spawns: \[\]$", "the OMP light implementer lacks the same spawns")

    def test_codex_model_tiers_are_native_twins(self):
        full, light = (tomllib.loads(read(p)) for p in CODEX_AGENTS)
        self.assertEqual(full.pop("name"), "specwright-implementer")
        self.assertEqual(light.pop("name"), "specwright-implementer-light")
        self.assertTrue(full.pop("description").strip())
        self.assertIn("LIGHT", light.pop("description"))
        for key in ("model", "model_reasoning_effort"):
            self.assertNotIn(key, full, f"{CODEX_AGENTS[0]} must inherit {key}")
        self.assertEqual(light.pop("model"), "gpt-6-luna")
        self.assertEqual(light.pop("model_reasoning_effort"), "high")
        self.assertEqual(full, light, "Codex implementer and light implementer must be twins")

    def test_omp_full_uses_omp_default_role(self):
        light, full = self.pair("omp")
        self.assertRegex(frontmatter(read(full))[0], r'(?m)^model: "@default"$')
        self.assertRegex(frontmatter(read(light))[0], r"(?m)^model: pi/smol$")

    def test_light_implementer_drift_names_both_files(self):
        import shutil
        import tempfile
        for harness in ("omp", "agy"):
            with self.subTest(harness):
                light, base = self.pair(harness)
                self.assertTrue(light.is_file(), f"{light} is missing")
                with tempfile.TemporaryDirectory() as tmp:
                    tl, tb = Path(tmp) / light.name, Path(tmp) / base.name
                    shutil.copy(light, tl)
                    shutil.copy(base, tb)
                    self.assertEqual(light_drift(tl, tb), [], "the copies already differ")
                    text = read(base)
                    changes = [
                        text + "\nExtra instruction.\n",
                        text.replace("tools:", "other_tools:", 1),
                        text.replace("\nmodel:", "\nextra: value\nmodel:", 1),
                    ]
                    for changed in changes:
                        tb.write_text(changed, encoding="utf-8")
                        problems = light_drift(tl, tb)
                        self.assertTrue(problems, "drift outside the allowed keys was ignored")
                        self.assertIn(light.name, problems[0])
                        self.assertIn(base.name, problems[0])

    def test_delegation_light_tier_on_uses_light_implementer(self):
        d = apply_delegation()
        self.assertRegex(d, r"<sw> pr tier --code <code\s+toplevel>", "apply does not run `<sw> pr tier`")
        self.assertRegex(d, r"(?i)once per apply run", "the tier is not read once per apply run")
        self.assertRegex(d, r"(?i)tier on.{0,80}`TIER: LIGHT`.{0,160}every group to `specwright-implementer-light`",
                         "a LIGHT change's groups do not all go to the light implementer when the tier is on")
        self.assertRegex(d, r"(?i)small groups included.{0,40}no inline exception", "a small group of a LIGHT change may be done inline")

    def test_delegation_full_keeps_implementer(self):
        d = apply_delegation()
        self.assertRegex(d, r"(?i)\bfor a FULL change\b.{0,80}keep `specwright-implementer`", "a FULL change does not keep specwright-implementer")
        self.assertRegex(d, r"(?i)small groups \(one or two trivial edits\) you may implement directly",
                         "the small-group clause is gone")

    def test_delegation_tier_off_keeps_implementer(self):
        d = apply_delegation()
        self.assertRegex(d, r"(?i)with the tier\s+off,? or for a FULL change, keep `specwright-implementer` and this rule",
                         "the tier off does not keep specwright-implementer and the small-group clause")
        self.assertRegex(d, r"(?i)repeat a note once", "apply does not repeat tier's note once")

    def test_delegation_light_missing_falls_back(self):
        d = apply_delegation()
        self.assertRegex(d, r"(?i)`specwright-implementer-light`.{0,200}not available, use `specwright-implementer` and say so once",
                         "a missing light implementer does not fall back to specwright-implementer with a note")

    def test_delegation_unreadable_tier_is_off(self):
        d = apply_delegation()
        self.assertRegex(d, r"(?i)failed call, or output with no `cheap_tier` field, means the tier is off",
                         "a failed or field-less tier call is not treated as off")
        self.assertRegex(d, r"(?i)say once that the setting could not be read", "the unreadable setting is not reported once")

    def test_antigravity_delegation_uses_native_names(self):
        rule = apply_delegation()
        self.assertRegex(rule, r"Antigravity.*?`specwright-implementer`.*?by name")
        self.assertRegex(rule, r"inline even if the light implementer is available")
        self.assertRegex(rule, r"other harness.*?definition.*?another CLI")
        self.assertRegex(rule, r"`invoke_subagent`.*?same workspace")
        self.assertRegex(rule, r"loaded subagent catalog.*?<subagents>")
        self.assertRegex(rule, r"`specwright-implementer-light`.*?native availability")

    def test_antigravity_delegation_stops_after_failed_dispatch(self):
        rule = apply_delegation()
        self.assertRegex(rule, r"conversation ID.*?wait for the worker to finish.*?before checking")
        self.assertRegex(rule, r"launch receipt.*?not a completion result")
        self.assertRegex(rule, r"Antigravity invocation.*?(fails|no complete).*?stop the group")
        self.assertRegex(rule, r"do not tick, commit or start another implementer")
        self.assertRegex(rule, r"confirm.*?has stopped.*?inspect.*?partial edits")

    def test_codex_uses_named_native_implementers(self):
        rule = apply_delegation()
        self.assertRegex(rule, r"Codex.*?`spawn_agent`.*?`agent_type`")
        self.assertRegex(rule, r"`agent_type`.*?`fork_turns: \"none\"`")
        self.assertRegex(rule, r"`agent_type`.*?without overriding (the )?model")
        self.assertRegex(rule, r"fresh (Codex |native )?(subagent|worker).*?one task group")

    def test_missing_native_full_implementer_runs_inline(self):
        rule = apply_delegation()
        self.assertRegex(rule, r"`specwright-implementer`.*?by name.*?unavailable.*?implement inline")
        self.assertRegex(rule, r"implement inline even if the light implementer is available")
        self.assertRegex(rule, r"(?i)another harness.*?definition.*?another CLI.*?external worker")
        self.assertRegex(rule, r"Do not try a dispatch to check availability")

    def test_codex_does_not_repeat_an_unconfirmed_dispatch(self):
        rule = apply_delegation()
        self.assertRegex(rule, r"Codex.*?`wait_agent`.*?completion report")
        self.assertRegex(rule, r"Codex.*?fails.*?stop the group.*?do not tick, commit")
        self.assertRegex(rule, r"stop the group.*?do not.*?implement inline.*?start another")
        self.assertRegex(rule, r"`close_agent`.*?`interrupt_agent`.*?confirm.*?inspect.*?partial edits")


def flat(text):
    return re.sub(r"\s+", " ", text)


def commit_sec(heading):
    s = section(mode_text(COMMIT, "apply", "group", "store") if heading.startswith(("Group", "Reconcile")) else read(COMMIT), heading)
    assert s, f"specwright-commit SKILL.md has no section {heading}"
    return flat(s)


class GroupCommits(unittest.TestCase):
    """commit-per-task-group: the commit skill's group mode, evidence and recovery rules."""

    def test_commit_reads_granularity_task_default(self):
        s1 = commit_sec(r"1\. Before the first task")
        self.assertRegex(s1, r"(?i)`commit_granularity`.{0,120}`openspec/specwright\.yaml`", "step 1 does not read commit_granularity from specwright.yaml")
        self.assertRegex(s1, r"(?i)\bonce\b.{0,60}apply run|apply run.{0,60}\bonce\b", "the setting is not read once per apply run")
        self.assertRegex(s1, r"(?i)(no setting|unset|absent|omitted).{0,80}`task`|`task`.{0,80}(no setting|unset|default)",
                         "an unset commit_granularity does not mean `task`")
        self.assertRegex(flat(read(COMMIT)), r"(?i)task mode.{0,200}no `?Specwright-Task`? trailers?|no `?Specwright-Task`? trailers?.{0,80}task mode",
                         "task mode is not said to write no trailers")
        s2 = commit_sec(r"2\. After each task")
        self.assertRegex(s2, r"Subject: `<type>\(<change-name>\): task X\.Y <task text>` with the full task text", "task mode's subject text changed")

    def test_commit_stops_on_unknown_granularity(self):
        s1 = commit_sec(r"1\. Before the first task")
        self.assertRegex(s1, r"(?i)other than `task` or `group`.{0,160}stop.{0,80}before any commit|any other value.{0,160}stop.{0,80}before any commit",
                         "an unknown value does not stop before any commit")
        self.assertRegex(s1, r"(?i)(name|report)\w* the value.{0,60}`task`.{0,20}`group`|the value and `task` and `group`|value.{0,80}both allowed",
                         "the stop does not name the value and the two allowed ones")

    def test_commit_group_waits_for_every_task(self):
        s2 = commit_sec(r"Group mode")
        self.assertRegex(s2, r"(?i)group mode.{0,400}uncommitted until every task of the group is ticked",
                         "group mode does not leave the group uncommitted until every task is ticked")
        self.assertRegex(s2, r"(?i)freshly verified|fresh verification|verified (again|yourself)", "the group is not committed after fresh verification")
        self.assertRegex(s2, r"(?i)once.{0,120}by name", "the group is not committed once, files by name")
        self.assertRegex(s2, r"(?i)no commit holds.{0,60}(part|tick)|never commit part of a group|nothing of an incomplete group",
                         "an interrupted group may leave a partial commit")
        self.assertRegex(s2, r"`<type>\(<change-name>\): group N <group heading text>`", "no group subject")
        self.assertRegex(s2, r"(?i)`## N\. <text>`.{0,200}(no|missing).{0,80}stop|(no|missing) .{0,40}heading.{0,120}no commit",
                         "a group with no numbered heading does not stop")
        self.assertRegex(s2, r"(?i)exactly N before the dot|integer major|major number|before the dot", "membership by the ID's major number is not stated")

    def test_commit_group_trailers_in_final_block_before_coauthor(self):
        s2 = commit_sec(r"Group mode")
        self.assertRegex(s2, r"One `Specwright-Task: X\.Y` trailer per (covered )?task", "no one-trailer-per-task rule")
        self.assertRegex(s2, r"(?i)task order", "the trailers are not in task order")
        self.assertRegex(s2, r"(?i)final trailer block.{0,160}`?Co-authored-by`?|`?Co-authored-by`?.{0,160}final trailer block",
                         "the trailers are not placed in the final trailer block with Co-authored-by")
        self.assertRegex(s2, r"(?i)before.{0,60}`?Co-authored-by`?", "the trailers do not come before Co-authored-by")

    def test_commit_one_group_pending_at_a_time(self):
        s2 = commit_sec(r"Group mode")
        self.assertRegex(s2, r"(?i)complete group is committed.{0,120}before any task of another group is ticked",
                         "a complete group is not committed before another group's task is ticked")
        self.assertRegex(s2, r"(?i)parallel.{0,200}(one group at a time|serial)|(one group at a time|serial).{0,200}parallel",
                         "parallel dispatch is not serialised at tick and commit")
        self.assertRegex(s2, r"(?i)commit fails.{0,200}no task of (any )?(another|other) group.{0,60}ticked|fails.{0,200}tick nothing",
                         "a failed group commit does not block ticking another group")
        self.assertRegex(s2, r"(?i)report.{0,80}failed.{0,60}group|names? the failed", "a failed group commit is not reported")

    def test_commit_pending_ticks_wait_for_group(self):
        s = flat(read(COMMIT))
        self.assertRegex(s, r"(?i)planning (commit )?and amendment commits? (never|do not|must not) stage.{0,120}`?tasks\.md`?.{0,120}ticks?",
                         "planning and amendment commits may stage a tasks.md that ticks an uncovered task")
        self.assertRegex(s, r"(?i)waits? for (its|the) group commit", "that tasks.md does not wait for its group commit")
        self.assertRegex(s, r"(?i)untracked `?tasks\.md`?.{0,120}already ticks.{0,120}stop.{0,40}(apply )?before any commit",
                         "an untracked tasks.md that already ticks a task does not stop apply")
        self.assertRegex(s, r"(?i)untracked `?tasks\.md`?.{0,300}(name|list)\w* the (ticked )?tasks", "the stop does not name the ticked tasks")

    def test_commit_one_pending_group_resumes(self):
        s = commit_sec(r"Group mode")
        self.assertRegex(s, r"(?i)exactly one (pending )?group.{0,300}re-?verif\w*.{0,200}(finish|remaining|open).{0,200}commit once",
                         "one pending group is not re-verified, finished and committed once")
        self.assertRegex(s, r"(?i)never remove a tick|ticks are never removed|never untick", "a tick may be removed")

    def test_commit_two_pending_groups_ask(self):
        s = commit_sec(r"Group mode")
        self.assertRegex(s, r"(?i)more than one (pending )?group.{0,200}no commit.{0,120}list.{0,80}ask",
                         "two pending groups do not make no commit, list them and ask")

    def test_commit_resumed_red_step_rule(self):
        s = commit_sec(r"Group mode")
        self.assertRegex(s, r"(?i)ticked red step.{0,200}running its named test.{0,120}(must )?exist.{0,60}pass",
                         "a ticked red step is not re-verified by running its named test")
        self.assertRegex(s, r"(?i)body (says|states).{0,80}red output.{0,40}unavailable", "the commit body does not say the red output is unavailable")
        self.assertRegex(s, r"(?i)(stays|stay|remains|kept) ticked", "the red step does not stay ticked")
        self.assertRegex(s, r"(?i)(named test|test) (is )?missing.{0,120}no commit.{0,120}report|missing.{0,60}test.{0,120}no commit.{0,80}report",
                         "a missing named test does not stop the commit and get reported")

    def test_commit_never_regroups(self):
        s = commit_sec(r"Group mode")
        self.assertRegex(s, r"(?i)never amend, squash, rebase or regroup", "history rewriting is not forbidden")
        self.assertRegex(s, r"(?i)published or not", "the rule does not cover published commits")
        self.assertRegex(s, r"(?i)covers only the (group's )?tasks? (of its group )?(that have|with) no evidence",
                         "a group commit may cover tasks already committed")
        self.assertRegex(s, r"(?i)mixes? (per-task and group|both)( commits| forms)?.{0,120}once.{0,60}(naming|names) the group|report.{0,60}once.{0,60}group",
                         "a mixed group is not reported once by name")
        self.assertRegex(s, r"(?i)PR (fix|feedback).{0,120}new commit|fix round.{0,120}new commit",
                         "a PR fix round after group commits is not said to be a new commit")
        self.assertRegex(flat(read(COMMIT)), r"(?i)never.{0,200}batch tasks into one commit",
                         "the closing never-batch line is gone")

    def test_commit_uses_task_cover_in_reconcile_and_end_check(self):
        for name, sec in (("Reconcile", commit_sec(r"Reconcile \(")), ("step 3", commit_sec(r"3\. When every task"))):
            self.assertIn("<sw> commit task-cover", sec, f"{name} does not use `<sw> commit task-cover`")
            self.assertRegex(sec, r"--repo.{0,80}--range.{0,80}--tasks.{0,80}--change", f"{name} does not give the task-cover arguments")
            self.assertRegex(sec, r"(?i)(fails?|exit(s)? (non-zero|1|2|3)|no coverage data).{0,200}(no commit|stop)", f"{name}: a task-cover failure does not stop")
        self.assertRegex(commit_sec(r"3\. When every task"), r"(?i)each repo|both repos|every repo",
                         "the end check does not run task-cover against each repo when store-backed")

    def test_commit_reports_task_work_commits(self):
        s3 = commit_sec(r"3\. When every task")
        self.assertIn("`<N> tasks, <M> task-work commits, tree clean`", s3, "the completion report is not `<N> tasks, <M> task-work commits, tree clean`")
        self.assertNotRegex(s3, r"task commits, tree clean", "the old `task commits` report remains")
        self.assertRegex(s3, r"`code: <N> tasks, <M> task-work commits, tree clean`", "the store report lines changed or are gone")
        self.assertRegex(s3, r"(?i)exactly one covering commit|covered (twice|more than once)|duplicate", "the end check does not reject a task covered twice")
        self.assertRegex(s3, r"(?i)cross-group", "the end check does not reject a cross-group trailer")

    def test_commit_store_group_pair_code_first_one_message(self):
        s2 = commit_sec(r"Group mode")
        self.assertRegex(s2, r"(?i)group.{0,300}code files here first.{0,300}`tasks\.md`.{0,200}(identical|same) (message )?file",
                         "a store-backed group does not commit code first, then the store, with one message file")
        self.assertRegex(s2, r"(?i)`Code-Changes: none`.{0,60}before the trailers", "a group with no code does not get Code-Changes: none before the trailers")
        rec = commit_sec(r"Reconcile \(")
        self.assertRegex(rec, r"git log -1 --no-show-signature --format=%B <sha>",
                         "Reconcile does not rebuild the store message from the code commit, with signature display off")
        self.assertRegex(rec, r"(?i)trailers? name exactly.{0,120}ticked", "Reconcile does not require the trailers to name exactly the ticked tasks")
        self.assertRegex(rec, r"(?i)no code commit and no uncommitted code change.{0,80}ask|ask.{0,160}no uncommitted code change",
                         "a group tick with no code commit and a clean code tree is not asked about")

    def test_resume_reuses_full_custom_task_message(self):
        steps = commit_sec(r"Reconcile \(")
        self.assertRegex(steps, r"Task mode: gap with a code commit.{0,400}git log -1 --no-show-signature --format=%B <sha>.{0,80}Never format it again")

    def test_commit_reconcile_exempts_this_sessions_open_group_ticks(self):
        rec = commit_sec(r"Reconcile \(")
        self.assertRegex(rec, r"(?i)ticks this session made in the group it has open.{0,160}not gaps",
                         "Reconcile treats this session's earlier ticks in its open group as gaps")
        self.assertRegex(rec, r"(?i)inherited from an earlier.{0,40}session.{0,60}(still|are) (gaps|reconciled)",
                         "ticks inherited from an interrupted session are no longer reconciled")
        self.assertRegex(rec, r"(?i)the task this session just ticked and is committing now is not a gap",
                         "task mode lost the exemption for the task being committed now")

    def test_commit_unfittable_group_reports_group_and_limit(self):
        s2 = commit_sec(r"Group mode")
        self.assertRegex(s2, r"(?i)exit 1.{0,200}group.{0,120}72|group.{0,200}exit 1.{0,120}72", "an unfittable group subject does not report the group and the 72 limit")

    def test_commit_switching_back_to_task_mode(self):
        s = flat(read(COMMIT))
        self.assertRegex(s, r"(?i)back to `?task`? mode.{0,200}per-task commits?.{0,120}split rule|`task` with a pending group.{0,200}per-task",
                         "switching back to task mode with a pending group is not covered")

    def test_schema_apply_commits_per_configured_granularity(self):
        apply = flat(schema_block("apply:"))
        self.assertRegex(apply, r"commit per the configured granularity", "the apply instruction does not say to commit per the configured granularity")
        self.assertNotRegex(apply, r"commit task by task \(the commit rules say how to split a group\)", "the apply instruction still says only to commit task by task")

    def test_template_readme_and_contributing_name_the_setting(self):
        tpl = read(ROOT / "templates" / "openspec" / "specwright.yaml")
        self.assertRegex(tpl, r"(?m)^# commit_granularity: task\b", "the template has no commented `commit_granularity: task`")
        readme = flat(read(WORKFLOW))
        self.assertRegex(readme, r"commit_granularity", "docs/workflow.md never names commit_granularity")
        self.assertRegex(readme, r"`<type>\(<change>\): group N <group heading>`", "the docs/workflow.md commit table has no group subject")
        self.assertRegex(readme, r"Specwright-Task: X\.Y", "docs/workflow.md does not name the Specwright-Task trailer")
        self.assertNotRegex(readme, r"One commit per task, orchestrator re-verifies", "the docs/workflow.md apply row still says only one commit per task")
        self.assertRegex(flat(read(CONTRIBUTING)), r"commit_granularity", "CONTRIBUTING does not name the granularity setting")


BRANCH_SKILL = ROOT / "skills" / "specwright-branch" / "SKILL.md"


class GitButlerSkillText(unittest.TestCase):
    """add-gitbutler-backend (vcs-backends): debug never stashes, the gate notes a missing `but` skill, the install offers it."""

    def test_debug_never_stashes_on_gitbutler(self):
        t = read(DEBUG)
        line = next((l for l in t.splitlines() if re.search(r"(?i)never stash", l) and re.search(r"(?i)gitbutler", l)), None)
        self.assertIsNotNone(line, "debug does not say never to stash on GitButler")
        self.assertRegex(line, r"(?is)dirty_paths.{0,200}ask.{0,120}(set|commit|abort)|ask.{0,200}dirty_paths",
                         "debug does not show the changed paths and ask on GitButler")
        self.assertRegex(line, r"(?is)reproduce nothing until|wait for the answer",
                         "debug does not wait for the user's answer before reproducing on GitButler")
        # the Git stash is scoped to the Git backend, and the state document names the GitButler backend
        for l in t.splitlines():
            if "git stash push" in l:
                self.assertRegex(l, r"(?i)on the Git backend", "a `git stash push` instruction is not limited to the Git backend")
        self.assertRegex(t, r"`backend` \(`git`, `jj` or `gitbutler`\)", "debug does not list gitbutler as a backend")
        self.assertRegex(t, r"(?is)### Stash \(Git backend only\)", "the stash section is no longer Git-only")

    def test_branch_gate_loads_gitbutler_skill_without_copy_check(self):
        """gitbutler-in-repo-install D3: no unchanged-copy check; `but skill check --local --json` still runs."""
        t = flat(mode_text(BRANCH_SKILL, "create"))
        self.assertNotRegex(t, r"git diff --quiet", "the gate still compares a skill copy with main")
        self.assertNotRegex(t, r"git status --porcelain -- <dir>", "the gate still checks a skill copy for uncommitted edits")
        self.assertNotRegex(t, r"(?i)do not load that copy", "the gate still refuses a changed copy")
        self.assertRegex(t, r"(?is)`gitbutler` skill", "the gate does not point the agent to GitButler's own skill")
        self.assertRegex(t, r"`but skill check --local --json`", "the gate no longer runs `but skill check --local --json`")

    def test_readme_offers_both_locations_with_warnings(self):
        """gitbutler-in-repo-install D2: Step 2 offers in-repo and user-level targets everywhere; the note carries the warnings."""
        text = read(INSTALL)
        s2 = flat(step(text, "Step 2"))
        self.assertRegex(s2, r"(?<![~/\w])\.claude/skills/", "Step 2 does not offer the in-repo skills directory")
        self.assertRegex(s2, r"(?<![~/\w])\.agents/skills/", "Step 2 does not offer the in-repo Codex skills directory")
        for target in ("~/.claude/skills/", "~/.claude/agents/", "~/.agents/skills/", "~/.omp/agents/"):
            self.assertIn(target, s2, "Step 2 does not offer the user-level target " + target)
        self.assertRegex(s2, r"(?is)user-level.{0,200}shared by every project on the machine",
                         "Step 2 does not warn that a user-level install is shared by every project")
        self.assertRegex(s2, r"(?is)vcs: gitbutler.{0,400}every applied branch shares the work tree.{0,300}in-repo skills.{0,300}the user's job",
                         "Step 2 does not warn that applied GitButler branches share in-repo skills")
        self.assertRegex(s2, r"(?is)Claude Code.{0,100}user-level `specwright-\*` skill.{0,60}in-repo",
                         "Step 2 does not say a user-level skill overrides the in-repo one in Claude Code")
        self.assertRegex(s2, r"(?is)0\.14\.0 or newer.{0,200}no other project.{0,200}restart.{0,200}`scripts_in_workspace`",
                         "Step 2 does not say how to move from user level to in repo, with the old copy's symptom")
        note = section(text, "Where the skills live")
        self.assertIsNotNone(note, "the install guide has no 'Where the skills live' note")
        n = flat(note)
        self.assertRegex(n, r"(?is)user-level install is shared by every project on the machine",
                         "the note does not say a user-level install is shared")
        self.assertRegex(n, r"(?is)Claude Code.{0,200}user-level.{0,100}overrides? .{0,60}in-repo.{0,200}(project over user|agents resolve project)",
                         "the note does not give the Claude Code precedence")
        self.assertRegex(n, r"(?is)mixed install.{0,100}(runs|run) the user-level skills", "the note does not say a mixed install runs the user-level skills")
        self.assertRegex(n, r"(?is)(update|updating).{0,120}0\.14\.0 or newer.{0,200}(remove|removing).{0,200}no other project.{0,200}restart",
                         "the note does not say how to move from user level to in repo")
        self.assertRegex(n, r"(?is)`scripts_in_workspace`.{0,100}(older|symptom)|(older|symptom).{0,200}`scripts_in_workspace`",
                         "the note does not name scripts_in_workspace as the symptom of an older copy")
        self.assertRegex(n, r"(?is)`openspec-\*` skills and `/opsx:\*` commands.{0,100}always in the repo.{0,150}`openspec init`",
                         "the note does not say OpenSpec's own skills are always in the repo")
        self.assertRegex(n, r"(?is)GitButler.{0,500}unassigned changes.{0,200}(branch of your own|your own branch).{0,200}commit on main.{0,60}does not apply",
                         "the note does not say how in-repo install files are committed on GitButler")
        self.assertRegex(n, r"(?is)(only|just) a warning|no detection|neither detects nor refuses",
                         "the note does not say it is a warning only")

    def test_readme_warns_about_install_location(self):
        """ADR 0021: the README keeps a short install-location warning; the install guide carries the detail."""
        sec = flat(section(read(README), r"Install\s*$") or "")
        self.assertTrue(sec, "the README has no Install section")
        self.assertRegex(sec, r"(?is)user-level install is shared by every project on the machine",
                         "the README does not warn that a user-level install is shared by every project")
        self.assertRegex(sec, r"(?is)keeping the skills consistent.{0,200}is your job",
                         "the README does not say keeping installed skills consistent is the user's job")
        self.assertIn("(docs/install.md#where-the-skills-live)", sec, "the README warning does not link the install guide's note")

    def test_no_user_level_only_wording_left(self):
        """gitbutler-in-repo-install: neither refusal code is documented as live, and nothing says GitButler needs user level."""
        arch = "\n".join(l for l in read(ROOT / "openspec" / "architecture.md").splitlines() if not l.startswith("| [0019]"))
        install = read(INSTALL)
        note = section(install, "Where the skills live")
        readme_rest = "\n".join(read(page) for page in GUIDES if page != INSTALL)
        readme_rest += "\n" + (install.replace(note, "") if note else install)
        # Step 2's migration warning may name the old copy's symptom; nothing else outside the note may.
        readme_rest = re.sub(r"older user-level copy stops every `vcs\.sh` call with\s+`scripts_in_workspace`", "", readme_rest)
        for name, text in (("the README and docs pages", readme_rest), ("specwright-branch", all_text(BRANCH_SKILL)), ("architecture", arch)):
            for code in ("scripts_in_workspace", "target_in_workspace"):
                self.assertNotIn(code, text, f"{name} still names {code}")
        self.assertIn("`scripts_in_workspace`", note or "", "the migration note does not name the old copy's symptom")
        self.assertNotIn("target_in_workspace", note or "", "the note names target_in_workspace")
        guides = [(page.relative_to(ROOT).as_posix(), read(page)) for page in GUIDES]
        for name, text in (*guides, ("specwright-branch", all_text(BRANCH_SKILL)), ("architecture", arch)):
            f = flat(text)
            self.assertNotRegex(f, r"(?i)user level on this backend|user-level only|only at user level|must be installed at user level"
                                   r"|installed at user level on this backend|outside the repo, never into it",
                                f"{name} still says GitButler needs a user-level install")

    def test_branch_gate_notes_missing_but_skill(self):
        t = flat(mode_text(BRANCH_SKILL, "create"))
        self.assertRegex(t, r"`but skill check", "the gate never runs `but skill check`")
        self.assertRegex(t, r"(?is)`but skill check.{0,400}(missing|not installed).{0,200}(out of date|outdated|stale)",
                         "the gate does not name a missing or out-of-date skill")
        self.assertRegex(t, r"(?is)`but skill check.{0,700}`but skill install --path <[^>]+>(/gitbutler)?`",
                         "the note does not carry the install command with --path")
        self.assertRegex(t, r"(?is)`but skill check.{0,900}(a note|note it|notes).{0,120}(not a stop|never a stop|without stopping)",
                         "the missing-skill note is not marked as not a stop")
        self.assertRegex(t, r"(?is)`but skill check.{0,900}[ ]once[ ]", "the missing-skill note is not given once")
        self.assertRegex(t, r"(?is)probe\s+passed.{0,900}`but skill check", "the check does not run after the probe passed")
        self.assertRegex(t, r"(?is)load the `gitbutler` skill|`gitbutler` skill", "the gate does not point the agent to GitButler's own skill")
        self.assertRegex(t, r"(?is)GitButler.{0,400}(beside|alongside|leave).{0,120}(applied|other)",
                         "the gate does not describe the workspace gate (the change branch is applied beside the others)")
        self.assertRegex(t, r"(?is)will not commit|not part of this change",
                         "the gate does not list other uncommitted changes as not committed by this change")

    def test_but_skill_install_only_on_yes(self):
        s6 = flat(step(read(INSTALL), "Step 6"))
        self.assertRegex(s6, r"`but skill install --path <[^>]+>(/gitbutler)?`", "the install prompt never offers `but skill install --path`")
        self.assertRegex(s6, r"(?is)vcs: gitbutler.{0,600}`but skill install --path", "the offer is not tied to `vcs: gitbutler`")
        self.assertRegex(s6, r"(?is)(each|every)\s+(chosen|selected)\s+(agent|skills)", "the offer is not made for each selected agent")
        self.assertRegex(s6, r"(?is)`but skill install --path.{0,500}only\s+(on|after|when)\s+(the\s+)?user'?s?\s+(yes|says yes|answers yes)|only\s+on\s+(the\s+)?user'?s?\s+yes.{0,300}`but skill install",
                         "the install does not run only on the user's yes")
        self.assertRegex(s6, r"(?is)(declin\w*|answers?\s+no|not\s+yes).{0,200}(runs?\s+no\s+`but skill install`|no\s+`but skill install`|nothing)",
                         "a declined offer does not say nothing is installed")
        self.assertRegex(s6, r"(?is)(never|not).{0,60}(global|silently)", "the prompt does not rule out a global or silent install")
        s7 = flat(step(read(INSTALL), "Step 7"))
        self.assertRegex(s7, r"(?is)gitbutler", "the verify step does not allow the GitButler skill directory beside the Specwright skills")
        r = flat(read(SETTINGS))
        self.assertRegex(r, r"(?is)GitButler.{0,3000}`but skill install --path", "the docs/settings.md GitButler section does not name the offer")

    def test_gitbutler_validate_read_from_pinned_context(self):
        """fix-m5-gaps D8 (#151): on GitButler the settings are read only through `<sw> pr context --branch`, right before use."""
        pr = flat(mode_text(PR_SKILL, "ship", "store", "gitbutler"))
        self.assertRegex(pr, r"(?is)Before any push, run `pr\.validate`.{0,500}On GitButler.{0,200}read `validate` from "
                             r"`<sw> pr context --code <code toplevel> --branch <branch>` right before each run, "
                             r"never from the settings file and never from an earlier read.{0,300}`settings_not_pinned`.{0,200}"
                             r"stops before the command runs",
                         "the push rule does not read validate from the pinned context right before each run on GitButler")
        self.assertRegex(pr, r"(?is)Settings per repo:.{0,1200}On GitButler the call \(repo-local too\) is "
                             r"`<sw> pr context --code <code toplevel> --branch <branch>`.{0,120}`settings_not_pinned`"
                             r".{0,60}stops ship", "ship does not pass --branch <branch> to context on GitButler")
        watch = flat(section(mode_text(PR_SKILL, "watch", "gitbutler"), "watch"))
        self.assertRegex(watch, r"(?is)Before the first wait, read the merge settings.{0,900}On GitButler the call is "
                                r"`<sw> pr context --code <code toplevel> --branch <branch>`.{0,120}`settings_not_pinned`",
                         "watch does not pass --branch <branch> to context on GitButler")
        cleanup = flat(section(mode_text(PR_SKILL, "cleanup", "gitbutler"), "Cleanup after merge"))
        self.assertRegex(cleanup, r"(?is)`<sw> vcs delete-branch --branch <branch> --force --merged-commit.{0,400}after that pull and "
                                  r"delete, read `merge` and `delete_branch` from `<sw> pr context --code <code toplevel> "
                                  r"--after-merge --branch <branch>`.{0,500}`settings_not_pinned`.{0,60}`but pull`",
                         "cleanup does not read the merge settings with --after-merge --branch after its pull and delete")
        finish = flat(modes_text(FINISH, ("fresh-pr", "gitbutler"), ("cleanup", "gitbutler")))
        self.assertRegex(finish, r"(?is)read `merge` from `<sw> pr context` \(on GitButler: "
                                 r"`<sw> pr context --code <code toplevel> --branch <branch>`",
                         "finish does not pass --branch <branch> to context on GitButler")
        self.assertRegex(finish, r"(?is)on GitButler from `<sw> pr context --code <code toplevel> --after-merge "
                                 r"--branch <branch>` run after the pull and the delete",
                         "finish cleanup does not use --after-merge --branch <branch> after its pull and delete")

class Packs(unittest.TestCase):
    """pack-mechanism group 6: the install prompt drives packs."""

    def s(self, n):
        t = step(read(INSTALL), "Step %d" % n)
        self.assertTrue(t, "the install guide has no install Step %d" % n)
        return flat(t)

    def test_readme_pack_steps_drive_sw_update(self):
        # Step 3 no longer reads an interface from `plan`: every download is interface 3, with the pack subcommands
        self.assertNotRegex(self.s(3), r"(?i)predates packs|interface 1|interface 2", "Step 3 still handles an older interface")
        prompt_text = flat(prompt())
        self.assertNotRegex(prompt_text, r"(?i)interface[- ][12]\b", "the prompt still names interface 1 or 2")

    def test_readme_step5_pack_lines_follow_the_copy_too(self):
        # a project with no config.yaml gets the template copied; its pack lines must still be merged, or pack-verify fails
        raw = step(read(INSTALL), "Step 5")
        self.assertRegex(raw, r"(?m)^- Pack lines, after the copy or the merge above",
                         "Step 5 merges pack lines only under 'Otherwise' (an existing config.yaml)")

    def test_readme_step2_packs_need_in_repo_skills(self):
        s2 = self.s(2)
        self.assertRegex(s2, r"(?is)`packs:`.{0,200}in-repo skills directories.{0,200}`packs_user_level`", "Step 2 does not state the in-repo rule")
        gb = s2[s2.index("GitButler"):]
        self.assertRegex(gb, r"`packs_user_level`", "Step 2's GitButler bullet does not repeat the user-level pack refusal")
        self.assertRegex(s2, r"0023", "Step 2 does not cite ADR 0023")

    def test_readme_step4_passes_pack_options_and_reports_refusals(self):
        s4 = self.s(4)
        for tok in ("--pack <name>", "--pack-doc <pack>.<id>=<path>", "packs_previous", "documents", "adopted"):
            self.assertIn(tok, s4, "Step 4 lacks " + tok)
        for code in ("pack_unknown", "pack_requires", "pack_cycle", "packs_on_store", "packs_user_level", "unmanaged_skill", "pack_doc_path"):
            self.assertIn(code, s4, "Step 4 does not report " + code)

    def test_readme_step5_removes_previous_pack_lines(self):
        s5 = self.s(5)
        self.assertRegex(s5, r"(?is)`\[pack:<name>\] `.{0,400}`context:`.{0,200}`rules\.<artifact>`.{0,200}`operations\.<op>\.guidance`",
                         "Step 5 does not remove [pack:<name>] lines from context, rules and operations")
        self.assertRegex(s5, r"(?is)enabled now or in `packs_previous`", "Step 5 does not limit removal to packs enabled now or previously")
        self.assertRegex(s5, r"(?is)never.{0,80}current `packs\.json`", "Step 5 does not rule out the current packs.json")

    def test_readme_step5_keeps_unmanaged_pack_lines(self):
        s5 = self.s(5)
        self.assertRegex(s5, r"(?is)keep every other `\[pack:` line.{0,200}not managed.{0,120}enable the pack",
                         "Step 5 does not keep and report other [pack: lines")

    def test_readme_step5_writes_quoted_entries_and_verifies(self):
        s5 = self.s(5)
        self.assertRegex(s5, r"(?is)double-quoted.{0,300}flow sequence", "Step 5 does not require double-quoted entries")
        self.assertRegex(s5, r"(?is)dependencies first.{0,80}name.{0,80}manifest order", "Step 5 does not give the pack and line order")
        self.assertRegex(s5, r"(?is)`pack-verify`.{0,120}`--previous <name>`.{0,200}`packs_previous`", "Step 5 does not run pack-verify with --previous")
        self.assertRegex(s5, r"(?is)missing.{0,40}duplicate.{0,40}not_enabled.{0,120}(do not|never) stamp", "Step 5 does not withhold the stamp on a pack-verify failure")

    def test_readme_step6_packs_are_user_data(self):
        s6 = self.s(6)
        self.assertRegex(s6, r"(?is)`packs\.`.{0,300}user data.{0,300}never compared, added.{0,100}listed as removed",
                         "Step 6 does not treat packs. as user data")
        self.assertRegex(s6, r"(?is)`packs\.`.{0,100}`release\.version_files\.`.{0,100}user data",
                         "the user-data sentence does not also name release.version_files.")

    def test_readme_step6_never_adds_packs_keys(self):
        t = read(ROOT / "templates" / "openspec" / "specwright.yaml")
        self.assertRegex(t, r"(?m)^# packs:\s*$", "the template has no commented packs: example")
        self.assertNotRegex(t, r"(?m)^packs:", "the template enables packs: uncommented")
        self.assertRegex(t, r"(?m)^#\s+gamedev:", "the packs example does not show a pack")
        self.assertRegex(t, r"(?is)packs/README\.md", "the packs example does not point at packs/README.md")
        self.assertRegex(self.s(6), r"(?is)never.{0,40}add", "Step 6 does not say packs keys are never added")

    def test_readme_step7_checks_packs_and_creates_documents(self):
        s7 = self.s(7)
        self.assertRegex(s7, r"(?is)pack skills.{0,200}every chosen skills dir", "Step 7 does not check pack skills")
        self.assertRegex(s7, r"(?is)`pack-verify`.{0,20}passes", "Step 7 does not require a passing pack-verify")
        self.assertRegex(s7, r"(?is)stamp.{0,400}`pack-docs`.{0,300}never overwrites.{0,100}created.{0,40}kept",
                         "Step 7 does not run pack-docs after the stamp")

    def test_readme_pack_steps_follow_step5_through_sw_update(self):
        # a skipped Step 5 leaves another project's config.yaml: it must not block the stamp
        s5, s7 = self.s(5), self.s(7)
        self.assertRegex(s5, r"(?is)`sw update` `pack-verify`", "Step 5 does not run `sw update pack-verify`")
        self.assertNotRegex(s5, r"(?is)interface", "Step 5 still conditions pack-verify on an interface")
        self.assertRegex(s7, r"(?is)`sw update` `pack-verify` passes.{0,200}Step 5 was skipped",
                         "Step 7 does not exempt the pack-verify check when Step 5 was skipped")
        self.assertRegex(s7, r"(?is)after the stamp, run `sw update` `pack-docs`", "Step 7 does not run `sw update pack-docs` after the stamp")
        self.assertNotRegex(s7, r"(?is)interface", "Step 7 still conditions a pack step on an interface")

    def test_readme_step8_reports_packs(self):
        s8 = self.s(8)
        self.assertRegex(s8, r"(?is)packs installed or removed.{0,200}adopted skills.{0,200}`\[pack:` lines.{0,200}documents created or kept",
                         "Step 8 does not report packs, adopted skills, unmanaged lines and documents")

    def test_readme_treats_packs_json_like_version(self):
        r = flat(read(INSTALL))
        self.assertRegex(r, r"(?is)`openspec/\.specwright/packs\.json`.{0,120}like `VERSION`.{0,120}(commit both|ignore both)",
                         "the install guide does not say to treat packs.json like VERSION")

    def test_readme_has_packs_section(self):
        sec = section(read(PACKS), r".*Packs")
        self.assertTrue(sec, "docs/packs.md has no Packs section")
        self.assertIn("packs/README.md", sec)
        for name in ("ui-prototyping", "gamedev", "godot"):
            self.assertIn("`%s`" % name, sec, "the Packs section does not list the shipped %s pack" % name)

    # group 7: roadmap init and the pack mode

    def init_step(self, n):
        t = mode_step("init", n)
        self.assertTrue(t, "roadmap init has no step %d" % n)
        return flat(t)

    def pack_mode(self):
        sec = section(mode_text(ROADMAP, "pack"), r"pack\b")
        self.assertTrue(sec, "roadmap SKILL.md has no ## pack")
        return flat(sec)

    def test_roadmap_init_offers_packs_with_requirements(self):
        s2 = self.init_step(2)
        self.assertRegex(s2, r"(?is)`openspec/\.specwright/packs\.json`.{0,300}`signals`", "init step 2 does not match the catalogue signals")
        self.assertIn("git ls-files --cached --others --exclude-standard", s2, "init step 2 does not list tracked and untracked files")
        self.assertRegex(s2, r"(?is)not enabled.{0,300}`requires`|`requires`.{0,300}not enabled", "init step 2 does not offer not-enabled packs with their requirements")
        self.assertRegex(s2, r"(?is)as one offer", "init step 2 does not make one offer per pack set")

    def test_roadmap_init_enables_only_on_yes(self):
        s2 = self.init_step(2)
        self.assertRegex(s2, r"(?is)only on (the user's )?yes.{0,300}`packs:`.{0,100}`openspec/specwright\.yaml`", "init step 2 does not add packs only on yes")
        self.assertRegex(s2, r"(?is)rerun the install prompt.{0,100}\*\*pack\*\* `<name>`", "init step 2 does not tell the user to rerun the install and run pack")
        self.assertRegex(s2, r"(?is)declin\w+.{0,100}`packs:` (is )?unchanged", "init step 2 does not leave packs: unchanged on a decline")

    def test_roadmap_init_offer_names_in_repo_need(self):
        s2 = self.init_step(2)
        self.assertRegex(s2, r"(?is)in-repo skills directories.{0,200}user-level install refuses.{0,60}`packs_user_level`",
                         "the pack offer does not name the in-repo install need")

    def test_roadmap_init_no_packs_on_store(self):
        s2 = self.init_step(2)
        self.assertRegex(s2, r"(?is)planning root is a store.{0,200}offer\w* no pack.{0,200}not supported there yet",
                         "init step 2 does not withhold packs on a store")

    def test_roadmap_init_offers_packs_repo_local(self):
        s2 = self.init_step(2)
        self.assertRegex(s2, r"(?is)repo-local.{0,200}offer", "init step 2 does not offer packs for a repo-local planning root")
        self.assertRegex(s2, r"(?is)uncommitted", "init step 2 does not count an uncommitted signal file")

    def test_roadmap_init_asks_pack_questions_in_two_rounds(self):
        s2 = self.init_step(2)
        self.assertRegex(s2, r"(?is)enabled packs?.{0,200}`init`.{0,40}`questions`.{0,300}two batched rounds.{0,200}no third round",
                         "init step 2 does not fold pack questions into the two rounds")
        self.assertRegex(s2, r"(?is)recommended default", "pack questions have no recommended default")
        self.assertRegex(s2, r"(?is)write.{0,40}answers into (each|the) pack document", "init does not write answers into the pack documents")

    def test_pack_documents_are_not_gated(self):
        s5 = self.init_step(5)
        self.assertRegex(s5, r"(?is)pack documents.{0,200}context", "the baseline review request does not name pack documents as context")
        self.assertRegex(s5, r"(?is)pack documents? (is|are) never gated.{0,200}never voids", "step 5 does not say editing a pack document never voids the verdict")

    def test_roadmap_init_missing_pack_document(self):
        s2 = self.init_step(2)
        self.assertRegex(s2, r"(?is)document.{0,80}missing.{0,200}rerun the install prompt.{0,200}(not|never)[^.]{0,20}from memory",
                         "init does not send a missing pack document to the install prompt")

    def test_roadmap_pack_mode_commits_on_docs_branch(self):
        p = self.pack_mode()
        self.assertIn("`docs/pack-<name>`", p)
        self.assertRegex(p, r"(?is)Committing project files.{0,300}never on (main|`main`|<main>)|never on (main|<main>).{0,300}Committing project files",
                         "pack mode does not commit through the procedure, off main")
        self.assertRegex(p, r"(?is)one batched round.{0,60}recommended default", "pack mode does not ask one round with defaults")
        self.assertRegex(p, r"(?is)without removing user content", "pack mode may remove user content")
        self.assertRegex(p, r"(?is)no review.{0,200}`openspec/architecture-review\.md`.{0,60}unchanged", "pack mode runs a review or changes the verdict")
        self.assertRegex(p, r"(?is)`finish`", "pack mode is not finished per the finish setting")
        self.assertIn("docs/pack-<name>", committing_project_files(), "Committing project files does not cover pack")

    def test_roadmap_pack_mode_needs_installed_pack(self):
        p = self.pack_mode()
        self.assertRegex(p, r"(?is)enabled and installed.{0,200}packs\.json", "pack mode does not need the pack installed")
        self.assertRegex(p, r"(?is)not listed.{0,200}writes? nothing.{0,200}under `packs:`.{0,100}rerun the install prompt",
                         "pack mode does not stop with the fix when the pack is not installed")
        fm, _ = frontmatter(read(ROADMAP))
        self.assertRegex(fm, r"pack", "the skill description does not list the pack mode")


if __name__ == "__main__":
    unittest.main()
