"""Benchmark the skills and MCP servers loaded into a coding agent.

`scan` reads Claude Code's own session logs. They record the exact text added to
the context, so this reports what loaded rather than what a config file asks for.
"""
import argparse
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

# shortcut: the log format is undocumented and Claude Code only, extend when it changes or a second agent is added
CONTEXT_MARKS = (b'"type":"attachment"', b'"usage":')
USE_MARKS = (b'"name":"Skill"', b'"name":"mcp__', b"<command-name>")
SKILL = ""  # stands in for the server name, which is never empty
CONNECTOR_ID = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")
COMMAND = re.compile(r"<command-name>/?([^<\s]+)</command-name>")


def records(path, marks):
    """Yield the log records containing any mark, skipping lines that do not parse."""
    with open(path, "rb") as log:
        for line in log:
            if not any(mark in line for mark in marks):
                continue
            try:
                record = json.loads(line)
            except ValueError:  # the last line of a live session can be half written
                continue
            if isinstance(record, dict):
                yield record


def split_listing(text, names):
    """Map each skill name to the part of the listing it takes up."""
    starts, at = [], 0
    for name in names:
        found = re.compile(rf"^- {re.escape(name)}(?=:|\s|$)", re.M).search(text, at)
        if found:
            starts.append((name, found.start()))
            at = found.end()
    ends = [start for _, start in starts[1:]] + [len(text)]
    return {name: text[start:end] for (name, start), end in zip(starts, ends)}


def split_tool(name):
    """Split mcp__server__tool into (server, tool), or return None for other tools."""
    parts = name.split("__", 2)
    return (parts[1], parts[2]) if len(parts) == 3 and parts[0] == "mcp" else None


def hook_name(attachment, text):
    # Never fall back to the hook's command: it can hold secrets.
    for kind in attachment.get("hookKinds") or []:
        if "@" in kind:
            return kind.split()[-1]
    return text.strip().splitlines()[0][:40]


def loaded(path):
    """Replay one session log into the items in its context and its first request size."""
    skills, tools, servers, hooks, files, first_request = {}, {}, {}, {}, {}, None
    for record in records(path, CONTEXT_MARKS):
        if first_request is None and record.get("type") == "assistant":
            usage = (record.get("message") or {}).get("usage") or {}
            first_request = sum(usage.get(k) or 0 for k in (
                "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")) or None
        a = record.get("attachment") or {}
        kind = a.get("type")
        if kind == "skill_listing":
            if a.get("isInitial"):
                skills = {}
            skills.update(split_listing(a.get("content") or "", a.get("names") or []))
        elif kind == "deferred_tools_delta":
            for tool in a.get("removedNames") or []:
                tools.pop(tool, None)
            tools.update(zip(a.get("addedNames") or [], a.get("addedLines") or []))
        elif kind == "mcp_instructions_delta":
            for name in a.get("removedNames") or []:
                servers.pop(name, None)
            servers.update(zip(a.get("addedNames") or [], a.get("addedBlocks") or []))
        elif kind in ("hook_success", "hook_additional_context") and a.get("hookEvent") == "SessionStart":
            content = a.get("content") or ""
            text = content if isinstance(content, str) else "\n".join(content)
            if text.strip():
                hooks[hook_name(a, text)] = text
        elif kind == "instructions":
            files = {f["path"]: f for f in a.get("files") or []}

    items = [{"kind": "skill", "name": n, "chars": len(t)} for n, t in skills.items()]
    mcp = {}
    for name, text in servers.items():
        # Tool names use the server name with other characters replaced.
        key = re.sub(r"[^a-zA-Z0-9_-]", "_", name)
        mcp[key] = {"kind": "mcp", "name": key, "chars": len(text), "tools": []}
    for tool, line in tools.items():
        parts = split_tool(tool)
        if parts:
            item = mcp.setdefault(parts[0], {"kind": "mcp", "name": parts[0], "chars": 0, "tools": []})
            item["chars"] += len(line) + 1
            item["tools"].append(parts[1])
    items += mcp.values()
    items += [{"kind": "hook", "name": n, "chars": len(t)} for n, t in hooks.items()]
    items += [{"kind": "file", "name": f"{Path(p).name} ({f.get('type')})", "chars": len(f.get("content") or "")}
              for p, f in files.items()]
    return items, first_request


def count_uses(logs):
    """Count calls per skill name and per MCP (server, tool), by the agent or by slash command."""
    uses, seen = Counter(), set()
    for path in logs:
        for record in records(path, USE_MARKS):
            content = (record.get("message") or {}).get("content")
            if isinstance(content, str) and record.get("type") == "user":
                found = [(record.get("uuid"), (SKILL, name)) for name in COMMAND.findall(content)]
            elif isinstance(content, list) and record.get("type") == "assistant":
                found = []
                for block in content:
                    if not isinstance(block, dict) or block.get("type") != "tool_use":
                        continue
                    name = block.get("name") or ""
                    if name == "Skill":
                        found.append((block.get("id"), (SKILL, (block.get("input") or {}).get("skill"))))
                    elif split_tool(name):
                        found.append((block.get("id"), split_tool(name)))
            else:
                continue
            for ident, use in found:
                if ident and ident in seen:  # resumed sessions copy earlier records
                    continue
                seen.add(ident)
                uses[use] += 1
    return uses


def scan(claude_dir, project, days=30):
    projects = Path(claude_dir) / "projects"
    changed = {p: p.stat().st_mtime for p in projects.glob("**/*.jsonl")}
    sessions = sorted(projects.glob("*/*.jsonl"), key=lambda p: changed.get(p, 0), reverse=True)
    folder = re.sub(r"[^a-zA-Z0-9]", "-", str(project))
    sessions.sort(key=lambda p: p.parent.name != folder)  # stable: newest first within each group
    for session in sessions:
        items, first_request = loaded(session)
        if items:
            break
    else:
        return None
    recent = [p for p, when in changed.items() if when >= time.time() - days * 86400]
    uses = count_uses(recent)
    for item in items:
        item["est_tokens"] = round(item["chars"] / 4)
        if item["kind"] == "skill":
            item["uses"] = uses[SKILL, item["name"]]
        elif item["kind"] == "mcp":
            # Some apps log a connector under a random ID, so match those calls by tool name.
            item["uses"] = sum(n for (server, tool), n in uses.items() if server == item["name"]
                               or (CONNECTOR_ID.fullmatch(server) and tool in item["tools"]))
    items.sort(key=lambda i: -i["chars"])
    return {"this_project": session.parent.name == folder, "days": days,
            "sessions": sum(p.parent.parent == projects for p in recent),
            "first_request_tokens": first_request, "items": items}


def report(result, top):
    items = result["items"]
    if not result["this_project"]:
        print("No session found for this folder, so this shows your most recent session elsewhere.\n")
    if result["first_request_tokens"]:
        print(f"First request: {result['first_request_tokens']:,} tokens (measured, includes the agent's own prompt and your message)")
    print(f"Added by your setup: ~{sum(i['est_tokens'] for i in items):,} tokens (estimate, characters / 4)\n")
    labels = {"skill": "Skills", "mcp": "MCP servers", "hook": "Startup hooks", "file": "Instruction files"}
    for kind, label in labels.items():
        group = [i for i in items if i["kind"] == kind]
        if group:
            unused = [i for i in group if i.get("uses") == 0]
            note = f"   {len(unused)} not called, ~{sum(i['est_tokens'] for i in unused):,} tokens" if "uses" in group[0] else ""
            print(f"  {label:18}{len(group):4}  ~{sum(i['est_tokens'] for i in group):>6,} tokens{note}")
    print(f"\nLargest items (calls counted over {result['sessions']} sessions active in the last {result['days']} days)")
    for i in items[:top]:
        print(f"  ~{i['est_tokens']:>5,}  {i['kind']:6}{i['name'][:46]:48}{str(i['uses']) + ' calls' if 'uses' in i else 'always loaded'}")
    print("\nSkill bodies and MCP tool definitions cost more when they load; that is not counted here."
          "\nThis shows cost, not value. Large items that are never called are the ones to test first.")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pantheon", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    cmd = commands.add_parser("scan", help="show what your setup adds to the context (no model calls)")
    cmd.add_argument("--days", type=int, default=30, help="how far back to count calls (default 30)")
    cmd.add_argument("--top", type=int, default=15, help="how many items to list (default 15)")
    cmd.add_argument("--json", action="store_true", help="print every item as JSON")
    cmd.add_argument("--claude-dir", default=os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")

    setup_p = commands.add_parser("setup", help="compare your full setup against a clean session")
    setup_p.add_argument("--model", default="sonnet", help="Claude model alias or ID (default sonnet)")
    setup_p.add_argument("--effort", default="medium", help="effort level (default medium)")
    setup_p.add_argument("--max-tasks", type=int, default=12, help="number of tasks to run (default 12)")
    setup_p.add_argument("--tasks-dir", default=None, help="folder containing tasks")
    setup_p.add_argument("--max-runs", type=int, default=None, help="stop after this many runs")
    setup_p.add_argument("--max-cost-usd", type=float, default=None, help="stop once cost reaches this USD amount")
    setup_p.add_argument("--max-five-hour-share", type=float, default=None, help="stop once 5-hour limit share is used")
    setup_p.add_argument("--out", default=None, help="path to save JSON results")
    setup_p.add_argument("--yes", action="store_true", help="skip confirmation prompt")
    setup_p.add_argument("--json", action="store_true", help="print result as JSON")
    setup_p.add_argument("--claude-dir", default=os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")

    args = parser.parse_args(argv)
    if args.command == "scan":
        result = scan(args.claude_dir, os.getcwd(), args.days)
        if result is None:
            print("No Claude Code session with loaded skills or servers was found. Start one, then run this again.", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            report(result, args.top)
        return 0

    import setup_cmd
    import tasks as task_pack

    def ask_confirm(prompt_text):
        reply = input(prompt_text).strip().lower()
        return reply in ("y", "yes")

    record = setup_cmd.run_setup(
        tasks_dir=Path(args.tasks_dir) if args.tasks_dir else task_pack.TASKS_DIR,
        max_tasks=args.max_tasks,
        model=args.model,
        effort=args.effort,
        max_runs=args.max_runs,
        max_cost_usd=args.max_cost_usd,
        max_five_hour_share=args.max_five_hour_share,
        claude_dir=args.claude_dir,
        project_dir=os.getcwd(),
        out_path=args.out,
        confirm=None if args.yes else ask_confirm,
    )
    if record["status"] == "precheck_failed":
        print("Pre-flight check failed; no paid runs were started:", file=sys.stderr)
        for err in record["precheck"]["errors"]:
            print(f"  - {err}", file=sys.stderr)
        return 1
    if record["status"] == "cancelled":
        print("Cancelled; no paid runs were started.")
        return 0
    if args.json:
        print(json.dumps(record, indent=2))
    else:
        print(setup_cmd.format_setup_report(record))
    return 0


if __name__ == "__main__":
    sys.exit(main())
