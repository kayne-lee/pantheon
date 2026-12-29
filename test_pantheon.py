import contextlib
import io
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

import pantheon


def attach(**fields):
    return {"type": "attachment", "attachment": fields}


def call(name, **tool_input):
    block = {"type": "tool_use", "name": name, "input": tool_input}
    return {"type": "assistant", "message": {"content": [block]}}


def skills(text, names, initial=True):
    return attach(type="skill_listing", content=text, names=names, isInitial=initial)


class ScanTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def log(self, records, project="/work/app", name="s1", age_days=0):
        folder = self.home / "projects" / project.replace("/", "-")
        path = folder / f"{name}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        # Claude Code writes compact JSON, which the usage prefilter relies on.
        lines = [r if isinstance(r, str) else json.dumps(r, separators=(",", ":")) for r in records]
        path.write_text("\n".join(lines) + "\n")
        when = time.time() - age_days * 86400
        os.utime(path, (when, when))

    def scan(self, **kw):
        return pantheon.scan(self.home, "/work/app", **kw)

    def items(self, **kw):
        return {i["name"]: i for i in self.scan(**kw)["items"]}

    def test_each_skill_is_charged_for_its_own_listing_text(self):
        first = "- a: short"
        second = "- p:b: line one\nline two: more\n- not a skill"
        self.log([skills(f"{first}\n{second}", ["a", "p:b"])])
        items = self.items()
        self.assertEqual(items["a"]["chars"], len(first) + 1)
        self.assertEqual(items["p:b"]["chars"], len(second))

    def test_skill_listed_by_name_only_is_kept(self):
        self.log([skills("- a\n- ab: text", ["a", "ab"])])
        self.assertEqual(set(self.items()), {"a", "ab"})

    def test_later_listing_adds_and_initial_listing_replaces(self):
        self.log([
            skills("- old: x", ["old"]),
            skills("- new: x", ["new"]),
            skills("- extra: x", ["extra"], initial=False),
        ])
        self.assertEqual(set(self.items()), {"new", "extra"})

    def test_server_cost_joins_instructions_and_tool_names(self):
        self.log([
            attach(type="deferred_tools_delta", addedNames=["Monitor", "mcp__claude_ai_My_DB__q"],
                   addedLines=["Monitor", "mcp__claude_ai_My_DB__q: run"], removedNames=[]),
            attach(type="mcp_instructions_delta", addedNames=["claude.ai My DB"],
                   addedBlocks=["x" * 100], removedNames=[]),
        ])
        items = self.items()
        self.assertEqual(set(items), {"claude_ai_My_DB"})
        self.assertEqual(items["claude_ai_My_DB"]["chars"], 100 + len("mcp__claude_ai_My_DB__q: run") + 1)
        self.assertEqual(items["claude_ai_My_DB"]["tools"], ["q"])

    def test_disconnected_server_is_not_reported(self):
        self.log([
            skills("- a: x", ["a"]),
            attach(type="deferred_tools_delta", addedNames=["mcp__db__q"], addedLines=["mcp__db__q"], removedNames=[]),
            attach(type="mcp_instructions_delta", addedNames=["db"], addedBlocks=["x"], removedNames=[]),
            attach(type="deferred_tools_delta", addedNames=[], addedLines=[], removedNames=["mcp__db__q"]),
            attach(type="mcp_instructions_delta", addedNames=[], addedBlocks=[], removedNames=["db"]),
        ])
        self.assertEqual(set(self.items()), {"a"})

    def test_startup_hooks_and_instruction_files_are_counted_without_paths(self):
        self.log([
            attach(type="hook_success", hookEvent="SessionStart", content="MODE ON\nrules", command="TOKEN=hunter2 run"),
            attach(type="hook_additional_context", hookEvent="SessionStart", content=["abcd"],
                   hookKinds=["OfficialPluginHookText powers@market"]),
            attach(type="hook_success", hookEvent="PreToolUse", content="ignored"),
            attach(type="instructions", files=[{"path": "/Users/me/secret/CLAUDE.md", "type": "User", "content": "12345"}]),
        ])
        items = self.items()
        self.assertEqual({n: i["chars"] for n, i in items.items()},
                         {"MODE ON": 13, "powers@market": 4, "CLAUDE.md (User)": 5})
        self.assertNotIn("hunter2", json.dumps(self.scan()))
        self.assertNotIn("/Users/me", json.dumps(self.scan()))

    def test_use_counts_cover_other_sessions_subagents_and_slash_commands(self):
        self.log([skills("- a: x\n- b: x", ["a", "b"]),
                  attach(type="mcp_instructions_delta", addedNames=["db"], addedBlocks=["x"], removedNames=[])])
        self.log([call("Skill", skill="a"), call("mcp__db__q")], project="/work/other", name="s2/subagents/x", age_days=2)
        self.log([{"type": "user", "message": {"content": "<command-name>/a</command-name>"}}], name="s3", age_days=3)
        self.log([call("Skill", skill="b")], name="old", age_days=90)
        items = self.items(days=30)
        self.assertEqual((items["a"]["uses"], items["b"]["uses"], items["db"]["uses"]), (2, 0, 1))

    def test_calls_under_a_connector_id_count_for_the_server_with_that_tool(self):
        names = ["mcp__mail__send", "mcp__mail__search", "mcp__db__search"]
        self.log([attach(type="deferred_tools_delta", addedNames=names, addedLines=names, removedNames=[]),
                  call("mcp__da69488c-0fd2-47d6-a2eb-093b782368ed__send"),
                  call("mcp__da69488c-0fd2-47d6-a2eb-093b782368ed__search"),
                  call("mcp__elsewhere__send")])
        items = self.items()
        # "search" could be either server, so both get it: never report a false zero.
        self.assertEqual((items["mail"]["uses"], items["db"]["uses"]), (2, 1))

    def test_pasted_command_tag_in_tool_output_is_not_a_use(self):
        self.log([skills("- a: x", ["a"]), {"type": "user", "message": {"content": [
            {"type": "tool_result", "content": "<command-name>/a</command-name>"}]}}])
        self.assertEqual(self.items()["a"]["uses"], 0)

    def test_prefers_this_project_then_falls_back_to_newest(self):
        self.log([skills("- mine: x", ["mine"])], age_days=5)
        self.log([skills("- other: x", ["other"])], project="/work/other")
        self.assertEqual(set(self.items()), {"mine"})
        fallback = pantheon.scan(self.home, "/work/unknown")
        self.assertEqual([i["name"] for i in fallback["items"]], ["other"])
        self.assertFalse(fallback["this_project"])

    def test_first_real_request_size_is_measured(self):
        def reply(**usage):
            return {"type": "assistant", "message": {"content": [], "usage": usage}}
        self.log([skills("- a: x", ["a"]), reply(input_tokens=0),
                  reply(input_tokens=2, cache_creation_input_tokens=30, cache_read_input_tokens=10),
                  reply(input_tokens=999)])
        self.assertEqual(self.scan()["first_request_tokens"], 42)

    def test_broken_lines_are_skipped(self):
        self.log(['{"type":"attachment", "skill_listing', "[]", '{"type":"assistant","message":null}',
                  skills("- a: x", ["a"])])
        self.assertEqual(set(self.items()), {"a"})

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = pantheon.main(["scan", "--claude-dir", str(self.home), *args])
        return code, out.getvalue(), err.getvalue()

    def test_cli_explains_when_there_are_no_sessions(self):
        code, _, err = self.run_cli()
        self.assertEqual(code, 1)
        self.assertIn("No Claude Code session", err)

    def test_cli_report_never_says_remove(self):
        self.log([skills("- a: x", ["a"])])
        code, out, _ = self.run_cli()
        self.assertEqual(code, 0)
        self.assertIn("estimate", out)
        self.assertNotIn("remove", out.lower())
        self.assertEqual(json.loads(self.run_cli("--json")[1])["items"][0]["name"], "a")


if __name__ == "__main__":
    unittest.main()
