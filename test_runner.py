import json
import os
import signal
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

import runner


def write_script(path, body):
    path.write_text(textwrap.dedent(body))
    path.chmod(0o755)
    return path


class RunnerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.workspace = self.tmp / "workspace"
        self.workspace.mkdir()
        (self.workspace / "hello.txt").write_text("before\n")
        self.tests_dir = self.tmp / "hidden_tests"
        self.tests_dir.mkdir()
        (self.tests_dir / "check.py").write_text(
            "from pathlib import Path\n"
            "import sys\n"
            "sys.exit(0 if Path('hello.txt').read_text().strip() == 'after' else 1)\n"
        )

    def fake_claude(self, body):
        script = write_script(self.tmp / "fake_claude.py", body)
        return [sys.executable, str(script)]

    def test_successful_run_isolates_workspace_hides_tests_and_records_metrics(self):
        args_file = self.tmp / "args.json"
        seen_test = self.tmp / "seen_test.txt"
        cmd = self.fake_claude(f"""\
            import json, sys
            from pathlib import Path

            Path({str(args_file)!r}).write_text(json.dumps(sys.argv[1:]))
            Path({str(seen_test)!r}).write_text("yes" if Path("check.py").exists() else "no")
            Path("hello.txt").write_text("after\\n")

            events = [
                {{"type": "system", "subtype": "init", "session_id": "s1", "model": "claude-sonnet-4-6"}},
                {{"type": "assistant", "message": {{
                    "id": "m1",
                    "content": [
                        {{"type": "tool_use", "id": "t1", "name": "Read", "input": {{"file_path": "hello.txt"}}}},
                        {{"type": "tool_use", "id": "t2", "name": "Skill", "input": {{"skill": "tdd"}}}},
                        {{"type": "tool_use", "id": "t3", "name": "mcp__github__list_issues", "input": {{}}}},
                    ],
                }}}},
                {{"type": "assistant", "message": {{
                    "id": "m2",
                    "content": [
                        {{"type": "tool_use", "id": "t4", "name": "Edit", "input": {{"file_path": "hello.txt"}}}},
                        {{"type": "tool_use", "id": "t5", "name": "mcp__github__get_issue", "input": {{}}}},
                    ],
                }}}},
                {{"type": "result", "subtype": "success", "is_error": False, "num_turns": 2,
                  "total_cost_usd": 0.0125,
                  "usage": {{"input_tokens": 100, "output_tokens": 40,
                            "cache_creation_input_tokens": 200, "cache_read_input_tokens": 500}}}},
            ]
            for e in events:
                print(json.dumps(e))
        """)

        result = runner.run_task(
            prompt="Change hello.txt to after",
            workspace_dir=self.workspace,
            test_dir=self.tests_dir,
            grade_cmd=[sys.executable, "check.py"],
            model="sonnet",
            effort="low",
            claude_cmd=cmd,
        )

        # Original workspace was untouched and hidden test was not visible during agent run.
        self.assertEqual((self.workspace / "hello.txt").read_text(), "before\n")
        self.assertFalse((self.workspace / "check.py").exists())
        self.assertEqual(seen_test.read_text(), "no")

        # Required CLI flags were passed, including --no-session-persistence.
        passed_args = json.loads(args_file.read_text())
        self.assertIn("-p", passed_args)
        self.assertIn("--output-format", passed_args)
        self.assertIn("stream-json", passed_args)
        self.assertIn("--verbose", passed_args)
        self.assertIn("--no-session-persistence", passed_args)
        self.assertEqual(passed_args[passed_args.index("--model") + 1], "sonnet")
        self.assertEqual(passed_args[passed_args.index("--effort") + 1], "low")

        # Returned record has all expected metrics.
        self.assertEqual(result["status"], "ok")
        self.assertTrue(result["passed"])
        self.assertIsNone(result["error"])
        self.assertEqual(result["turns"], 2)
        self.assertEqual(result["tokens"], {
            "input": 100,
            "output": 40,
            "cache_creation": 200,
            "cache_read": 500,
            "total": 840,
        })
        self.assertAlmostEqual(result["cost_usd"], 0.0125)
        self.assertEqual(result["tool_calls"], 5)
        self.assertEqual(result["tool_counts"], {
            "Read": 1,
            "Skill": 1,
            "mcp__github__list_issues": 1,
            "Edit": 1,
            "mcp__github__get_issue": 1,
        })
        self.assertEqual(result["skills_called"], ["tdd"])
        self.assertEqual(result["servers_called"], ["github"])
        self.assertEqual(result["grade_exit_code"], 0)

    def test_failed_hidden_test_marks_passed_false_with_ok_status(self):
        cmd = self.fake_claude("""\
            import json
            print(json.dumps({
                "type": "result", "subtype": "success", "is_error": False,
                "num_turns": 1, "total_cost_usd": 0.001,
                "usage": {"input_tokens": 10, "output_tokens": 5},
            }))
        """)
        result = runner.run_task(
            prompt="Do nothing",
            workspace_dir=self.workspace,
            test_dir=self.tests_dir,
            grade_cmd=[sys.executable, "check.py"],
            claude_cmd=cmd,
        )
        self.assertEqual(result["status"], "ok")
        self.assertFalse(result["passed"])
        self.assertEqual(result["grade_exit_code"], 1)

    def test_rate_limit_is_recorded_as_error_not_failed_task(self):
        graded = self.tmp / "graded.txt"
        cmd = self.fake_claude("""\
            import json, sys
            print(json.dumps({
                "type": "rate_limit_event",
                "rate_limit_info": {"status": "rejected", "rateLimitType": "five_hour"},
            }))
            print(json.dumps({
                "type": "assistant",
                "message": {"id": "m-syn", "model": "<synthetic>", "content": []},
            }))
            print(json.dumps({
                "type": "result", "subtype": "error_during_execution", "is_error": True,
                "total_cost_usd": 0, "usage": {"input_tokens": 0, "output_tokens": 0},
            }))
            sys.exit(1)
        """)
        result = runner.run_task(
            prompt="Solve it",
            workspace_dir=self.workspace,
            test_dir=self.tests_dir,
            grade_cmd=[sys.executable, "-c", f"from pathlib import Path; Path({str(graded)!r}).write_text('ran')"],
            claude_cmd=cmd,
        )
        self.assertEqual(result["status"], "error")
        self.assertIsNone(result["passed"])
        self.assertEqual(result["turns"], 0)
        self.assertIn("rate_limit", result["error"])
        self.assertFalse(graded.exists())

    def test_api_error_result_is_recorded_as_error_not_failed_task(self):
        cmd = self.fake_claude("""\
            import json
            print(json.dumps({
                "type": "result", "subtype": "error_during_execution", "is_error": True,
                "result": "API 529 overloaded", "num_turns": 0, "total_cost_usd": 0,
            }))
        """)
        result = runner.run_task(
            prompt="Solve it",
            workspace_dir=self.workspace,
            test_dir=self.tests_dir,
            grade_cmd=[sys.executable, "check.py"],
            claude_cmd=cmd,
        )
        self.assertEqual(result["status"], "error")
        self.assertIsNone(result["passed"])
        self.assertIn("API 529", result["error"])

    def test_nonzero_exit_without_result_is_error(self):
        cmd = self.fake_claude("""\
            import sys
            print("authentication failed", file=sys.stderr)
            sys.exit(2)
        """)
        result = runner.run_task(
            prompt="Solve it",
            workspace_dir=self.workspace,
            grade_cmd=[sys.executable, "check.py"],
            claude_cmd=cmd,
        )
        self.assertEqual(result["status"], "error")
        self.assertIsNone(result["passed"])
        self.assertIn("authentication failed", result["error"])

    def test_timeout_kills_agent_and_spawned_children(self):
        pid_file = self.tmp / "child.pid"
        cmd = self.fake_claude(f"""\
            import subprocess, sys, time
            from pathlib import Path

            child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
            Path({str(pid_file)!r}).write_text(str(child.pid))
            time.sleep(60)
        """)
        result = runner.run_task(
            prompt="Hang forever",
            workspace_dir=self.workspace,
            test_dir=self.tests_dir,
            grade_cmd=[sys.executable, "check.py"],
            timeout=0.6,
            claude_cmd=cmd,
        )
        self.assertEqual(result["status"], "timeout")
        self.assertIsNone(result["passed"])
        self.assertIsNone(result["grade_exit_code"])

        # Give the OS a brief moment to reap the killed child process.
        child_pid = int(pid_file.read_text().strip())
        deadline = time.monotonic() + 2.0
        alive = True
        while time.monotonic() < deadline:
            try:
                os.kill(child_pid, 0)
            except ProcessLookupError:
                alive = False
                break
            time.sleep(0.05)
        self.assertFalse(alive, f"Spawned child process {child_pid} was still alive after timeout")

    def test_parse_stream_skips_bad_lines_and_deduplicates_tool_ids(self):
        raw = "\n".join([
            "not json at all",
            "[]",
            json.dumps({
                "type": "assistant",
                "message": {
                    "id": "m1",
                    "usage": {"input_tokens": 12, "output_tokens": 8},
                    "content": [
                        {"type": "tool_use", "id": "u1", "name": "Skill", "input": {"skill": "alpha"}},
                        {"type": "tool_use", "id": "u1", "name": "Skill", "input": {"skill": "alpha"}},
                    ],
                },
            }),
        ])
        parsed = runner.parse_stream(raw)
        self.assertEqual(parsed["tool_calls"], 1)
        self.assertEqual(parsed["skills_called"], ["alpha"])
        self.assertEqual(parsed["tokens"]["total"], 20)
        self.assertEqual(parsed["turns"], 1)


class ArmsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def fake_claude(self, body):
        script = write_script(self.tmp / "fake_claude_ctx.py", body)
        return [sys.executable, str(script)]

    def test_clean_env_and_arm_config(self):
        base = {
            "PATH": "/usr/bin",
            "HOME": "/Users/test",
            "CLAUDECODE": "1",
            "CLAUDE_CONFIG_DIR": "/tmp/c",
            "MCP_TIMEOUT": "10",
            "ANTHROPIC_API_KEY": "sk-secret",
        }
        clean_args, clean_e = runner.arm_config("clean", base)
        self.assertEqual(clean_args, ["--setting-sources", "project", "--strict-mcp-config"])
        self.assertEqual(clean_e, {"PATH": "/usr/bin", "HOME": "/Users/test"})

        full_args, full_e = runner.arm_config("full", base)
        self.assertEqual(full_args, [])
        self.assertEqual(full_e, {"PATH": "/usr/bin", "HOME": "/Users/test", "MCP_CONNECTION_NONBLOCKING": "0"})

        with self.assertRaises(ValueError):
            runner.arm_config("invalid", base)

    def test_canary_items_appear_in_full_and_not_in_clean_and_missing_scan_items_listed(self):
        cmd = self.fake_claude("""\
            import os, sys

            is_clean = "--setting-sources" in sys.argv and "--strict-mcp-config" in sys.argv
            if is_clean:
                print("\\n".join([
                    "## Context Usage",
                    "### Skills",
                    "| Skill | Source | Tokens |",
                    "|-------|--------|--------|",
                    "| code-review | Built-in | ~480 |",
                ]))
            else:
                assert os.environ.get("MCP_CONNECTION_NONBLOCKING") == "0"
                print("\\n".join([
                    "## Context Usage",
                    "### MCP Tools",
                    "| Tool | Server | Tokens |",
                    "|------|--------|--------|",
                    "| mcp__canary_mcp__ping | canary_mcp | 120 |",
                    "### Memory Files",
                    "| Type | Path | Tokens |",
                    "|------|------|--------|",
                    "| User | /Users/test/.claude/CLAUDE.md | 200 |",
                    "### Skills",
                    "| Skill | Source | Tokens |",
                    "|-------|--------|--------|",
                    "| code-review | Built-in | ~480 |",
                    "| canary-skill | User | ~90 |",
                ]))
        """)

        scan_items = [
            {"kind": "skill", "name": "canary-skill"},
            {"kind": "mcp", "name": "canary_mcp"},
            {"kind": "mcp", "name": "editor_only_mcp"},
            {"kind": "file", "name": "CLAUDE.md (User)"},
        ]
        check = runner.check_arms(claude_cmd=cmd, scan_items=scan_items)
        self.assertTrue(check["ok"], check["errors"])
        self.assertEqual(check["errors"], [])
        self.assertEqual(check["clean"]["mcp_servers"], [])
        self.assertEqual(check["clean"]["memory_files"], [])
        self.assertEqual([s["name"] for s in check["clean"]["skills"]], ["code-review"])

        self.assertEqual(check["full"]["mcp_servers"], ["canary_mcp"])
        self.assertEqual([f["path"] for f in check["full"]["memory_files"]], ["/Users/test/.claude/CLAUDE.md"])
        self.assertIn("canary-skill", [s["name"] for s in check["full"]["skills"]])
        self.assertEqual(check["not_loaded"], [{"kind": "mcp", "name": "editor_only_mcp"}])

    def test_check_arms_stops_on_clean_leak_or_connecting_servers(self):
        cmd = self.fake_claude("""\
            import sys
            is_clean = "--setting-sources" in sys.argv
            if is_clean:
                print("\\n".join([
                    "## Context Usage",
                    "### MCP Tools",
                    "| Tool | Server | Tokens |",
                    "|------|--------|--------|",
                    "| mcp__leaked__op | leaked | 50 |",
                    "### Memory Files",
                    "| Type | Path | Tokens |",
                    "|------|------|--------|",
                    "| User | /Users/test/.claude/CLAUDE.md | 200 |",
                    "### Skills",
                    "| Skill | Source | Tokens |",
                    "|-------|--------|--------|",
                    "| leaked-skill | User | ~50 |",
                ]))
            else:
                print("\\n".join([
                    "## Context Usage",
                    "### MCP Tools",
                    "MCP server slow_db is still connecting...",
                ]))
        """)
        check = runner.check_arms(claude_cmd=cmd)
        self.assertFalse(check["ok"])
        joined = "\n".join(check["errors"])
        self.assertIn("leaked-skill", joined)
        self.assertIn("leaked", joined)
        self.assertIn("CLAUDE.md", joined)
        self.assertIn("connecting", joined)

    def test_run_task_applies_arm_flags_and_strips_inherited_env(self):
        seen = self.tmp / "seen.json"
        ws = self.tmp / "ws"
        ws.mkdir()
        cmd = self.fake_claude(f"""\
            import json, os, sys
            from pathlib import Path
            Path({str(seen)!r}).write_text(json.dumps({{
                "argv": sys.argv[1:],
                "claude_vars": [k for k in os.environ if k.startswith(("CLAUDE", "MCP_", "ANTHROPIC"))],
            }}))
            print(json.dumps({{
                "type": "result", "subtype": "success", "is_error": False,
                "num_turns": 1, "total_cost_usd": 0.0,
                "usage": {{"input_tokens": 1, "output_tokens": 1}},
            }}))
        """)
        env = {"PATH": os.environ.get("PATH", ""), "CLAUDE_FOO": "1", "ANTHROPIC_BAR": "2", "MCP_BAZ": "3"}
        res = runner.run_task("hi", ws, arm="full", claude_cmd=cmd, env=env)
        self.assertEqual(res["status"], "ok")
        data = json.loads(seen.read_text())
        self.assertEqual(data["claude_vars"], ["MCP_CONNECTION_NONBLOCKING"])


if __name__ == "__main__":
    unittest.main()
