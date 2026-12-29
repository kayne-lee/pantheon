"""PreToolUse guard hook and between-run budget tracker for benchmark runs.

When invoked as a Claude Code PreToolUse hook (`python3 guard.py --root <dir>`),
this reads the hook payload JSON from stdin and:
- blocks every MCP call (`mcp__*`) so servers stay in context without side effects,
- blocks file/path tools whose target resolves outside `--root` (including `..`
  traversal and symlinks),
- allows file tools inside `--root` and sandboxed Bash.

Exit code 0 allows the tool call; exit code 2 denies it with a reason on stderr.
"""
import argparse
import json
import shlex
import sys
from pathlib import Path

PATH_KEYS = ("file_path", "path", "notebook_path", "directory")


def _is_inside(candidate, root_real):
    resolved = candidate.resolve(strict=False)
    return resolved == root_real or root_real in resolved.parents


def decide(tool_name, tool_input, root):
    """Return (allowed: bool, reason: str | None) for a PreToolUse event."""
    name = tool_name or ""
    if name.startswith("mcp__"):
        return False, f"MCP call {name!r} is blocked during benchmark runs"

    if isinstance(tool_input, dict):
        root_real = Path(root).resolve()
        for key in PATH_KEYS:
            raw = tool_input.get(key)
            if not raw or not isinstance(raw, str):
                continue
            p = Path(raw)
            candidate = p if p.is_absolute() else (root_real / p)
            if not _is_inside(candidate, root_real):
                return False, f"{name} path {raw!r} resolves outside task folder"

    return True, None


def make_settings(work_dir):
    """Build a Claude Code `--settings` payload enforcing the PreToolUse guard."""
    hook_cmd = (
        f"{shlex.quote(sys.executable)} "
        f"{shlex.quote(str(Path(__file__).resolve()))} "
        f"--root {shlex.quote(str(Path(work_dir).resolve()))}"
    )
    return {
        "hooks": {
            "PreToolUse": [
                {
                    "matcher": ".*",
                    "hooks": [
                        {
                            "type": "command",
                            "command": hook_cmd,
                        }
                    ],
                }
            ]
        },
        "sandbox": {
            "enabled": True,
            "autoAllowBashIfSandboxed": True,
        },
    }


class BudgetTracker:
    """Stop between benchmark runs at a run count, dollar cost, or 5-hour share."""

    def __init__(self, *, max_runs=None, max_cost_usd=None, max_five_hour_share=None):
        self.max_runs = max_runs
        self.max_cost_usd = max_cost_usd
        self.max_five_hour_share = max_five_hour_share
        self.runs = 0
        self.cost_usd = 0.0
        self.start_five_hour_util = None
        self.latest_five_hour_util = None

    def record(self, result):
        self.runs += 1
        cost = result.get("cost_usd")
        if isinstance(cost, (int, float)):
            self.cost_usd += float(cost)
        util = result.get("five_hour_utilization")
        if isinstance(util, (int, float)):
            util = float(util)
            if self.start_five_hour_util is None:
                self.start_five_hour_util = util
            self.latest_five_hour_util = util

    @property
    def five_hour_delta(self):
        if self.start_five_hour_util is None or self.latest_five_hour_util is None:
            return None
        return max(0.0, self.latest_five_hour_util - self.start_five_hour_util)

    def stop_reason(self):
        """Return a human-readable stop reason if any limit is reached, else None."""
        if self.max_runs is not None and self.runs >= self.max_runs:
            return f"reached max runs ({self.runs}/{self.max_runs})"
        if self.max_cost_usd is not None and self.cost_usd >= self.max_cost_usd:
            return f"reached max cost (${self.cost_usd:.4f}/${self.max_cost_usd:.4f})"
        if self.latest_five_hour_util is not None and self.latest_five_hour_util >= 1.0:
            return "five-hour rate limit reached (100%)"
        if (
            self.max_five_hour_share is not None
            and self.five_hour_delta is not None
            and self.five_hour_delta >= self.max_five_hour_share
        ):
            return (
                f"reached five-hour limit share "
                f"({self.five_hour_delta:.1%}/{self.max_five_hour_share:.1%})"
            )
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(description="Pantheon PreToolUse guard hook")
    parser.add_argument("--root", required=True, help="Allowed task folder root")
    args = parser.parse_args(argv)
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        print("Invalid PreToolUse hook payload", file=sys.stderr)
        return 2
    allowed, reason = decide(payload.get("tool_name"), payload.get("tool_input"), args.root)
    if not allowed:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
