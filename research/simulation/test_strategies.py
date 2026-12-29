"""Regression tests for simulation strategies under empty, short, and unlabelled histories."""
from dataclasses import replace
import pathlib
import sys
import unittest

import numpy as np

SIM_DIR = pathlib.Path(__file__).resolve().parent
if str(SIM_DIR) not in sys.path:
    sys.path.insert(0, str(SIM_DIR))

import s_items
import s_passive
import tournament
import world


class _FixedHistoryUser(tournament.PatchedUser):
    """User wrapper that serves a fixed number of unlabelled past logs."""

    def __init__(self, cfg, seed, hist_len):
        super().__init__(cfg, seed)
        self._fixed_hist_len = hist_len

    def history(self, n=50):
        logs = super().history(min(n, self._fixed_hist_len))
        return [replace(res, passed=None) for res in logs]


class _ConstantHistoryUser(world.User):
    """User whose history() returns an explicit list of Result objects."""

    def __init__(self, cfg, seed, logs):
        super().__init__(cfg, seed)
        self._logs = list(logs)

    def history(self, n=50):
        return list(self._logs[:n])


class StrategyHistoryTests(unittest.TestCase):
    def test_all_strategies_handle_empty_short_and_unlabelled_histories(self):
        cfg = tournament.PatchedConfig(items=8, unlabelled_history=True)
        self.assertEqual(len(tournament.ALL_STRATEGIES), 20)
        for hist_len in (0, 5, 50):
            for name, fn in tournament.ALL_STRATEGIES.items():
                with self.subTest(strategy=name, hist_len=hist_len):
                    u = _FixedHistoryUser(cfg, seed=101, hist_len=hist_len)
                    off = fn(u)
                    self.assertIsInstance(off, set)
                    for idx in off:
                        self.assertIsInstance(idx, int)
                        self.assertGreaterEqual(idx, 0)
                        self.assertLess(idx, u.n)

    def test_passive_beliefs_have_no_nan_for_empty_single_and_short_histories(self):
        cfg = tournament.PatchedConfig(items=6, unlabelled_history=True)
        for hist_len in (0, 1, 5, 50):
            with self.subTest(hist_len=hist_len):
                u = _FixedHistoryUser(cfg, seed=202, hist_len=hist_len)
                beliefs = s_passive.Beliefs(u)
                self.assertEqual(beliefs.freq.shape, (u.n,))
                self.assertTrue(np.all(np.isfinite(beliefs.freq)))
                self.assertTrue(all(np.isfinite(sd) and sd > 0 for sd in beliefs.noise))
                worth = beliefs.worth()
                self.assertEqual(worth.shape, (u.n,))
                self.assertTrue(np.all(np.isfinite(worth)))
                # Updating with a new session must also keep beliefs finite.
                beliefs.see(u.all, u.session(u.all))
                self.assertTrue(np.all(np.isfinite(beliefs.worth())))

    def test_s_items_frequency_uses_actual_log_length(self):
        # An item used in 4 of 5 logs should have a higher estimated usage frequency
        # than an item used in 4 of 50 logs. We check this via the public s_items
        # strategy with budget=0 (no paid runs, pure prior + history frequency) on a
        # single mildly positive-prior item (PASS_VALUE*PASS_MEAN - COST_MEAN = +0.02),
        # where higher estimated frequency keeps net_m = freq * 0.02 - IDLE_COST > 0
        # while a 10x lower frequency drops net_m below 0 and removes the item.
        cfg = world.Config(items=1, scan_r=0.0)
        used_log = world.Result(passed=None, log_steps=3.0, used=frozenset({0}))
        unused_log = world.Result(passed=None, log_steps=3.0, used=frozenset())

        short_logs = [used_log] * 4 + [unused_log] * 1      # 4 / 5 = 0.80
        long_logs = [used_log] * 4 + [unused_log] * 46      # 4 / 50 = 0.08

        u_short = _ConstantHistoryUser(cfg, seed=7, logs=short_logs)
        u_long = _ConstantHistoryUser(cfg, seed=7, logs=long_logs)
        # Neutralize scan so both users start with the exact same prior means.
        u_short._scan[:] = 0.0
        u_long._scan[:] = 0.0

        # With neutral prior (worth/use = +0.02) and IDLE_COST = 0.002, threshold freq is 0.10:
        #   - 4/5 logs => freq ~ 0.75 => net_m = +0.013 > 0 (kept)
        #   - 4/50 logs => freq ~ 0.0655 => net_m = -0.00069 < 0 (removed when cut_margin=0)
        strat = s_items._strategy(budget=0, cut_margin=0.0)
        self.assertEqual(strat(u_short), set())
        self.assertEqual(strat(u_long), {0})

    def test_patched_user_history_caches_and_slices_on_repeated_reads(self):
        cfg = tournament.PatchedConfig(items=6, unlabelled_history=True)
        u = tournament.PatchedUser(cfg, seed=303)
        first = u.history(50)
        second = u.history(50)
        prefix = u.history(5)

        self.assertEqual(len(first), 50)
        self.assertEqual(second, first)
        self.assertEqual(prefix, first[:5])
        self.assertTrue(all(r.passed is None for r in first))


if __name__ == "__main__":
    unittest.main()
