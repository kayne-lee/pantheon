import math
import random
import unittest

import verdict


def make_pair(task_id, full_turns, clean_turns, full_pass=True, clean_pass=True,
              full_tokens=10000, clean_tokens=1000, skills=None, servers=None):
    return {
        "task_id": task_id,
        "full": {
            "status": "ok",
            "turns": full_turns,
            "passed": full_pass,
            "tokens": {"total": full_tokens},
            "skills_called": skills or [],
            "servers_called": servers or [],
        },
        "clean": {
            "status": "ok",
            "turns": clean_turns,
            "passed": clean_pass,
            "tokens": {"total": clean_tokens},
            "skills_called": [],
            "servers_called": [],
        },
    }


class VerdictTest(unittest.TestCase):
    def test_more_steps_verdict_and_never_prints_harmful(self):
        pairs = [make_pair(f"t{i}", 16 + (i % 3), 10 + (i % 2)) for i in range(12)]
        res = verdict.judge(pairs)
        self.assertEqual(res["verdict"], "more steps")
        self.assertGreater(res["step_change_pct"], 40.0)
        text = verdict.format_verdict(res)
        self.assertIn("more steps", text)
        self.assertNotIn("harmful", text.lower())

    def test_fewer_steps_verdict(self):
        pairs = [make_pair(f"t{i}", 6 + (i % 2), 12 + (i % 3)) for i in range(12)]
        res = verdict.judge(pairs)
        self.assertEqual(res["verdict"], "fewer steps")
        self.assertLess(res["step_change_pct"], -30.0)

    def test_cant_tell_ignores_huge_token_difference_when_steps_match(self):
        pairs = [
            make_pair(f"t{i}", 10, 10, full_tokens=50000, clean_tokens=2000)
            for i in range(12)
        ]
        res = verdict.judge(pairs)
        self.assertEqual(res["verdict"], "can't tell")
        self.assertEqual(res["step_change_pct"], 0.0)

    def test_tracks_pass_rates_worse_tasks_and_not_tested_items(self):
        pairs = [
            make_pair("t1", 10, 10, full_pass=False, clean_pass=True, skills=["used-skill"]),
            make_pair("t2", 10, 10, full_pass=True, clean_pass=False, servers=["used-mcp"]),
            make_pair("t3", 10, 10, full_pass=True, clean_pass=True),
        ]
        loaded = [
            {"kind": "skill", "name": "used-skill"},
            {"kind": "skill", "name": "idle-skill"},
            {"kind": "mcp", "name": "used-mcp"},
            {"kind": "mcp", "name": "idle-mcp"},
        ]
        res = verdict.judge(pairs, loaded_items=loaded)
        self.assertEqual(res["full_passed"], 2)
        self.assertEqual(res["clean_passed"], 2)
        self.assertEqual(res["worse_tasks"], ["t1"])
        self.assertEqual(res["better_tasks"], ["t2"])
        self.assertEqual(
            res["not_tested"],
            [{"kind": "skill", "name": "idle-skill"}, {"kind": "mcp", "name": "idle-mcp"}],
        )
        text = verdict.format_verdict(res)
        self.assertIn("Not tested", text)
        self.assertNotIn("no effect", text.lower())

    def test_small_sample_requires_large_difference(self):
        # 6 pairs (12 runs < 24) with a consistent small +15% difference -> can't tell
        small_diff = [make_pair(f"t{i}", 11.5 + 0.1 * (i % 2), 10.0) for i in range(6)]
        self.assertEqual(verdict.judge(small_diff)["verdict"], "can't tell")

        # 6 pairs with a consistent large +60% difference -> more steps
        large_diff = [make_pair(f"t{i}", 16.0 + 0.2 * (i % 2), 10.0) for i in range(6)]
        self.assertEqual(verdict.judge(large_diff)["verdict"], "more steps")

    def test_null_setup_false_more_steps_rate_at_most_five_percent_with_peeking(self):
        rng = random.Random(2026)
        trials = 1500
        false_more = 0
        for _ in range(trials):
            pairs = []
            triggered = False
            # Peek at 12 pairs (look 1), 18 pairs (look 2), and 24 pairs (look 3).
            for look, target_n in ((1, 12), (2, 18), (3, 24)):
                while len(pairs) < target_n:
                    base = rng.gauss(2.3, 0.4)
                    f_steps = math.exp(base + rng.gauss(0.0, 0.25))
                    c_steps = math.exp(base + rng.gauss(0.0, 0.25))
                    pairs.append(make_pair(f"t{len(pairs)}", f_steps, c_steps))
                if verdict.judge(pairs, look=look)["verdict"] == "more steps":
                    triggered = True
                    break
            if triggered:
                false_more += 1
        rate = false_more / trials
        self.assertLessEqual(rate, 0.05, f"False 'more steps' rate {rate:.3%} exceeded 5%")


if __name__ == "__main__":
    unittest.main()
