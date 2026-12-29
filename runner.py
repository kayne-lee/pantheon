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

from pantheon import split_tool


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
    model="sonnet",
    effort="medium",
    timeout=300.0,
    grade_timeout=60.0,
    claude_cmd=None,
    extra_args=None,
    env=None,
):
    """Run one task in a temporary copy of `workspace_dir` and grade it."""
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
        *(extra_args or []),
    ]
    if env is None:
        run_env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    else:
        run_env = dict(env)

    with tempfile.TemporaryDirectory(prefix="pantheon-run-") as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(workspace_dir, work, symlinks=True)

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
            "grade_exit_code": grade_exit_code,
        }
