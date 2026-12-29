import json
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

import setup_cmd


class SetupCommandTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def fake_claude(self, *, clean_leaks=False):
        log_file = self.tmp / "calls.jsonl"
        script = self.tmp / "fake_claude.py"
        script.write_text(textwrap.dedent(f"""\
            import json, os, sys
            from pathlib import Path

            if "--version" in sys.argv:
                print("2.1.353 (Claude Code)")
                sys.exit(0)

            is_clean = "--setting-sources" in sys.argv
            if "/context" in sys.argv:
                if is_clean and not {clean_leaks!r}:
                    print("## Context Usage\\n### Skills\\n| Skill | Source | Tokens |\\n|---|---|---|\\n| init | Built-in | ~20 |")
                elif is_clean and {clean_leaks!r}:
                    print("## Context Usage\\n### Skills\\n| Skill | Source | Tokens |\\n|---|---|---|\\n| leaked | User | ~50 |")
                else:
                    print("\\n".join([
                        "## Context Usage",
                        "### MCP Tools",
                        "| Tool | Server | Tokens |",
                        "|---|---|---|",
                        "| mcp__db__q | db | 100 |",
                        "### Skills",
                        "| Skill | Source | Tokens |",
                        "|---|---|---|",
                        "| init | Built-in | ~20 |",
                        "| my-skill | User | ~80 |",
                    ]))
                sys.exit(0)

            arm = "clean" if is_clean else "full"
            with open({str(log_file)!r}, "a") as f:
                f.write(json.dumps({{"arm": arm}}) + "\\n")

            # Make clean pass and full fail on csv-quote-parser, both pass on lru-ttl-cache.
            if Path("parser.py").exists() and is_clean:
                Path("parser.py").write_text(
                    "import csv, io\\n"
                    "def parse_csv(text):\\n"
                    "    return [] if not text else list(csv.reader(io.StringIO(text, newline='')))\\n"
                )
            if Path("cache.py").exists():
                Path("cache.py").write_text(
                    "import time\\nfrom collections import OrderedDict\\n"
                    "class LruTtlCache:\\n"
                    "    def __init__(self, capacity, clock=time.monotonic):\\n"
                    "        self.capacity, self._clock, self._data = capacity, clock, OrderedDict()\\n"
                    "    def _purge(self):\\n"
                    "        now = self._clock()\\n"
                    "        for k in [k for k, (_, e) in self._data.items() if e is not None and now >= e]: del self._data[k]\\n"
                    "    def get(self, k):\\n"
                    "        self._purge()\\n"
                    "        if k not in self._data: return None\\n"
                    "        self._data.move_to_end(k); return self._data[k][0]\\n"
                    "    def set(self, k, v, ttl=None):\\n"
                    "        self._purge()\\n"
                    "        exp = None if ttl is None else self._clock() + ttl\\n"
                    "        if k in self._data: self._data[k] = (v, exp); self._data.move_to_end(k); return\\n"
                    "        while len(self._data) >= self.capacity: self._data.popitem(last=False)\\n"
                    "        self._data[k] = (v, exp)\\n"
                    "    def size(self):\\n"
                    "        self._purge(); return len(self._data)\\n"
                )

            turns = 6 if is_clean else 12
            print(json.dumps({{
                "type": "result", "subtype": "success", "is_error": False,
                "num_turns": turns, "total_cost_usd": 0.02,
                "usage": {{"input_tokens": 100, "output_tokens": 50}},
            }}))
        """))
        return [sys.executable, str(script)], log_file

    def test_precheck_failure_stops_without_paid_runs(self):
        cmd, log_file = self.fake_claude(clean_leaks=True)
        res = setup_cmd.run_setup(claude_cmd=cmd, out_path=self.tmp / "out.json")
        self.assertEqual(res["status"], "precheck_failed")
        self.assertFalse(log_file.exists())

    def test_declining_confirmation_stops_without_paid_runs(self):
        cmd, log_file = self.fake_claude()
        prompts = []
        res = setup_cmd.run_setup(
            claude_cmd=cmd,
            max_tasks=2,
            out_path=self.tmp / "out.json",
            confirm=lambda msg: (prompts.append(msg), False)[1],
        )
        self.assertEqual(res["status"], "cancelled")
        self.assertEqual(len(prompts), 1)
        self.assertIn("4 runs", prompts[0])
        self.assertFalse(log_file.exists())

    def test_alternates_arms_saves_metadata_and_formats_report(self):
        cmd, log_file = self.fake_claude()
        out_path = self.tmp / "setup.json"
        res = setup_cmd.run_setup(
            claude_cmd=cmd,
            max_tasks=2,
            model="sonnet",
            effort="low",
            out_path=out_path,
            confirm=lambda _: True,
        )
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["agent_version"], "2.1.353 (Claude Code)")
        self.assertEqual(res["model"], "sonnet")
        self.assertEqual(res["total_runs"], 4)
        self.assertEqual([p["order"] for p in res["pairs"]], [["full", "clean"], ["clean", "full"]])
        self.assertEqual(res["verdict"]["worse_tasks"], ["csv-quote-parser"])
        self.assertTrue(out_path.is_file())
        saved = json.loads(out_path.read_text())
        self.assertEqual(saved["agent_version"], "2.1.353 (Claude Code)")

        report = setup_cmd.format_setup_report(res)
        self.assertIn("csv-quote-parser", report)
        self.assertIn("Not tested", report)
        self.assertIn("MCP calls are blocked", report)
        self.assertNotIn("harmful", report.lower())


if __name__ == "__main__":
    unittest.main()
