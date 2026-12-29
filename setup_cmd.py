"""Orchestrate `pantheon setup`: compare full setup vs clean across coding tasks."""
import datetime
import json
import subprocess
from pathlib import Path

import guard
import pantheon
import runner
import tasks as task_pack
import verdict as verdict_mod

DEFAULT_RESULTS_DIR = Path.home() / ".pantheon" / "results"
EST_LOW_PER_RUN_USD = 0.03
EST_HIGH_PER_RUN_USD = 0.15


def detect_agent_version(claude_cmd=None):
    """Return the Claude Code CLI version string, or 'unknown'."""
    cmd = [*(claude_cmd or ["claude"]), "--version"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        out = (proc.stdout or proc.stderr or "").strip()
        return out.splitlines()[0] if out else "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def loaded_items_from_context(full_ctx):
    """Convert `/context` parsed output into the item format `verdict.judge` expects."""
    items = []
    for s in full_ctx.get("skills") or []:
        if s.get("source", "").lower() != "built-in":
            items.append({"kind": "skill", "name": s["name"]})
    for server in full_ctx.get("mcp_servers") or []:
        items.append({"kind": "mcp", "name": server})
    return items


def run_setup(
    *,
    tasks_dir=task_pack.TASKS_DIR,
    max_tasks=12,
    model="sonnet",
    effort="medium",
    timeout=300.0,
    max_runs=None,
    max_cost_usd=None,
    max_five_hour_share=None,
    claude_dir=None,
    project_dir=None,
    claude_cmd=None,
    out_path=None,
    confirm=None,
):
    """Run paired full-vs-clean setup benchmark, save JSON result, and return summary."""
    selected = task_pack.discover_tasks(tasks_dir)[:max_tasks]
    if not selected:
        raise RuntimeError(f"No valid tasks found in {tasks_dir}")

    scan_items = None
    if claude_dir is not None and project_dir is not None:
        scanned = pantheon.scan(claude_dir, project_dir)
        if scanned:
            scan_items = scanned["items"]

    check = runner.check_arms(claude_cmd=claude_cmd, scan_items=scan_items)
    if not check["ok"]:
        return {"status": "precheck_failed", "precheck": check}

    planned_runs = 2 * len(selected)
    est_low = planned_runs * EST_LOW_PER_RUN_USD
    est_high = planned_runs * EST_HIGH_PER_RUN_USD
    if confirm is not None:
        prompt_msg = (
            f"Ready to run {planned_runs} runs ({len(selected)} tasks x clean/full) "
            f"on {model} (effort {effort}). Rough API estimate: ${est_low:.2f}-${est_high:.2f}. "
            f"Continue? [y/N] "
        )
        if not confirm(prompt_msg):
            return {"status": "cancelled", "planned_runs": planned_runs, "precheck": check}

    agent_version = detect_agent_version(claude_cmd)
    tracker = guard.BudgetTracker(
        max_runs=max_runs,
        max_cost_usd=max_cost_usd,
        max_five_hour_share=max_five_hour_share,
    )

    pairs = []
    stopped_reason = None
    for idx, task in enumerate(selected):
        order = ("full", "clean") if idx % 2 == 0 else ("clean", "full")
        runs_for_task = {}
        for arm in order:
            reason = tracker.stop_reason()
            if reason is not None:
                stopped_reason = reason
                break
            res = runner.run_task(
                prompt=task["prompt"],
                workspace_dir=task["workspace_dir"],
                test_dir=task["test_dir"],
                grade_cmd=task["grade_cmd"],
                arm=arm,
                guard=True,
                model=model,
                effort=effort,
                timeout=timeout,
                claude_cmd=claude_cmd,
            )
            tracker.record(res)
            runs_for_task[arm] = res
        if "full" in runs_for_task and "clean" in runs_for_task:
            pairs.append({
                "task_id": task["id"],
                "order": list(order),
                "full": runs_for_task["full"],
                "clean": runs_for_task["clean"],
            })
        if stopped_reason is not None:
            break

    loaded_items = loaded_items_from_context(check["full"])
    judged = verdict_mod.judge(pairs, loaded_items=loaded_items, look=1)

    now = datetime.datetime.now(datetime.timezone.utc)
    record = {
        "status": "ok",
        "timestamp": now.isoformat(),
        "agent": "claude-code",
        "agent_version": agent_version,
        "model": model,
        "effort": effort,
        "total_runs": tracker.runs,
        "total_cost_usd": round(tracker.cost_usd, 6),
        "stopped_reason": stopped_reason,
        "not_loaded": check["not_loaded"],
        "verdict": judged,
        "pairs": pairs,
    }

    if out_path is None:
        DEFAULT_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        stamp = now.strftime("%Y%m%dT%H%M%SZ")
        saved_path = DEFAULT_RESULTS_DIR / f"setup-{stamp}.json"
    else:
        saved_path = Path(out_path)
        saved_path.parent.mkdir(parents=True, exist_ok=True)
    saved_path.write_text(json.dumps(record, indent=2) + "\n")
    record["saved_to"] = str(saved_path)
    return record


def format_setup_report(record):
    """Format a completed `run_setup` record for terminal output."""
    lines = [
        f"Model: {record['model']} (effort: {record['effort']}) | Agent: {record['agent']} ({record['agent_version']})",
        verdict_mod.format_verdict(record["verdict"]),
        f"Total runs: {record['total_runs']} | Total cost: ${record['total_cost_usd']:.4f}",
    ]
    if record.get("stopped_reason"):
        lines.append(f"Stopped early: {record['stopped_reason']}")
    if record.get("not_loaded"):
        names = ", ".join(f"{i['kind']}:{i['name']}" for i in record["not_loaded"])
        lines.append(f"Found by scan but did not load in claude -p: {names}")
    lines.append("Note: MCP calls are blocked during runs, so this shows their context cost, not whether they help.")
    if record.get("saved_to"):
        lines.append(f"Saved result to: {record['saved_to']}")
    return "\n".join(lines)
