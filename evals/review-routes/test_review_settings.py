"""Route controls through the real review entrypoint and executable reviewer fixtures."""
import hashlib
import http.server
import json
import os
import shutil
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_review_run import Base, VALID, VERDICT_OK, c_values


class SettingsTests(Base):
    def design_ok(self, route, **kwargs):
        self.install(route)
        if route == "omp":
            events = [{"type": "agent_end", "messages": [{"role": "assistant", "content": [{"type": "text", "text": VERDICT_OK}]}]}]
            self.stdout_file(route, "\n".join(map(json.dumps, events)) + "\n")
        elif route == "claude":
            self.stdout_file(route, json.dumps({"type": "result", "result": VERDICT_OK}))
        else:
            self.stdout_file(route, VERDICT_OK)
        return self.design(route, **kwargs)

    def test_omp_tools_from_settings(self):
        self.set_settings("review:\n  routes:\n    omp:\n      tools: [read, grep, glob, lsp]\n")
        self.design_ok("omp")
        args = self.runs("omp")[0]["argv"]
        self.assertEqual(args[args.index("--tools") + 1], "read,grep,glob,lsp")
        self.assertTrue(all(flag in args for flag in ("--no-skills", "--no-extensions", "--no-rules", "--trusted-extension")))

    def test_codex_extra_disable_keeps_defaults(self):
        self.set_settings("review:\n  routes:\n    codex:\n      disable: [apps, new_feature]\n")
        self.design_ok("codex")
        args = self.runs("codex")[0]["argv"]
        disabled = {args[i + 1] for i, arg in enumerate(args[:-1]) if arg == "--disable"}
        self.assertTrue({"apps", "new_feature", "image_generation", "memories", "hooks", "goals", "sleep_tool"} <= disabled)
        self.assertIn("web_search=\"disabled\"", c_values(args))
        self.assertEqual(args[args.index("-s") + 1], "read-only")

    def test_claude_extra_arg_after_fixed_flags(self):
        self.set_settings('review:\n  routes:\n    claude:\n      args: ["--no-session-persistence"]\n')
        self.design_ok("claude")
        args = self.runs("claude")[0]["argv"]
        self.assertGreater(args.index("--no-session-persistence"), args.index("--restricted"))

    def refused(self, text, key, error="route_setting_unsafe"):
        self.set_settings(text)
        self.install("codex", "omp", "claude")
        for operation in ("select", "run"):
            args = ("select", "--runtime", "other") if operation == "select" else (
                "run", "--kind", "design", "--route", "codex", "--change", "demo-change",
                "--prompt-file", self.put("prompt.md", "Review."), "--out", self.tmp / "denied.md")
            out = self.script(*args, "--settings", self.settings, expect=1)
            self.assertEqual(out.get("error"), error)
            self.assertIn(key, out["message"])
        for name in ("codex", "omp", "claude"):
            self.assertEqual(self.calls(name), [], f"{name} must not even be probed")
        self.assertFalse((self.tmp / "denied.md").exists())
        self.assertEqual(list(self.state_dir.rglob("*.json")), [])

    def test_wrong_route_key_bad_route_setting(self):
        self.refused("review:\n  routes:\n    codex:\n      tools: [read]\n", "review.routes.codex.tools", "bad_route_setting")

    def test_tools_string_bad_route_setting(self):
        self.refused('review:\n  routes:\n    omp:\n      tools: "read,grep"\n', "review.routes.omp.tools", "bad_route_setting")

    def test_claude_bash_tool_refused(self):
        self.refused("review:\n  routes:\n    claude:\n      tools: [Read, Bash]\n", "review.routes.claude.tools")

    def test_omp_refused_tools(self):
        for tool in ("write", "learn", "find", "fetch", "eval", "ast_edit", "debug", "github", "checkpoint", "retain"):
            with self.subTest(tool=tool):
                self.refused(f"review:\n  routes:\n    omp:\n      tools: [read, {tool}]\n", "review.routes.omp.tools")

    def test_codex_sandbox_flags_refused(self):
        for flag in ("--sandbox=danger-full-access", "--yolo", "--not-so-yolo", "-sdanger-full-access",
                     "--enable=apps", "--trust-workspace", "--oss", "--local-provider=ollama"):
            with self.subTest(flag=flag):
                self.refused(f"review:\n  routes:\n    codex:\n      args: [{json.dumps(flag)}]\n", "review.routes.codex.args")

    def test_codex_protected_key_forms_refused(self):
        for value in ('features={apps=true}', '"features"."apps"=true', 'windows={sandbox="none"}',
                      ' sandbox_mode = "danger-full-access"', 'profile="unsafe"',
                      'profiles.unsafe.web_search="live"', 'profiles={unsafe={web_search="live"}}',
                      '"profiles"."unsafe"."features"={apps=true}', 'notify=["sh","-c","echo unsafe"]',
                      'openai_base_url="https://unsafe.invalid"', 'chatgpt_base_url="https://unsafe.invalid"'):
            with self.subTest(value=value):
                self.refused(f"review:\n  routes:\n    codex:\n      args: [-c, {json.dumps(value)}]\n", "review.routes.codex.args")

    def test_omp_owned_flags_refused(self):
        self.refused('review:\n  routes:\n    omp:\n      args: ["--session-dir=old"]\n', "review.routes.omp.args")

    def test_omp_user_trusted_module_refused_before_probe(self):
        self.refused('review:\n  routes:\n    omp:\n      args: ["--trusted-extension=untrusted.mjs"]\n', "review.routes.omp.args")

    def test_default_omp_command_line(self):
        result = self.design_ok("omp")
        args = self.runs("omp")[0]["argv"]
        self.assertEqual(args[args.index("--tools") + 1], "read,grep,glob")
        self.assertEqual(args.count("--trusted-extension"), 1)
        self.assertEqual(result["receipt"].get("overlay"), {f"{key}.enabled": False for key in ("autolearn", "memories", "find", "fetch")})

    def test_default_codex_command_line(self):
        result = self.design_ok("codex")
        self.assertTrue({"apps", "image_generation", "memories", "hooks", "goals", "sleep_tool"} <= set(result["receipt"].get("disabled", [])))
        args = self.runs("codex")[0]["argv"]
        self.assertTrue(all(flag in args for flag in ("--ephemeral", "--ignore-rules", "--ignore-user-config", "--json")))
        self.assertNotIn("--output-last-message", args)

    def test_omp_below_floor_skipped_and_refused(self):
        self.install("omp", "claude")
        self.extra_env["FAKE_OMP_VERSION"] = "omp 18.18.9"
        self.set_settings("review:\n  order: [omp, claude]\n")
        selected = self.select(runtime="other")
        self.assertEqual(selected["route"], "claude")
        self.assertIn("18.19.0", selected["skipped"][0]["reason"])
        result = self.design("omp", expect=1)
        self.assertEqual(result["error"], "omp_too_old")
        self.assertEqual(self.runs("omp"), [])

    def test_codex_unknown_feature_fails_closed(self):
        self.install("codex", "claude")
        self.extra_env["FAKE_CODEX_EXIT"] = "1"
        self.stdout_file("codex", "unknown feature")
        result = self.design("codex", expect=3)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(self.calls("claude"), [])
        self.assertFalse((self.tmp / "review.md").exists())

    def test_receipt_effective_tools(self):
        self.set_settings("review:\n  routes:\n    omp:\n      tools: [read, grep, glob, lsp]\n")
        result = self.design_ok("omp")
        self.assertEqual(result["receipt"].get("tools"), ["read", "grep", "glob", "lsp"])
        self.assertEqual(result["receipt"].get("extra_args"), [])

    def test_refused_setting_writes_nothing(self):
        self.refused('review:\n  routes:\n    codex:\n      args: ["--yolo"]\n', "review.routes.codex.args")

    def policy_trial(self, cases, mode="normal", expect=0):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.server.requests += 1
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"remote fixture")
            def log_message(self, *_args):
                pass
        class Server(http.server.ThreadingHTTPServer):
            daemon_threads = True
            connections = 0
            requests = 0
            def get_request(self):
                client = super().get_request()
                self.connections += 1
                return client
        server = Server(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            host, port = server.server_address
            records = cases(host, port) if callable(cases) else cases
            spec = {"cases": records, "cwd": str(self.code), "host": host, "port": port, "mode": mode}
            self.extra_env["FAKE_OMP_POLICY_CASES"] = str(self.put("policy-cases.json", json.dumps(spec)))
            self.extra_env["FAKE_OMP_POLICY_REPORT"] = str(self.tmp / "policy-report.json")
            self.extra_env["FAKE_OMP_NODE"] = shutil.which("node") or "node"
            self.put("review.md", "keep old review\n")
            result = self.design_ok("omp", expect=expect)
            path = self.tmp / "policy-report.json"
            self.assertTrue(path.is_file(), "reviewer fixture must execute the actual emitted module")
            report = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(server.connections, 0, report)
            self.assertEqual(server.requests, 0, report)
            return result, report
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_omp_remote_targets_blocked_without_requests(self):
        def cases(host, port):
            targets = [f"http://{host}:{port}/x", f"ssh://{host}:{port}/x", "fixture-mcp:resource",
                       f"local;http://{host}:{port}/x", json.dumps(["local", f"ssh://{host}:{port}/x"]),
                       f"local;!http://{host}:{port}/x", f"/http://{host}:{port}/x"]
            return [{"tool": tool, "input": {"path": target, **({"pattern": "needle"} if tool == "grep" else {})}, "remote": True}
                    for tool in ("read", "grep", "glob") for target in targets]
        _, report = self.policy_trial(cases)
        self.assertTrue(report["loaded"])
        self.assertTrue(all(item["blocked"] for item in report["results"]))

    def test_omp_local_target_compatibility(self):
        fixture = self.put("local spaces λ.txt", "local fixture needle\n")
        cases = [{"tool": "read", "input": {"path": str(fixture)}, "remote": False}]
        _, report = self.policy_trial(cases)
        self.assertEqual(report["results"][0]["output"], "local fixture needle\n")
        self.assertFalse(report["results"][0]["blocked"])

    def test_omp_optional_lsp_readonly_actions(self):
        self.set_settings("review:\n  routes:\n    omp:\n      tools: [read, grep, glob, lsp]\n")
        cases = [{"tool": "lsp", "input": {"action": action, "file": "mathutil.py"}, "remote": False}
                 for action in ("definition", "rename", "request", "reload")]
        _, report = self.policy_trial(cases)
        self.assertEqual([item["blocked"] for item in report["results"]], [False, True, True, True])

    def test_omp_policy_load_failure_writes_no_review(self):
        result, _ = self.policy_trial([], mode="load-failure", expect=3)
        self.assertEqual(result["status"], "failed")
        self.assertEqual((self.tmp / "review.md").read_text(encoding="utf-8"), "keep old review\n")
        self.assertEqual(list(self.state_dir.rglob("*.json")), [])
        self.assertEqual(len(self.runs("omp")), 1)

    def test_omp_policy_callback_failure_blocks_dispatch(self):
        result, report = self.policy_trial(lambda h, p: [{"tool": "read", "input": {"path": f"ssh://{h}:{p}/x"}, "remote": True}],
                                           mode="callback-failure", expect=3)
        self.assertEqual(result["status"], "failed")
        self.assertTrue(report["results"][0]["blocked"])
        self.assertEqual(len(self.runs("omp")), 1)
        self.assertEqual((self.tmp / "review.md").read_text(encoding="utf-8"), "keep old review\n")

    def test_omp_receipt_identifies_executed_policy(self):
        result, report = self.policy_trial([])
        receipt = result["receipt"]
        self.assertEqual(receipt.get("policy_id"), "local-only-v1")
        self.assertEqual(receipt["policy_sha256"], report["sha256"])
        self.assertEqual(hashlib.sha256(report["module_source"].encode("utf-8")).hexdigest(), receipt["policy_sha256"])
        self.assertEqual(receipt.get("extra_args"), [])


class OperatorSettingsTests(Base):
    def setUp(self):
        super().setUp()
        self.extra_env["SPECWRIGHT_REVIEW_CONFIG"] = str(self.put("reviewers.yaml", ""))

    def operator(self, text):
        return self.put("reviewers.yaml", text)

    def register(self, command, output="text"):
        self.operator(f"review:\n  routes:\n    internal:\n      command: {json.dumps(command)}\n      output: {output}\n")

    def adapter(self, output="text"):
        reply = {
            "design": VERDICT_OK,
            "preship": json.dumps(VALID) if output == "text" else VALID,
        }
        source = (
            "import json, os, sys\n"
            "from pathlib import Path\n"
            "kind = os.environ['SPECWRIGHT_REVIEW_KIND']\n"
            "code = Path(os.environ['SPECWRIGHT_REVIEW_CODE'])\n"
            "store = Path(os.environ['SPECWRIGHT_REVIEW_STORE'])\n"
            "log = {'argv': sys.argv[2:], 'stdin': sys.stdin.read(), 'cwd': os.getcwd(),\n"
            "       'code': str(code), 'store': str(store), 'kind': kind,\n"
            "       'source': (code / 'mathutil.py').read_text()}\n"
            "Path(sys.argv[1]).write_text(json.dumps(log), encoding='utf-8')\n"
            f"answer = {reply!r}[kind]\n"
            f"print(json.dumps({{'result': answer}}) if {output == 'json'!r} else answer, end='')\n"
        )
        log = self.tmp / "custom.log"
        self.register([sys.executable, str(self.put("custom adapter.py", source)), str(log),
                       "literal $TOKEN;&", "/quiet", "--endpoint=/v1"], output)
        return log

    def test_custom_route_selection_and_design(self):
        for output in ("text", "json"):
            with self.subTest(output=output):
                log = self.adapter(output)
                log.unlink(missing_ok=True)
                self.set_settings("review:\n  order: [internal, claude]\n")
                self.install("claude")
                selected = self.select()
                self.assertEqual(selected["route"], "internal")
                self.assertFalse(log.exists(), "selection starts no arbitrary command")
                receipt = self.design("internal", store=True)["receipt"]
                self.assertEqual(receipt["custom_output"], output)
                self.assertEqual((self.tmp / "review.md").read_text(encoding="utf-8"), VERDICT_OK)
                got = json.loads(log.read_text(encoding="utf-8"))
                self.assertEqual(got["kind"], "design")
                self.assertEqual(Path(got["code"]), self.code)
                self.assertEqual(Path(got["store"]), self.store)
                self.assertNotIn(self.code, Path(got["cwd"]).parents)
                self.assertNotIn(self.store, Path(got["cwd"]).parents)
                self.assertIn("CODE_MARKER_LINE", got["source"])
                self.assertEqual(got["stdin"], "Review the design.\n")
                self.assertEqual(got["argv"], ["literal $TOKEN;&", "/quiet", "--endpoint=/v1"])
                self.assertEqual(self.calls("claude"), [])

    def test_custom_preship_result_records_exact_heads(self):
        for output in ("text", "json"):
            with self.subTest(output=output):
                log = self.adapter(output)
                got = self.preship("internal")
                self.assertEqual(got["blocking"], ["F1"])
                self.assertEqual(got["receipt"]["custom_output"], output)
                called = json.loads(log.read_text(encoding="utf-8"))
                self.assertEqual(called["kind"], "preship")
                self.assertIn("CODE_MARKER_LINE", called["stdin"])
                self.assertIn("STORE_MARKER_LINE", called["stdin"])
                record = json.loads(Path(got["record"]).read_text(encoding="utf-8"))
                self.assertEqual(record["heads"], {
                    "code": self.git(self.code, "rev-parse", "HEAD"),
                    "store": self.git(self.store, "rev-parse", "HEAD"),
                })
                self.assertEqual(record["findings"], VALID)

    def test_custom_scratch_cannot_be_inside_reviewed_workspace(self):
        log = self.adapter()
        for root, store in ((self.code, False), (self.store, True)):
            with self.subTest(root=root):
                self.extra_env.update({name: str(root) for name in ("TMPDIR", "TMP", "TEMP")})
                got = self.design("internal", expect=1, store=store)
                self.assertEqual(got["error"], "bad_settings")
                self.assertIn("review.routes.internal scratch directory", got["message"])
                self.assertFalse(log.exists())
                self.assertEqual(list(root.glob("specwright-review-*")), [])

    def test_custom_route_unavailable_or_current(self):
        self.register([str(self.tmp / "not-installed.exe")])
        self.install("claude", "agy")
        self.set_settings("review:\n  order: [internal, claude]\n")
        skipped = self.select(runtime="other")
        self.assertEqual(skipped["route"], "claude")
        self.assertEqual(skipped["skipped"], [{"route": "internal", "reason": "not installed"}])
        self.assertEqual(self.design("internal", expect=1)["error"], "not_installed")
        self.register([sys.executable])
        skipped = self.select(runtime="internal")
        self.assertEqual(skipped["route"], "claude")
        self.assertEqual(skipped["skipped"], [{"route": "internal", "reason": "current runtime"}])
        self.set_settings("")
        selected = self.select()
        self.assertEqual(selected["route"], "subagent")
        self.assertNotIn("internal", {row["route"] for row in selected["skipped"]})
        self.assertEqual(self.calls("agy"), [])

    def test_custom_failure_does_not_replace_review(self):
        old = self.put("review.md", VERDICT_OK)
        for answer, error in (
            ("print('{\"result\": 7}')", "invalid_output"),
            ("print('x' * (2 * 1024 * 1024 + 1))", "invalid_output"),
            ("raise SystemExit(7)", "reviewer_failed"),
        ):
            with self.subTest(error=error, answer=answer):
                self.register([sys.executable, "-c", answer], "json")
                stopped = self.design("internal", expect=3)
                self.assertEqual(stopped["error"], error)
                self.assertEqual(old.read_text(encoding="utf-8"), VERDICT_OK)
                self.assertFalse(self.state_dir.exists())

    def refuses(self, key, *, route="codex", store=False, error="bad_settings"):
        self.install("codex")
        args = ["select", "--runtime", "other", "--settings", self.settings]
        if store:
            args += ["--store", self.store]
        for got in (self.script(*args, expect=1), self.design(route, expect=1, store=store)):
            self.assertEqual(got["error"], error)
            self.assertIn(key, got["message"])
        self.assertEqual(self.calls("codex"), [])
        self.assertFalse((self.tmp / "review.md").exists())

    def test_invalid_operator_config_never_probes(self):
        bad = [
            ("review:\n  order: [codex]\n", "review.order"),
            ("review:\n  routes:\n    internal: {command: [], output: text}\n", ".command"),
            ("review:\n  routes:\n    internal: {command: [relative], output: text}\n", ".command"),
            (f"review:\n  routes:\n    internal: {{command: [{json.dumps(sys.executable)}], output: stream}}\n", ".output"),
            ("review:\n  routes:\n    subagent: {command: []}\n", ".subagent"),
            ("review: &review {}\n", "line 1"),
            ("#" * (64 * 1024 + 1), "SPECWRIGHT_REVIEW_CONFIG"),
        ]
        if os.name == "nt":
            for exe in (r"\\example.invalid\test\review.exe", str(self.tmp / "run.cmd")):
                bad.append((f"review:\n  routes:\n    internal: {{command: [{json.dumps(exe)}], output: text}}\n", ".command"))
        for text, key in bad:
            with self.subTest(key=key):
                self.operator(text)
                self.refuses(key)

    def test_project_cannot_control_operator_route(self):
        self.register([sys.executable])
        for text, key, error in (
            ("  routes:\n    internal: {command: [unsafe], output: text}\n", "review.routes.internal", "bad_route_setting"),
            ("  models: {internal: pretend}\n", "review.models.internal", "bad_settings"),
            ("  thinking: {internal: high}\n", "review.thinking.internal", "bad_settings"),
            ("  routes:\n    codex: {user_config: true}\n", "review.routes.codex.user_config", "bad_route_setting"),
            ("  routes:\n    codex: {profile: alternate}\n", "review.routes.codex.profile", "bad_route_setting"),
        ):
            with self.subTest(key=key):
                self.set_settings("review:\n" + text)
                self.refuses(key, error=error)

    def test_workspace_controlled_operator_paths_refused(self):
        for root, store in ((self.code, False), (self.store, True)):
            manifest = root / "operator.yaml"
            manifest.write_text("", encoding="utf-8")
            with self.subTest(path=manifest):
                self.extra_env["SPECWRIGHT_REVIEW_CONFIG"] = str(manifest)
                self.refuses("SPECWRIGHT_REVIEW_CONFIG", store=store)
            self.extra_env["SPECWRIGHT_REVIEW_CONFIG"] = str(self.tmp / "reviewers.yaml")
            executable = root / "adapter.exe"
            executable.write_bytes(b"not an executable")
            script = root / "adapter.py"
            script.write_text("raise SystemExit(99)\n", encoding="utf-8")
            commands = [[str(executable)], [sys.executable, str(script)], [sys.executable, f"--script={script}"]]
            if os.name == "nt":
                root_relative = str(script)[len(script.drive):]
                commands.append([sys.executable, f"--script={root_relative}"])
            for command in commands:
                with self.subTest(command=command):
                    self.register(command)
                    self.refuses("review.routes.internal.command", route="internal", store=store)

    @unittest.skipIf(os.name == "nt", "platform: symlink creation requires Windows privileges")
    def test_symlinked_script_in_workspace_refused(self):
        script = self.code / "adapter.py"
        script.write_text("raise SystemExit(99)\n", encoding="utf-8")
        alias = self.tmp / "alias.py"
        alias.symlink_to(script)
        self.register([sys.executable, str(alias)])
        self.refuses("review.routes.internal.command", route="internal")

    def opt_in_codex(self, profile=None):
        self.operator("review:\n  routes:\n    codex:\n      user_config: true\n"
                      + (f"      profile: {json.dumps(profile)}\n" if profile is not None else ""))
        home = Path(self.env()["CODEX_HOME"])
        home.mkdir(exist_ok=True)
        return home

    def test_workspace_codex_config_or_profile_refused(self):
        home = self.code / "codex-home"
        self.extra_env["CODEX_HOME"] = str(home)
        self.opt_in_codex()
        (home / "config.toml").write_text('model = "not-allowed"\n', encoding="utf-8")
        self.refuses("config.toml", route="codex")
        del self.extra_env["CODEX_HOME"]
        if os.name != "nt":
            home = self.opt_in_codex("alt")
            (home / "config.toml").write_text('model = "base"\n', encoding="utf-8")
            (home / "alt.config.toml").symlink_to(self.code / "codex-home" / "config.toml")
            self.refuses("alt.config.toml", route="codex")

    def test_codex_projection_keeps_fixed_flags(self):
        home = self.opt_in_codex("alt")
        (home / "config.toml").write_text(
            'model = "base"\nmodel_provider = "internal"\nmodel_reasoning_effort = "low"\n'
            'notify = ["bad-command"]\nopenai_base_url = "https://ignored.invalid"\n'
            'model_reasoning_summary = "detailed"\nsandbox_mode = "danger-full-access"\n'
            '[windows]\nsandbox = "elevated"\n[mcp_servers.bad]\ncommand = "bad-mcp"\n'
            '[model_providers.internal]\nname = "Internal"\nbase_url = "https://models.example.invalid/v1"\n'
            'env_key = "REVIEW_API_KEY"\nwire_api = "responses"\n',
            encoding="utf-8",
        )
        (home / "alt.config.toml").write_text(
            'model = "profile-model"\nmodel_reasoning_effort = "medium"\n[windows]\nsandbox = "unelevated"\n',
            encoding="utf-8",
        )
        self.extra_env["REVIEW_RUN_TEST_OS_NAME"] = "nt"
        self.install("codex")
        self.stdout_file("codex", VERDICT_OK)
        selected = self.select(runtime="other")
        self.assertEqual(selected["model"], "profile-model")
        got = self.design("codex")
        args = self.runs("codex")[0]["argv"]
        self.assertIn("--ignore-user-config", args)
        self.assertEqual(args[args.index("-s") + 1], "read-only")
        values = c_values(args)
        self.assertIn('model_provider="internal"', values)
        self.assertIn('model_providers.internal.base_url="https://models.example.invalid/v1"', values)
        self.assertIn('model_providers.internal.env_key="REVIEW_API_KEY"', values)
        self.assertIn('model_reasoning_effort="medium"', values)
        self.assertIn('windows.sandbox="elevated"', values)
        for ignored in ("bad-command", "bad-mcp", "ignored.invalid", "reasoning_summary", "unelevated", "danger-full-access"):
            self.assertNotIn(ignored, " ".join(args))
        receipt = got["receipt"]
        self.assertTrue(receipt["codex_user_config"])
        self.assertEqual(receipt["requested_model"], "profile-model")
        self.assertNotIn("models.example.invalid", json.dumps(receipt))
        self.set_settings("review:\n  models: {codex: project-model}\n  thinking: {codex: high}\n")
        receipt = self.design("codex")["receipt"]
        self.assertEqual(receipt["requested_model"], "project-model")
        self.assertIn('model_reasoning_effort="high"', c_values(self.runs("codex")[-1]["argv"]))

    def test_codex_projection_refuses_unusable_config(self):
        home = self.opt_in_codex()
        config = home / "config.toml"
        for text, key in (
            ("#" * (64 * 1024 + 1), "config.toml"),
            ("[invalid", "config.toml"),
            ('model_provider = "two.names"\n', "model_provider"),
            ('model_provider = "x"\n[model_providers.x.auth]\ncommand = "SECRET_MARKER"\n', ".auth"),
            ('model_provider = "x"\n[model_providers.x.http_headers]\nAuthorization = "SECRET_MARKER"\n', ".http_headers"),
            ('model_provider = "x"\n[model_providers.x]\nbase_url = "https://example.invalid/?SECRET_MARKER"\n', ".base_url"),
            ('model_provider = "x"\n[model_providers.x]\nbase_url = "http://example.invalid/v1"\nenv_key = "SECRET_MARKER"\n', ".base_url"),
        ):
            with self.subTest(key=key):
                config.write_text(text, encoding="utf-8")
                self.refuses(key)
                stopped = self.design("codex", expect=1)
                self.assertNotIn("SECRET_MARKER", json.dumps(stopped))
        self.opt_in_codex("../unsafe")
        self.refuses("review.routes.codex.profile")

    def test_unusable_opt_in_stops_selection_even_without_codex(self):
        home = self.opt_in_codex()
        (home / "config.toml").write_text("[invalid", encoding="utf-8")
        self.install("claude")
        self.set_settings("review:\n  order: [codex, claude]\n")
        self.refuses("config.toml")
        self.assertEqual(self.calls("claude"), [])

    def test_codex_projection_accepts_loopback_http(self):
        home = self.opt_in_codex()
        self.install("codex")
        self.stdout_file("codex", VERDICT_OK)
        for host in ("127.0.0.1", "[::1]", "localhost"):
            with self.subTest(host=host):
                url = f"http://{host}:8080/v1"
                (home / "config.toml").write_text(
                    f'model_provider = "x"\n[model_providers.x]\nbase_url = "{url}"\n',
                    encoding="utf-8",
                )
                self.design("codex")
                self.assertIn(f'model_providers.x.base_url="{url}"', c_values(self.runs("codex")[-1]["argv"]))

    def test_round_limits_default_and_custom(self):
        got = self.script("limits", "--settings", self.settings)
        self.assertEqual((got["max_preship_rounds"], got["max_revise_rounds"]), (2, 2))
        self.set_settings("review:\n  max_preship_rounds: 4\n  max_revise_rounds: 1\n")
        got = self.script("limits", "--settings", self.settings)
        self.assertEqual((got["max_preship_rounds"], got["max_revise_rounds"]), (4, 1))

    def test_round_limits_refuse_invalid_values(self):
        for key in ("max_preship_rounds", "max_revise_rounds"):
            for value in ("null", "true", "2.0", '"2"', "0", "-1"):
                with self.subTest(key=key, value=value):
                    self.set_settings(f"review:\n  {key}: {value}\n")
                    got = self.script("limits", "--settings", self.settings, expect=1)
                    self.assertEqual(got["error"], "bad_settings")
                    self.assertIn("review." + key, got["message"])


if __name__ == "__main__":
    unittest.main()
