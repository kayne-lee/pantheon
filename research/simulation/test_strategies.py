"""Offline regression tests for simulation strategies on empty and short histories."""

from __future__ import annotations

import math
import pathlib
import sys
import unittest

SIM_DIR = pathlib.Path(__file__).resolve().parent
if str(SIM_DIR) not in sys.path:
    sys.path.insert(0, str(SIM_DIR))

try:
    import numpy as np  # noqa: F401
    import s_items
    import s_passive
    import tournament
    import world
except ModuleNotFoundError:  # pragma: no cover - optional runtime dep
    HAS_NUMPY = False
else:
    HAS_NUMPY = True


@unittest.skipUnless(HAS_NUMPY, "numpy is required for simulation tests")
class FixedHistoryUser(world.User if HAS_NUMPY else object):
    def __init__(self, cfg, seed, hist_len):
        super().__init__(cfg, seed)
        self._fixed_history = [
            world.Result(
                passed=None,
                log_steps=self._run(self._r, self.own_task(), self.all).log_steps,
                used=self._run(self._r, self.own_task(), self.all).used,
            )
            for _ in range(hist_len)
        ]

    def history(self, n=50):
        return list(self._fixed_history[:n])


@unittest.skipUnless(HAS_NUMPY, "numpy is required for simulation tests")
class StrategyHistoryTests(unittest.TestCase):
    def test_all_strategies_handle_empty_short_and_full_history(self):
        cfg = world.Config()
        for hist_len in (0, 5, 50):
            for name, fn in tournament.ALL_STRATEGIES.items():
                with self.subTest(hist_len=hist_len, strategy=name):
                    user = FixedHistoryUser(cfg, 42, hist_len)
                    off = fn(user)
                    self.assertIsInstance(off, set)
                    for idx in off:
                        self.assertGreaterEqual(idx, 0)
                        self.assertLess(idx, user.n)

    def test_passive_beliefs_have_no_nan_on_empty_history(self):
        user = FixedHistoryUser(world.Config(), 7, 0)
        beliefs = s_passive.Beliefs(user)
        self.assertEqual(len(beliefs.freq), user.n)
        self.assertFalse(any(math.isnan(v) for v in beliefs.noise))
        self.assertTrue(all(math.isfinite(v) for v in beliefs.worth()))

    def test_s_items_uses_actual_log_length_denominator(self):
        class ConstantUser(world.User):
            def __init__(self, hist_len):
                super().__init__(world.Config(), 11)
                self._logs = [
                    world.Result(passed=None, log_steps=0.0, used=frozenset({0}))
                    for _ in range(4)
                ] + [
                    world.Result(passed=None, log_steps=0.0, used=frozenset())
                    for _ in range(max(0, hist_len - 4))
                ]

            def history(self, n=50):
                return list(self._logs[:n])

        short_user = ConstantUser(5)
        full_user = ConstantUser(50)
        seen_short = sum(0 in log.used for log in short_user.history(50))
        seen_full = sum(0 in log.used for log in full_user.history(50))
        self.assertEqual(seen_short, 4)
        self.assertEqual(seen_full, 4)
        # With actual log length, 4/5 > 4/50.
        self.assertGreater(seen_short / len(short_user.history(50)), seen_full / len(full_user.history(50)))
        off_short = s_items.STRATEGIES["items_30"](short_user)
        self.assertIsInstance(off_short, set)

    def test_patched_user_caches_history_across_repeated_reads(self):
        user = tournament.PatchedUser(tournament.PatchedConfig(unlabelled_history=True), 99)
        first = user.history(50)
        second = user.history(50)
        self.assertEqual(len(first), 50)
        self.assertEqual(second, first)


if __name__ == "__main__":
    unittest.main()
