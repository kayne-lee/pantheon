"""Run one benchmark task once through Claude Code and record the result.

Each run copies the task folder into a fresh temporary directory, invokes
`claude -p --output-format stream-json --verbose --no-session-persistence`,
kills the entire process group on timeout, and copies the hidden test in only
after the agent finishes cleanly. API and rate-limit errors are recorded as
`status="error"` with `passed=None`, never as failed tasks.
"""
import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
from collections import Counter
from pathlib import Path

from guard import make_settings
from pantheon import split_tool

STRIPPED_ENV_PREFIXES = ("CLAUDE", "MCP_", "ANTHROPIC")


def clean_env(base_env=None, *, extra=None):
    """Return an environment with inherited Claude/MCP/Anthropic variables removed."""
    source = os.environ if base_env is None else base_env
    cleaned = {k: v for k, v in source.items() if not k.startswith(STRIPPED_ENV_PREFIXES)}
    if extra:
        cleaned.update(extra)
    return cleaned


def arm_config(arm, base_env=None):
    """Return (cli_args, env) for the 'clean' or 'full' benchmark arm."""
    if arm == "clean":
        return ["--setting-sources", "project", "--strict-mcp-config"], clean_env(base_env)
    if arm == "full":
        return [], clean_env(base_env, extra={"MCP_CONNECTION_NONBLOCKING": "0"})
    raise ValueError(f"Unknown arm {arm!r}; expected 'clean' or 'full'")


def parse_context(text):
    """Parse markdown output from `claude -p '/context'` into loaded items."""
    section = None
    mcp_tools = []
    mcp_servers = set()
    memory_files = []
    skills = []
    connecting = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith("### "):
            section = line[4:].strip().lower()
            continue
        if not line:
            continue

        lower = line.lower()
        if "connecting" in lower and ("mcp" in lower or "server" in lower or (section and "mcp" in section)):
            connecting.append(line)

        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2 or all(set(c) <= set("-: ") for c in cells):
            continue

        if section == "mcp tools":
            if cells[0].lower() == "tool":
                continue
            tool_name = cells[0]
            server_name = cells[1]
            mcp_tools.append(tool_name)
            if server_name:
                mcp_servers.add(server_name)
            if len(cells) >= 3 and "connecting" in cells[2].lower():
                connecting.append(server_name or tool_name)
        elif section == "memory files":
            if cells[0].lower() in ("type", "source", "file"):
                continue
            memory_files.append({"type": cells[0], "path": cells[1]})
        elif section == "skills":
            if cells[0].lower() == "skill":
                continue
            skills.append({"name": cells[0], "source": cells[1]})

    return {
        "mcp_tools": mcp_tools,
        "mcp_servers": sorted(mcp_servers),
        "memory_files": memory_files,
        "skills": skills,
        "connecting_servers": connecting,
    }


def inspect_context(arm, cwd=None, *, claude_cmd=None, extra_args=None, env=None, timeout=60.0):
    """Run `claude -p '/context'` for the given arm (free, no model call)."""
    arm_args, run_env = arm_config(arm, env)
    cmd = [
        *(claude_cmd or ["claude"]),
        "-p",
        "/context",
        "--no-session-persistence",
        *arm_args,
        *(extra_args or []),
    ]
    if cwd is None:
        with tempfile.TemporaryDirectory(prefix="pantheon-ctx-") as tmp:
            rc, stdout, stderr, timed_out = _run_in_group(cmd, cwd=tmp, env=run_env, timeout=timeout)
    else:
        rc, stdout, stderr, timed_out = _run_in_group(cmd, cwd=cwd, env=run_env, timeout=timeout)

    if timed_out:
        raise RuntimeError(f"/context timed out after {timeout}s for {arm} arm")
    if rc != 0:
        raise RuntimeError(f"/context failed for {arm} arm (exit {rc}): {stderr.strip()}")
    parsed = parse_context(stdout)
    parsed["arm"] = arm
    return parsed


def check_arms(*, claude_cmd=None, scan_items=None, extra_args=None, env=None, timeout=60.0):
    """Verify clean/full isolation via free `/context` calls before any paid run."""
    clean_ctx = inspect_context("clean", claude_cmd=claude_cmd, extra_args=extra_args, env=env, timeout=timeout)
    full_ctx = inspect_context("full", claude_cmd=claude_cmd, extra_args=extra_args, env=env, timeout=timeout)

    errors = []
    leaked_skills = [s["name"] for s in clean_ctx["skills"] if s["source"].lower() != "built-in"]
    if leaked_skills:
        errors.append(f"clean arm loaded user/plugin skills: {', '.join(leaked_skills)}")
    if clean_ctx["mcp_servers"] or clean_ctx["mcp_tools"]:
        leaked = clean_ctx["mcp_servers"] or clean_ctx["mcp_tools"]
        errors.append(f"clean arm loaded MCP items: {', '.join(leaked)}")
    leaked_files = [f["path"] for f in clean_ctx["memory_files"] if f["type"].lower() != "project"]
    if leaked_files:
        errors.append(f"clean arm loaded user instruction files: {', '.join(leaked_files)}")
    if full_ctx["connecting_servers"]:
        errors.append(f"full arm still has connecting MCP servers: {', '.join(full_ctx['connecting_servers'])}")

    not_loaded = []
    if scan_items:
        full_skills = {s["name"] for s in full_ctx["skills"]}
        full_servers = set(full_ctx["mcp_servers"])
        full_files = {f"{Path(f['path']).name} ({f['type']})" for f in full_ctx["memory_files"]}
        full_file_names = {Path(f["path"]).name for f in full_ctx["memory_files"]}
        for item in scan_items:
            kind, name = item.get("kind"), item.get("name")
            if kind == "skill" and name not in full_skills:
                not_loaded.append({"kind": kind, "name": name})
            elif kind == "mcp" and name not in full_servers:
                not_loaded.append({"kind": kind, "name": name})
            elif kind == "file" and name not in full_files and name.split(" (", 1)[0] not in full_file_names:
                not_loaded.append({"kind": kind, "name": name})

    return {
        "ok": not errors,
        "errors": errors,
        "clean": clean_ctx,
        "full": full_ctx,
        "not_loaded": not_loaded,
    }


def _kill_process_group(pid, sig):
    try:
        os.killpg(pid, sig)
    except (ProcessLookupError, PermissionError):
        pass


def _run_in_group(cmd, cwd, env, timeout, shell=False):
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        stdin=subprocess.DEVNULL,
        text=True,
        start_new_session=True,
        shell=shell,
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
        return proc.returncode, stdout, stderr, False
    except subprocess.TimeoutExpired:
        _kill_process_group(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=1.0)
        except subprocess.TimeoutExpired:
            _kill_process_group(proc.pid, signal.SIGKILL)
        stdout, stderr = proc.communicate()
        return None, stdout, stderr, True
    finally:
        # Reap any background child process that outlived the main process.
        _kill_process_group(proc.pid, signal.SIGKILL)


def _usage_to_tokens(usage):
    usage = usage or {}
    inp = usage.get("input_tokens") or 0
    out = usage.get("output_tokens") or 0
    cc = usage.get("cache_creation_input_tokens") or 0
    cr = usage.get("cache_read_input_tokens") or 0
    return {
        "input": inp,
        "output": out,
        "cache_creation": cc,
        "cache_read": cr,
        "total": inp + out + cc + cr,
    }


def parse_stream(stdout):
    """Parse newline-delimited stream-json output from `claude -p --verbose`."""
    tool_counts = Counter()
    seen_tool_ids = set()
    skills = set()
    servers = set()
    assistant_usage = {}
    assistant_turns = 0
    model = None
    session_id = None
    result_event = None
    rate_limit_error = None
    five_hour_utilization = None

    for line in stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue

        etype = event.get("type")
        if etype == "system" and event.get("subtype") == "init":
            session_id = event.get("session_id") or session_id
            if event.get("model"):
                model = event["model"]
        elif etype == "rate_limit_event":
            info = event.get("rate_limit_info") or {}
            windows = info.get("unifiedWindows") or {}
            five_h = windows.get("five_hour") or {}
            if isinstance(five_h.get("utilization"), (int, float)):
                five_hour_utilization = float(five_h["utilization"])
            if info.get("status") == "rejected":
                kind = info.get("rateLimitType") or "unknown"
                rate_limit_error = f"rate_limit ({kind})"
        elif etype == "assistant":
            msg = event.get("message") or {}
            if not isinstance(msg, dict):
                continue
            msg_model = msg.get("model")
            if msg_model == "<synthetic>":
                continue
            if msg_model and model is None:
                model = msg_model
            msg_id = msg.get("id")
            if msg_id:
                if msg_id not in assistant_usage:
                    assistant_turns += 1
                assistant_usage[msg_id] = msg.get("usage") or {}
            else:
                assistant_turns += 1

            content = msg.get("content")
            if isinstance(content, list):
                for block in content:
                    if not isinstance(block, dict) or block.get("type") != "tool_use":
                        continue
                    bid = block.get("id")
                    if bid:
                        if bid in seen_tool_ids:
                            continue
                        seen_tool_ids.add(bid)
                    name = block.get("name") or ""
                    if not name:
                        continue
                    tool_counts[name] += 1
                    if name == "Skill":
                        skill = (block.get("input") or {}).get("skill")
                        if skill:
                            skills.add(skill)
                    else:
                        parts = split_tool(name)
                        if parts:
                            servers.add(parts[0])
        elif etype == "result":
            result_event = event
            session_id = event.get("session_id") or session_id

    if result_event and isinstance(result_event.get("usage"), dict):
        tokens = _usage_to_tokens(result_event["usage"])
    else:
        totals = {"input": 0, "output": 0, "cache_creation": 0, "cache_read": 0}
        for usage in assistant_usage.values():
            t = _usage_to_tokens(usage)
            for k in totals:
                totals[k] += t[k]
        totals["total"] = sum(totals.values())
        tokens = totals

    turns = (
        result_event["num_turns"]
        if result_event and result_event.get("num_turns") is not None
        else assistant_turns
    )
    cost_usd = result_event.get("total_cost_usd") if result_event else None

    return {
        "session_id": session_id,
        "model": model,
        "turns": turns,
        "tokens": tokens,
        "cost_usd": cost_usd,
        "tool_calls": sum(tool_counts.values()),
        "tool_counts": dict(tool_counts),
        "skills_called": sorted(skills),
        "servers_called": sorted(servers),
        "result_event": result_event,
        "rate_limit_error": rate_limit_error,
        "five_hour_utilization": five_hour_utilization,
    }


def _result_error_text(result_event, stderr, returncode):
    errors = result_event.get("errors")
    if isinstance(errors, list) and errors:
        return "; ".join(str(e) for e in errors)
    text = result_event.get("result")
    if isinstance(text, str) and text.strip():
        return text.strip()
    subtype = result_event.get("subtype")
    if subtype:
        return str(subtype)
    return stderr.strip() or f"claude exited with code {returncode}"


def run_task(
    prompt,
    workspace_dir,
    test_dir=None,
    grade_cmd=None,
    *,
    arm=None,
    guard=True,
    model="sonnet",
    effort="medium",
    timeout=300.0,
    grade_timeout=60.0,
    claude_cmd=None,
    extra_args=None,
    env=None,
):
    """Run one task in a temporary copy of `workspace_dir` and grade it."""
    if arm is not None:
        arm_args, run_env = arm_config(arm, env)
    else:
        arm_args = []
        if env is None:
            run_env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
        else:
            run_env = dict(env)

    with tempfile.TemporaryDirectory(prefix="pantheon-run-") as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(workspace_dir, work, symlinks=True)

        guard_args = []
        if guard:
            settings_path = Path(tmp) / "pantheon-settings.json"
            settings_path.write_text(json.dumps(make_settings(work), indent=2))
            guard_args = ["--settings", str(settings_path)]

        cmd = [
            *(claude_cmd or ["claude"]),
            "-p",
            prompt,
            "--output-format",
            "stream-json",
            "--verbose",
            "--no-session-persistence",
            "--model",
            model,
            "--effort",
            effort,
            *arm_args,
            *guard_args,
            *(extra_args or []),
        ]

        started = time.monotonic()
        returncode, stdout, stderr, timed_out = _run_in_group(
            cmd, cwd=work, env=run_env, timeout=timeout
        )
        duration_s = round(time.monotonic() - started, 3)

        parsed = parse_stream(stdout)
        result_event = parsed["result_event"]

        status = "ok"
        error = None
        if timed_out:
            status = "timeout"
            error = f"agent timed out after {timeout}s"
        elif parsed["rate_limit_error"]:
            status = "error"
            error = parsed["rate_limit_error"]
        elif result_event is None:
            status = "error"
            error = stderr.strip() or f"claude exited with code {returncode} without a result"
        elif result_event.get("is_error"):
            status = "error"
            error = _result_error_text(result_event, stderr, returncode)
        elif returncode != 0:
            status = "error"
            error = stderr.strip() or f"claude exited with code {returncode}"

        passed = None
        grade_exit_code = None
        if status == "ok":
            if test_dir is not None:
                shutil.copytree(test_dir, work, dirs_exist_ok=True, symlinks=True)
            if grade_cmd is not None:
                g_rc, _, _, g_timed_out = _run_in_group(
                    grade_cmd,
                    cwd=work,
                    env=run_env,
                    timeout=grade_timeout,
                    shell=isinstance(grade_cmd, str),
                )
                if g_timed_out:
                    passed = False
                    error = f"grader timed out after {grade_timeout}s"
                else:
                    grade_exit_code = g_rc
                    passed = g_rc == 0

        return {
            "status": status,
            "passed": passed,
            "error": error,
            "model": parsed["model"] or model,
            "effort": effort,
            "turns": parsed["turns"],
            "tokens": parsed["tokens"],
            "cost_usd": parsed["cost_usd"],
            "duration_s": duration_s,
            "tool_calls": parsed["tool_calls"],
            "tool_counts": parsed["tool_counts"],
            "skills_called": parsed["skills_called"],
            "servers_called": parsed["servers_called"],
            "five_hour_utilization": parsed["five_hour_utilization"],
            "grade_exit_code": grade_exit_code,
        }
