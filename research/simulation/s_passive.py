"""Two ways to find harmful items without extra agent runs: a public table, and everyday use.

Both share one model. Item i, when used, adds cost[i] to log steps and gain[i] to the pass rate.
Start from what published studies report, update on whatever was seen, and switch an item off
when its expected worth is negative.
"""
import numpy as np

PASS_VALUE = 3.0      # 10 points of pass rate is worth 0.30 log cost, as in the scoring
IDLE = 0.002          # small cost of merely being installed, so unused items go
# (typical effect, doubt about the typical effect, spread between items, spread between users).
# From the low to high ranges in ../plan-review/measurement.md, not from any one scenario.
COST = (0.18, 0.17, 0.27, 0.10)
GAIN = (0.05, 0.06, 0.09, 0.04)


class Beliefs:
    def __init__(self, user, pairs=0):
        n, log = user.n, user.history()
        # How often each item is used. An effect on a skill that never fires does not matter.
        self.freq = (sum((np.isin(np.arange(n), list(x.used)) for x in log), np.zeros(n)) + 0.1) / (len(log) + 1)
        self.table = user.table(pairs) if pairs else {}
        step_sd = float(np.std([x.log_steps for x in log])) if len(log) >= 2 else 0.0
        self.noise = (step_sd if step_sd > 1e-6 else 0.27, 0.5)   # 0.5: most a pass/fail can vary
        self.prior = []
        for k, (mean, doubt, spread, personal) in enumerate((COST, GAIN)):
            # Shared doubt lets the items we can see inform the ones we cannot.
            cov = spread**2 * np.eye(n) + doubt**2
            if k == 0:
                # A static scan may hint at cost. The slope starts at 0 and is learned.
                cov += 0.05**2 * np.outer(user.scan(), user.scan())
            prec = np.zeros((n + 1, n + 1))                       # last entry: the baseline
            prec[:n, :n] = np.linalg.inv(cov)
            prec[n, n] = 1e-4             # keeps this solvable when pass/fail is never observed
            rhs = prec @ np.append(np.full(n, mean), 0)
            for i, row in self.table.items():
                w = 1 / (row[2 * k + 1] ** 2 + personal**2)       # this user may differ from the table
                prec[i, i] += w
                rhs[i] += w * row[2 * k]
            self.prior.append([prec, rhs])
        for x in log:
            self.see(user.all, x)

    def see(self, on, result):
        """Learn from one session. Compares by what was switched on, not by what was used:
        hard tasks trigger more skills, so comparing by use would blame the skills."""
        x = np.append(np.zeros(len(self.freq)), 1.0)
        x[list(on)] = self.freq[list(on)]
        for (prec, rhs), y, sd in zip(self.prior, (result.log_steps, result.passed), self.noise):
            if y is None:
                continue
            prec += np.outer(x, x) / sd**2
            rhs += x * y / sd**2

    def worth(self, rng=None):
        """Expected worth of keeping each item, or one random plausible worth if rng is given."""
        out = []
        for prec, rhs in self.prior:
            theta = np.linalg.solve(prec, rhs)
            if rng is not None:
                theta = theta + np.linalg.solve(np.linalg.cholesky(prec).T, rng.normal(size=len(rhs)))
            out.append(theta[:-1])
        return self.freq * (PASS_VALUE * out[1] - out[0]) - IDLE

    def off(self, rng=None):
        return set(np.flatnonzero(self.worth(rng) < 0).tolist())


def table(pairs, guess=True):
    def strategy(user):
        b = Beliefs(user, pairs)
        # Without guess, uncovered items stay unless they were never used.
        return {i for i in b.off() if guess or i in b.table or b.freq[i] < 0.01}
    return strategy


def daily_random(sessions, share=0.5):
    """Switch a random share of the items off each session (share 0: one item)."""
    def strategy(user):
        b, rng = Beliefs(user), np.random.default_rng(0)
        for _ in range(sessions):
            off = rng.random(user.n) < share if share else np.arange(user.n) == rng.integers(user.n)
            on = user.all - set(np.flatnonzero(off).tolist())
            b.see(on, user.session(on))
        return b.off()
    return strategy


def daily_adaptive(sessions, pairs=0):
    """Switch items off as often as they currently look harmful, so good items are rarely missed."""
    def strategy(user):
        b, rng = Beliefs(user, pairs), np.random.default_rng(0)
        for _ in range(sessions):
            on = user.all - b.off(rng)
            b.see(on, user.session(on))
        return b.off()
    return strategy


STRATEGIES = {
    "table_covered_only": table(100, guess=False),
    "table_guess_rest": table(100),
    "daily_half": daily_random(100),
    "daily_adaptive": daily_adaptive(100),
    "daily_adaptive_table": daily_adaptive(100, pairs=100),
}
