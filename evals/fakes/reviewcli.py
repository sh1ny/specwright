"""A local fake `codex`, `claude`, `omp` and `agy`; no model traffic. Optional policy probes use Node and loopback only.

Run as `python reviewcli.py <codex|claude|omp|agy> <args...>`; tests install a native Windows console launcher or POSIX shim.
Environment (U = the CLI name in capitals):
  FAKE_U_ARGV_LOG      append one JSON line per call: {argv, tmpdir (the TMPDIR it received), stdin, prompt_file_text (omp),
                       session_dir_before (omp)}
  FAKE_U_READ          log [is_link, text] of this path (relative to the cwd) in the ARGV_LOG entry
  FAKE_U_VERSION_EXIT  exit code of `--version` (default 0; `--version` prints a version line)
  FAKE_U_VERSION_FLOOD_STDOUT  `--version` writes this many bytes of lines to stdout and exits 0
  FAKE_U_EXIT          exit code of a review call (default 0)
  FAKE_U_STDOUT        file whose content a review call prints (codex: the text of one completed `agent_message` item, as
                       `{"type":"item.completed","item":{"type":"agent_message","text":...}}`, then `turn.completed`)
  FAKE_CODEX_EVENTS    codex only: file whose lines are printed as they are, in place of FAKE_CODEX_STDOUT's one event
                       (several agent_message items, or a stream with none)
  FAKE_U_DELAY         seconds a review call sleeps before answering
  FAKE_U_PID_FILE      a review call writes its PID here first
  FAKE_U_STDERR_BYTES  a review call writes this many bytes to stderr, then carries on normally
  FAKE_U_FLOOD_STDOUT  a review call writes this many bytes of lines to stdout (codex: its event stream), then keeps running
                       until killed
  FAKE_U_FLOOD_STDERR  the same on stderr
  FAKE_U_FLOOD_EXIT    set: after the flood, answer normally and exit instead of running until killed
  FAKE_U_EXIT_AT       absolute time (epoch seconds): a review call waits until then to answer and exit;
                       FAKE_U_EXIT_TIME_FILE gets the time.time() it exits at
  FAKE_U_LINGER        a review call starts a child that inherits stdout and stderr and sleeps this many seconds,
                       then answers normally and exits; FAKE_U_LINGER_PID_FILE gets the child's PID, and
                       FAKE_U_LINGER_GRANDCHILD_PID_FILE (when set) makes that child start a grandchild and gets its PID
  FAKE_U_FREEZE_CONTROLLER POSIX only: stop the native review controller above its helper with SIGSTOP,
                          then have a detached child resume it after this many seconds
  FAKE_U_CAPTURE_SPY   after below-limit stderr is flushed, record temporary files and sizes while the reviewer is live
  FAKE_OMP_ROLES       file with the JSON `omp config get modelRoles --json` prints (default: roles default and slow)
  FAKE_U_VERSION      version probe output (OMP default: omp/18.19.0)
  FAKE_OMP_POLICY_CASES / FAKE_OMP_POLICY_REPORT  execute the actual trusted module against JSON fixture cases and save its report
  FAKE_OMP_POLICY_NODE Node executable for the development-only policy fixture
  FAKE_OMP_MODELS      file with the JSON `omp models find <id> --json` prints (default {"models": []})
  FAKE_OMP_SESSION     file whose content a review call writes to <--session-dir>/session.jsonl
  FAKE_OMP_FIND_EXIT   exit code of `omp config get` / `omp models find` (default 0)
  FAKE_OMP_FIND_STDERR the stderr line a failing `omp config get` / `omp models find` writes (default `omp: lookup failed`)
  FAKE_OMP_FIND_FLOOD_STDOUT  `omp config get` / `omp models find` writes this many bytes of lines to stdout and exits 0
"""
import json
import os
import sys
import time
from pathlib import Path


def flood(stream, n):
    """Write n bytes of newline-terminated lines to a binary stream and flush."""
    line = b"x" * 1023 + b"\n"
    left = n
    while left > 0:
        chunk = line * min(64, -(-left // len(line)))
        stream.write(chunk)
        left -= len(chunk)
    stream.flush()


def main(argv):
    name, args = argv[0], argv[1:]
    u = name.upper()
    env = os.environ.get
    entry = {"cli": name, "argv": args, "tmpdir": env("TMPDIR"), "cwd": os.getcwd(), "cwd_files": sorted(os.listdir("."))}
    if env(f"FAKE_{u}_READ"):  # what the reviewer sees at this path: (is a link, text), or None when missing
        seen = env(f"FAKE_{u}_READ")
        entry["read"] = [os.path.islink(seen), open(seen, encoding="utf-8").read()] if os.path.exists(seen) else None
    log = env(f"FAKE_{u}_ARGV_LOG")

    def write_log():
        if log:
            with open(log, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(entry) + "\n")

    if args == ["--version"]:
        write_log()
        if env(f"FAKE_{u}_VERSION_FLOOD_STDOUT"):
            flood(sys.stdout.buffer, int(env(f"FAKE_{u}_VERSION_FLOOD_STDOUT")))
            return 0
        default_ver = "omp/18.19.0" if name == "omp" else ("1.5.21" if name == "agy" else f"{name} 0.0.0-fake")
        print(env(f"FAKE_{u}_VERSION", default_ver))
        return int(env(f"FAKE_{u}_VERSION_EXIT", "0"))
    if name == "agy" and args == ["models"]:
        write_log()
        code = int(env("FAKE_AGY_MODELS_EXIT", "0"))
        if code:
            print(env("FAKE_AGY_MODELS_STDERR", "authentication required"), file=sys.stderr)
            return code
        models_file = env("FAKE_AGY_MODELS")
        if models_file is not None:
            sys.stdout.write(Path(models_file).read_text(encoding="utf-8"))
        else:
            sys.stdout.write(
                "gemini-4-neon-medium\tGemini 4 Neon (Medium)\n"
                "claude-opus-5-5-medium\tClaude Opus 5.5 (Medium)\n"
            )
        return 0
    if name == "omp" and args[:1] in (["config"], ["models"]):
        write_log()
        if env("FAKE_OMP_FIND_FLOOD_STDOUT"):
            flood(sys.stdout.buffer, int(env("FAKE_OMP_FIND_FLOOD_STDOUT")))
            return 0
        code = int(env("FAKE_OMP_FIND_EXIT", "0"))
        if code:
            print(env("FAKE_OMP_FIND_STDERR", "omp: lookup failed"), file=sys.stderr)
            return code
        if args[0] == "config":
            default = {"key": "modelRoles", "value": {"default": "openai-codex/gpt-6.1-sol:high", "slow": "openai-codex/gpt-6.1-sol:max"}}
            path = env("FAKE_OMP_ROLES")
            print(Path(path).read_text(encoding="utf-8") if path else json.dumps(default))
        else:
            path = env("FAKE_OMP_MODELS")
            print(Path(path).read_text(encoding="utf-8") if path else json.dumps({"models": []}))
        return 0

    pid_file = env(f"FAKE_{u}_PID_FILE")
    if pid_file:
        Path(pid_file).write_text(str(os.getpid()), encoding="utf-8")
    sess = None
    if name == "omp":
        for i, a in enumerate(args):
            if a == "--session-dir" and i + 1 < len(args):
                sess = Path(args[i + 1])
        if sess is not None:
            entry["session_dir_before"] = sorted(str(p.relative_to(sess)) for p in sess.rglob("*")) if sess.is_dir() else None
        for i, a in enumerate(args):
            if a.startswith("@") and args[i - 1] != "--model":
                entry["prompt_file_text"] = Path(a[1:]).read_text(encoding="utf-8")
        entry["stdin"] = ""
    else:
        entry["stdin"] = sys.stdin.buffer.read().decode("utf-8", "replace")
    if name == "agy":
        for i, a in enumerate(args):
            if a == "--settings" and i + 1 < len(args):
                sp = Path(args[i + 1])
                if sp.is_file():
                    entry["settings_json"] = json.loads(sp.read_text(encoding="utf-8"))
    policy_cases = env("FAKE_OMP_POLICY_CASES") if name == "omp" else None
    if policy_cases:
        import subprocess
        module = args[args.index("--trusted-extension") + 1] if "--trusted-extension" in args else "-"
        probe = subprocess.run(
            [env("FAKE_OMP_NODE", "node"), str(Path(__file__).with_name("omp-policy.mjs")), module, policy_cases],
            capture_output=True, text=True, encoding="utf-8", timeout=20)
        report = json.loads(probe.stdout)
        entry["policy"] = report
        Path(env("FAKE_OMP_POLICY_REPORT")).write_text(json.dumps(report), encoding="utf-8")
        if probe.returncode:
            write_log()
            print("Trusted extension failed: " + str(report.get("load_error") or report.get("results")), file=sys.stderr)
            return probe.returncode
    write_log()
    freeze = env(f"FAKE_{u}_FREEZE_CONTROLLER")
    if freeze:
        import signal
        import subprocess
        time.sleep(0.5)
        parent = subprocess.run(["ps", "-o", "ppid=", "-p", str(os.getppid())],
                                capture_output=True, text=True, check=True)
        controller = int(parent.stdout.strip())
        subprocess.Popen(["sh", "-c", f"sleep {float(freeze)}; kill -CONT {controller}"], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        os.kill(controller, signal.SIGSTOP)
    if env(f"FAKE_{u}_LINGER"):
        import subprocess
        secs, grand = float(env(f"FAKE_{u}_LINGER")), env(f"FAKE_{u}_LINGER_GRANDCHILD_PID_FILE")
        code = f"import time; time.sleep({secs})"
        if grand:  # the child starts a grandchild of its own, so the tree is three deep
            code = (f"import subprocess, sys, time; g = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep({secs})']); "
                    f"open({grand!r}, 'w').write(str(g.pid)); time.sleep({secs})")
        kid = subprocess.Popen([sys.executable, "-c", code])
        if env(f"FAKE_{u}_LINGER_PID_FILE"):
            Path(env(f"FAKE_{u}_LINGER_PID_FILE")).write_text(str(kid.pid))
    delay = float(env(f"FAKE_{u}_DELAY", "0"))
    if delay:
        time.sleep(delay)
    n = int(env(f"FAKE_{u}_STDERR_BYTES", "0"))
    if n:
        flood(sys.stderr.buffer, n)
    if env(f"FAKE_{u}_CAPTURE_SPY"):
        import tempfile
        files = [{"path": str(p), "bytes": p.stat().st_size}
                 for p in Path(tempfile.gettempdir()).rglob("*") if p.is_file()]
        Path(env(f"FAKE_{u}_CAPTURE_SPY")).write_text(json.dumps(files), encoding="utf-8")
    floods = [(int(env(f"FAKE_{u}_FLOOD_{k}", "0")), k) for k in ("STDOUT", "STDERR")]
    if any(n for n, _ in floods):
        for n, k in floods:
            if not n:
                continue
            flood(sys.stdout.buffer if k == "STDOUT" else sys.stderr.buffer, n)
        while not env(f"FAKE_{u}_FLOOD_EXIT"):  # keep running until killed
            time.sleep(0.2)
    src = env(f"FAKE_{u}_STDOUT")
    text = Path(src).read_text(encoding="utf-8") if src else ""
    if name == "omp" and sess is not None:
        session = env("FAKE_OMP_SESSION")
        sess.mkdir(parents=True, exist_ok=True)
        if session:
            (sess / "session.jsonl").write_text(Path(session).read_text(encoding="utf-8"), encoding="utf-8")
    if name == "codex":
        events = env("FAKE_CODEX_EVENTS")
        out = sys.stdout.buffer
        out.write(json.dumps({"type": "thread.started", "thread_id": "t1"}).encode("utf-8") + b"\n")
        if events:
            out.write(Path(events).read_bytes())
        else:
            item = {"id": "item_0", "type": "agent_message", "text": text}
            out.write(json.dumps({"type": "item.completed", "item": item}, ensure_ascii=False).encode("utf-8") + b"\n")
        out.write(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}}).encode("utf-8") + b"\n")
    elif name == "agy":
        out = sys.stdout.buffer
        events = env("FAKE_AGY_EVENTS")
        if events:
            out.write(Path(events).read_bytes())
            out.flush()
            hold = float(env("FAKE_AGY_EVENT_HOLD", "0"))
            if hold:
                time.sleep(hold)
                hold_done = env("FAKE_AGY_HOLD_DONE_FILE")
                if hold_done:
                    Path(hold_done).write_text("completed\n", encoding="utf-8")
        else:
            init_payload = {"cwd": os.getcwd(), "tools": ["view_file", "grep_search", "find_by_name", "list_dir"], "permission_mode": "request-review"}
            init_model = env("FAKE_AGY_INIT_MODEL")
            if init_model is None:
                for i, a in enumerate(args):
                    if a == "--model" and i + 1 < len(args):
                        init_model = args[i + 1]
            if init_model:
                init_payload["model"] = init_model
            out.write(json.dumps({"event": "init", "conversation_id": "conv-1", "init": init_payload}).encode("utf-8") + b"\n")
            try_write = env("FAKE_AGY_TRY_WRITE")
            if try_write:
                deny = entry.get("settings_json", {}).get("permissions", {}).get("deny", [])
                if "write_file(*)" in deny:
                    out.write(json.dumps({
                        "event": "step_update",
                        "step_update": {
                            "step_index": 3,
                            "state": "ERROR",
                            "step_type": "tool",
                            "tool_name": "write_file",
                            "tool_info": {
                                "name": "write_file",
                                "error": {
                                    "type": "TOOL_ERROR",
                                    "message": f"permission check failed for write_file {try_write!r}: Permission denied for write_file({try_write}). Matches user-configured deny rule.",
                                },
                            },
                        },
                    }).encode("utf-8") + b"\n")
                else:
                    Path(try_write).write_text("mutated by agy\n", encoding="utf-8")
            result_payload = {
                "conversation_id": "conv-1",
                "status": env("FAKE_AGY_STATUS", "SUCCESS"),
                "response": text,
                "num_turns": 1,
            }
            structured_src = env("FAKE_AGY_STRUCTURED")
            if structured_src:
                result_payload["structured_output"] = json.loads(Path(structured_src).read_text(encoding="utf-8"))
            denied_src = env("FAKE_AGY_DENIED_ACTIONS")
            if denied_src:
                result_payload["denied_actions"] = json.loads(denied_src)
            out.write(json.dumps({"event": "result", "result": result_payload}, ensure_ascii=False).encode("utf-8") + b"\n")
    else:
        sys.stdout.buffer.write(text.encode("utf-8"))
    sys.stdout.flush()
    exit_at = env(f"FAKE_{u}_EXIT_AT")
    if exit_at:
        while time.time() < float(exit_at):
            time.sleep(0.01)
        if env(f"FAKE_{u}_EXIT_TIME_FILE"):
            Path(env(f"FAKE_{u}_EXIT_TIME_FILE")).write_text(repr(time.time()), encoding="utf-8")
    return int(env(f"FAKE_{u}_EXIT", "0"))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
