import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import guard
import runner


class GuardHookTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root = self.tmp / "task_dir"
        self.root.mkdir()
        (self.root / "inside.txt").write_text("ok\n")
        self.outside = self.tmp / "secret.txt"
        self.outside.write_text("top-secret\n")
        self.symlink_escape = self.root / "escape.txt"
        self.symlink_escape.symlink_to(self.outside)
        self.dir_escape = self.root / "escape_dir"
        self.dir_escape.symlink_to(self.tmp)

    def invoke_hook(self, tool_name, tool_input):
        proc = subprocess.run(
            [sys.executable, str(Path(guard.__file__).resolve()), "--root", str(self.root)],
            input=json.dumps({"tool_name": tool_name, "tool_input": tool_input}),
            capture_output=True,
            text=True,
        )
        return proc.returncode, proc.stderr

    def test_allows_reads_and_writes_inside_task_folder_and_bash(self):
        for tool, inp in [
            ("Read", {"file_path": str(self.root / "inside.txt")}),
            ("Read", {"file_path": "inside.txt"}),
            ("Write", {"file_path": str(self.root / "sub" / "new.py")}),
            ("Edit", {"file_path": "./inside.txt"}),
            ("Glob", {"path": str(self.root)}),
            ("Bash", {"command": "pytest"}),
            ("Skill", {"skill": "tdd"}),
        ]:
            with self.subTest(tool=tool, inp=inp):
                rc, err = self.invoke_hook(tool, inp)
                self.assertEqual(rc, 0, err)

    def test_blocks_reads_and_writes_outside_folder_including_dotdot_and_symlinks(self):
        for tool, inp in [
            ("Read", {"file_path": str(self.outside)}),
            ("Write", {"file_path": str(self.tmp / "pwn.txt")}),
            ("Read", {"file_path": "../secret.txt"}),
            ("Write", {"file_path": "sub/../../pwn.txt"}),
            ("Read", {"file_path": str(self.symlink_escape)}),
            ("Write", {"file_path": str(self.symlink_escape)}),
            ("Read", {"file_path": str(self.dir_escape / "secret.txt")}),
            ("Write", {"file_path": str(self.dir_escape / "new_outside.txt")}),
            ("Grep", {"path": str(self.tmp)}),
        ]:
            with self.subTest(tool=tool, inp=inp):
                rc, err = self.invoke_hook(tool, inp)
                self.assertEqual(rc, 2)
                self.assertIn("outside task folder", err)

    def test_blocks_every_mcp_call(self):
        for tool in ("mcp__gmail__send", "mcp__claude_ai_Slack__post_message", "mcp__db__query"):
            with self.subTest(tool=tool):
                rc, err = self.invoke_hook(tool, {"to": "someone@example.com"})
                self.assertEqual(rc, 2)
                self.assertIn("blocked", err)

    def test_run_task_passes_guard_settings_outside_workspace(self):
        seen = self.tmp / "settings_seen.json"
        script = self.tmp / "fake_claude.py"
        script.write_text(
            "import json, sys\n"
            "from pathlib import Path\n"
            "idx = sys.argv.index('--settings')\n"
            "settings_path = Path(sys.argv[idx + 1])\n"
            f"Path({str(seen)!r}).write_text(json.dumps({{'path': str(settings_path), 'in_cwd': Path.cwd() in settings_path.parents, 'data': json.loads(settings_path.read_text())}}))\n"
            "print(json.dumps({'type': 'result', 'subtype': 'success', 'is_error': False, 'num_turns': 1, 'total_cost_usd': 0.01, 'usage': {'input_tokens': 1, 'output_tokens': 1}}))\n"
        )
        res = runner.run_task("hi", self.root, arm="full", claude_cmd=[sys.executable, str(script)])
        self.assertEqual(res["status"], "ok")
        info = json.loads(seen.read_text())
        self.assertFalse(info["in_cwd"])
        self.assertIn("PreToolUse", info["data"]["hooks"])
        self.assertTrue(info["data"]["sandbox"]["enabled"])


class BudgetTrackerTest(unittest.TestCase):
    def test_stops_at_max_runs(self):
        tracker = guard.BudgetTracker(max_runs=2)
        self.assertIsNone(tracker.stop_reason())
        tracker.record({"cost_usd": 0.01})
        self.assertIsNone(tracker.stop_reason())
        tracker.record({"cost_usd": 0.01})
        self.assertIn("max runs", tracker.stop_reason())

    def test_stops_at_max_cost(self):
        tracker = guard.BudgetTracker(max_cost_usd=0.05)
        tracker.record({"cost_usd": 0.03})
        self.assertIsNone(tracker.stop_reason())
        tracker.record({"cost_usd": 0.025})
        self.assertIn("max cost", tracker.stop_reason())

    def test_stops_at_five_hour_limit_share(self):
        tracker = guard.BudgetTracker(max_five_hour_share=0.05)
        tracker.record({"cost_usd": 0.01, "five_hour_utilization": 0.20})
        self.assertIsNone(tracker.stop_reason())
        tracker.record({"cost_usd": 0.01, "five_hour_utilization": 0.23})
        self.assertIsNone(tracker.stop_reason())
        tracker.record({"cost_usd": 0.01, "five_hour_utilization": 0.26})
        self.assertIn("five-hour limit share", tracker.stop_reason())


if __name__ == "__main__":
    unittest.main()
