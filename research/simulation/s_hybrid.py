"""Free information first, then a few runs where they could change the decision.

Each item has an unknown extra cost (log steps) and pass-rate change per use. Both get a normal
estimate that starts from general research values and is updated, in order, by the static scan,
the public table, past logs, and paired runs. An item goes off if its expected net harm is
positive. The settings below are fixed for every user; none is read from the user.
"""
import math

import numpy as np

PASS_VALUE = 3.0                 # the project's stated exchange rate between pass rate and log cost
COST = dict(mean=0.18, shared=0.15, own=0.25, pair_var=0.20, log_var=0.45)
PASS = dict(mean=0.03, shared=0.04, own=0.08, pair_var=0.25, log_var=0.25)
IDLE = 0.002                     # log cost of having an item installed (its share of the prompt)
SCAN_R = 0.15                    # trust the scan at half its guessed strength, in case it is useless
PERSONAL = dict(cost=0.10, passed=0.04)  # a public result may not match this user


class Estimate:
    """Normal belief about every item's effect, plus one last entry for the log average."""

    def __init__(self, n, p, shift=0.0):
        # `shared` lets a result on one item inform the rest: is this setup good or bloated overall?
        cov = np.full((n + 1, n + 1), p["shared"]**2) + np.eye(n + 1) * p["own"]**2
        cov[n], cov[:, n], cov[n, n] = 0, 0, 100
        self.p, self.info = p, np.linalg.inv(cov)
        self.sum = self.info @ np.append(np.full(n, p["mean"]) + shift, 0)

    def add(self, x, y, var):
        self.info += np.outer(x, x) / var
        self.sum += x * y / var

    def solve(self):
        cov = np.linalg.inv(self.info)
        return (cov @ self.sum)[:-1], cov


def _x(n, plus, minus=(), intercept=0):
    x = np.zeros(n + 1)
    x[list(plus)] += 1
    x[list(minus)] -= 1
    x[n] = intercept
    return x


def _phi(z):
    return np.exp(-z * z / 2) / math.sqrt(2 * math.pi)


def _cdf(z):
    return 0.5 * (1 + np.vectorize(math.erf)(z / math.sqrt(2)))


def _value(cost, pas, harm, var, f, a, b, pairs):
    """Expected gain from `pairs` more comparisons of setups a and b (0/1 vectors)."""
    d = np.append(f * (a - b), 0)
    seen = np.outer(d, d) + np.diag(np.append(f * (1 - f) * (a + b), 0))
    left = (np.diag(np.linalg.inv(cost.info + pairs * seen / COST["pair_var"]))
            + PASS_VALUE**2 * np.diag(np.linalg.inv(pas.info + pairs * seen / PASS["pair_var"])))
    s = np.sqrt(np.maximum(var - left[:-1], 1e-12))      # how far the estimate is likely to move
    z = np.abs(harm) / s
    return float((f * s * (_phi(z) - z * _cdf(-z))).sum())   # pays only if it flips the decision


def _decide(u, budget=0, table=False, min_value=0.0):
    n = u.n
    cost = Estimate(n, COST, SCAN_R * COST["own"] * u.scan())
    pas = Estimate(n, PASS)
    if table:
        for i, (c, cse, p, pse) in u.table().items():
            cost.add(_x(n, [i]), c, cse**2 + PERSONAL["cost"]**2)
            pas.add(_x(n, [i]), p, pse**2 + PERSONAL["passed"]**2)
    past = u.history(50)
    for h in past:                         # weak evidence: different tasks, so very noisy
        x = _x(n, h.used, intercept=1)
        cost.add(x, h.log_steps, COST["log_var"])
        if h.passed is not None:
            pas.add(x, h.passed, PASS["log_var"])
    f = (sum((_x(n, h.used)[:n] for h in past), np.zeros(n)) + 0.5) / (len(past) + 10)   # how often each is used

    rng = np.random.default_rng(0)
    on = np.ones(n)
    while True:
        (c, cv), (p, pv) = cost.solve(), pas.solve()
        harm, var = c - PASS_VALUE * p, np.diag(cv)[:-1] + PASS_VALUE**2 * np.diag(pv)[:-1]
        left = (budget - u.runs) // 2
        if left < 1:
            break
        # Splitting items between two setups tests all of them at once; on/off tests the whole setup.
        half = [rng.integers(0, 2, n) for _ in range(6)]
        options = [(on, 0 * on)] + [(h, 1 - h) for h in half]
        options += [(on, on - (np.arange(n) == i)) for i in np.argsort(-f)[:3]]
        values = [_value(cost, pas, harm, var, f, a, b, left) for a, b in options]
        best = int(np.argmax(values))
        if values[best] < min_value * 2 * left:      # not worth the runs it would take
            break
        a, b = options[best]
        t = u.own_task()
        ra, rb = u.run(t, set(np.flatnonzero(a))), u.run(t, set(np.flatnonzero(b)))
        x = _x(n, ra.used, rb.used)
        cost.add(x, ra.log_steps - rb.log_steps, COST["pair_var"])
        pas.add(x, int(ra.passed) - int(rb.passed), PASS["pair_var"])
    return set(np.flatnonzero(f * harm + IDLE > 0).tolist())


def free_scan(u):
    return _decide(u)


def hybrid_30(u):
    return _decide(u, 30)


def hybrid_60(u):
    return _decide(u, 60)


def hybrid_table_30(u):
    return _decide(u, 30, table=True)


STRATEGIES = {f.__name__: f for f in (free_scan, hybrid_30, hybrid_60, hybrid_table_30)}
