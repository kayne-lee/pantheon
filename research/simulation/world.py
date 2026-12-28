"""Simulated users for comparing ways to find harmful skills. No agent is run.

A strategy is `f(user) -> set of item indices to switch off`. It may use only the
public methods of User. Names starting with "_" are the hidden truth.
Parameter sources: ../plan-review/measurement.md. Values it lacks are marked ASSUMED.
"""
import math
import zlib
from dataclasses import dataclass, replace

import numpy as np


@dataclass(frozen=True)
class Config:
    items: int = 25
    always_on: float = 0.08       # share relevant to most tasks (CLAUDE.md, process skills). ASSUMED
    rare: float = 19.0            # other items are relevant to about 1 in (1 + rare) tasks. ASSUMED
    generic_ok: float = 0.26      # share of the other items that generic tasks can trigger
    used: float = 0.70            # chance a relevant item is really used in a run
    pass_mean: float = 0.03
    pass_sd: float = 0.08
    pass_task_sd: float = 0.13
    cost_mean: float = 0.18       # log steps, when used
    cost_sd: float = 0.25
    cost_task_sd: float = 0.15
    idle_cost: float = 0.002      # log cost of merely being installed. ASSUMED
    noise: float = 0.27           # log steps, within task
    task_sd: float = 0.57         # log steps, between tasks
    beta: float = 0.75            # spread of baseline pass rate between tasks
    scan_r: float = 0.30          # correlation of a static scan with the true cost effect. ASSUMED
    popular: float = 0.50         # share of items a public table could cover. ASSUMED
    personal_cost_sd: float = 0.10  # how far this user's effect is from the public one. ASSUMED
    personal_pass_sd: float = 0.04  # ASSUMED
    clash: float = 0.0            # extra log cost for each pair of always-on items used together
    culprit: float = 0.0          # if set, one always-on item gets this log cost
    pass_value: float = 3.0       # 10 points of pass rate is worth 0.30 log cost. ASSUMED


SCENARIOS = {
    "middle": Config(),
    "small_setup": Config(items=8),
    "stable_tasks": Config(noise=0.12, task_sd=0.35),
    "noisy_tasks": Config(noise=0.34, task_sd=0.75),
    "one_culprit": Config(cost_mean=0.0, cost_sd=0.10, culprit=0.70),
    "good_setup": Config(pass_mean=0.10, cost_mean=0.05),
    "bloated_setup": Config(pass_mean=0.0, cost_mean=0.41),
    "heavy_setup": Config(always_on=0.15, rare=11.0),
    "clashing": Config(always_on=0.15, rare=11.0, clash=0.10),
}


@dataclass(frozen=True)
class Task:
    own: bool
    _base: float
    _log: float
    _relevant: np.ndarray
    _cost: np.ndarray
    _pass: np.ndarray


@dataclass(frozen=True)
class Result:
    passed: bool
    log_steps: float
    used: frozenset      # visible in the agent's log


class User:
    def __init__(self, cfg, seed):
        self._cfg, self._seed = cfg, seed
        r = self._r = np.random.default_rng([seed, 1])
        n = self.n = cfg.items
        always = r.random(n) < cfg.always_on
        if cfg.culprit and not always.any():
            always[r.integers(n)] = True
        self._rel = np.where(always, r.uniform(0.7, 1.0, n), r.beta(1, cfg.rare, n))
        self._generic = always | (r.random(n) < cfg.generic_ok)
        self._always = always
        self._pub_cost = r.normal(cfg.cost_mean, cfg.cost_sd, n)
        self._pub_pass = r.normal(cfg.pass_mean, cfg.pass_sd, n)
        if cfg.culprit:
            self._pub_cost[r.choice(np.flatnonzero(always))] = cfg.culprit
        self._cost = self._pub_cost + r.normal(0, cfg.personal_cost_sd, n)
        self._pass = self._pub_pass + r.normal(0, cfg.personal_pass_sd, n)
        z = (self._pub_cost - cfg.cost_mean) / max(cfg.cost_sd, 1e-9)
        self._scan = cfg.scan_r * z + math.sqrt(1 - cfg.scan_r**2) * r.normal(size=n)
        self._popular = r.random(n) < cfg.popular
        self._table_noise = r.normal(size=(2, n))
        self.runs = 0             # extra agent runs the user pays for
        self.sessions = 0         # normal work done under a changed setup
        self._session_loss = 0.0

    @property
    def all(self):
        return frozenset(range(self.n))

    # --- what a strategy may use ---
    def own_task(self):
        return self._task(self._r, True)

    def generic_task(self):
        return self._task(self._r, False)

    def run(self, task, on):
        """One paid run with the items in `on` switched on."""
        self.runs += 1
        return self._run(self._r, task, on)

    def history(self, n=50):
        """Free: logs of past sessions, everything on, a different task each time."""
        return [self._run(self._r, self.own_task(), self.all) for _ in range(n)]

    def session(self, on):
        """Free: one normal work session under a changed setup. Any harm is counted."""
        self.sessions += 1
        t = self.own_task()
        self._session_loss += self._utility(t, self.all) - self._utility(t, frozenset(on))
        return self._run(self._r, t, on)

    def scan(self):
        """Free: static score per item. Higher suggests costlier. Mean 0, SD 1."""
        return self._scan.copy()

    def table(self, pairs=100):
        """Free to the user: published effect of each popular item when used.

        Returns {item: (cost, cost_se, pass, pass_se)}. The project pays 2*pairs runs per item.
        """
        c = self._cfg
        q = c.beta / (2 * (2 * c.beta + 1))    # mean of p(1-p) for Beta(b, b)
        cse = math.sqrt((2 * c.noise**2 + c.cost_task_sd**2) / pairs)
        pse = math.sqrt((2 * q + c.pass_task_sd**2) / pairs)
        return {int(i): (self._pub_cost[i] + cse * self._table_noise[0, i], cse,
                         self._pub_pass[i] + pse * self._table_noise[1, i], pse)
                for i in np.flatnonzero(self._popular)}

    # --- hidden ---
    def _task(self, r, own):
        c = self._cfg
        rel = self._rel if own else self._rel * self._generic
        return Task(own, r.beta(c.beta, c.beta), r.normal(3, c.task_sd), r.random(self.n) < rel,
                    self._cost + r.normal(0, c.cost_task_sd, self.n),
                    self._pass + r.normal(0, c.pass_task_sd, self.n))

    def _means(self, t, used, on_count):
        c = self._cfg
        k = int((used & self._always).sum())
        return (t._log + float(t._cost[used].sum()) + c.idle_cost * on_count + c.clash * k * (k - 1) / 2,
                min(1.0, max(0.0, t._base + float(t._pass[used].sum()))))

    def _mask(self, on):
        m = np.zeros(self.n, bool)
        m[list(on)] = True
        return m

    def _run(self, r, t, on):
        m = self._mask(on)
        used = t._relevant & m & (r.random(self.n) < self._cfg.used)
        lg, p = self._means(t, used, int(m.sum()))
        return Result(bool(r.random() < p), lg + r.normal(0, self._cfg.noise),
                      frozenset(np.flatnonzero(used).tolist()))

    def _utility(self, t, on, draw=None):
        m = self._mask(on)
        d = self._r.random(self.n) if draw is None else draw
        lg, p = self._means(t, t._relevant & m & (d < self._cfg.used), int(m.sum()))
        return self._cfg.pass_value * p - lg

    def _worth(self):
        """Approximate value of keeping each item (positive: keep)."""
        c, f = self._cfg, self._rel * self._cfg.used
        k = np.where(self._always, c.clash * (self._always.sum() - 1) / 2 * c.used, 0)
        return f * (c.pass_value * self._pass - self._cost - k) - c.idle_cost


def score(user, off, tasks=300):
    """Change against leaving everything on, on fresh tasks the strategy never saw."""
    r = np.random.default_rng([user._seed, 2])
    keep = user.all - set(off)
    ideal = frozenset(np.flatnonzero(user._worth() > 0).tolist())
    ts = [(user._task(r, True), r.random(user.n)) for _ in range(tasks)]

    def mean(on):
        m, cost, ok = user._mask(on), 0.0, 0.0
        for t, d in ts:
            lg, p = user._means(t, t._relevant & m & (d < user._cfg.used), int(m.sum()))
            cost += lg
            ok += p
        return cost / tasks, ok / tasks

    (c0, p0), (c1, p1), (c2, p2) = mean(user.all), mean(keep), mean(ideal)
    v, w = user._cfg.pass_value, user._worth()
    return {"gain": v * (p1 - p0) - (c1 - c0), "ideal": v * (p2 - p0) - (c2 - c0),
            "cost": c1 - c0, "pass": p1 - p0, "runs": user.runs, "sessions": user.sessions,
            "session_loss": user._session_loss, "removed": len(set(off)),
            "good_removed": int(sum(w[i] > 0.02 for i in off)),
            "bad_found": int(sum(w[i] < -0.05 for i in off)), "bad_total": int((w < -0.05).sum())}


def evaluate(strategy, cfg, users=300, seed0=0):
    rows = []
    for s in range(users):
        u = User(cfg, seed0 + s)
        rows.append(score(u, set(strategy(u))))
    a = {k: np.array([x[k] for x in rows], float) for k in rows[0]}
    return {
        "gain": a["gain"].mean(), "gain_se": a["gain"].std(ddof=1) / math.sqrt(users),
        "of_ideal": a["gain"].sum() / max(a["ideal"].sum(), 1e-9),
        "worse_off": (a["gain"] < -0.02).mean(),
        "cost_pct": 100 * (math.exp(a["cost"].mean()) - 1), "pass_pts": 100 * a["pass"].mean(),
        "runs": a["runs"].mean(), "runs_p90": float(np.quantile(a["runs"], 0.9)),
        "sessions": a["sessions"].mean(), "session_loss": a["session_loss"].mean(),
        "removed": a["removed"].mean(), "good_removed": a["good_removed"].mean(),
        "bad_found": a["bad_found"].sum() / max(a["bad_total"].sum(), 1),
    }


# --- reference points ---
def keep_everything(u):
    return set()


def remove_everything(u):
    return set(u.all)


def remove_unused(u):
    seen = set().union(*(x.used for x in u.history(50)))
    return set(u.all) - seen


def _perfect(u):
    return set(np.flatnonzero(u._worth() <= 0).tolist())


def current_plan(u):
    """PLAN.md today: 6 generic tasks per item, with and without, remove if clearly worse."""
    off = set()
    for i in range(u.n):
        d, p = [], 0
        for _ in range(6):
            t = u.generic_task()
            a, b = u.run(t, {i}), u.run(t, set())
            d.append(a.log_steps - b.log_steps)
            p += int(a.passed) - int(b.passed)
        if np.mean(d) > 0.22 or p <= -2:
            off.add(i)
    return off


BASELINES = {f.__name__.strip("_"): f for f in
             (keep_everything, remove_everything, remove_unused, _perfect, current_plan)}


def show(strategies, scenarios=None, users=200, seed0=0):
    for name in scenarios or SCENARIOS:
        print(f"\n{name}\n{'strategy':24}{'gain':>7}{'±se':>6}{'%ideal':>7}{'worse':>7}{'cost%':>7}"
              f"{'pass':>6}{'runs':>6}{'sess':>6}{'s.loss':>7}{'cut':>5}{'goodcut':>8}{'badfound':>9}")
        for k, f in strategies.items():
            e = evaluate(f, SCENARIOS[name], users, seed0)
            print(f"{k:24}{e['gain']:7.3f}{e['gain_se']:6.3f}{100*e['of_ideal']:7.0f}{100*e['worse_off']:6.0f}%"
                  f"{e['cost_pct']:7.1f}{e['pass_pts']:6.1f}{e['runs']:6.0f}{e['sessions']:6.0f}"
                  f"{e['session_loss']:7.2f}{e['removed']:5.1f}{e['good_removed']:8.1f}{100*e['bad_found']:8.0f}%")


if __name__ == "__main__":
    import time
    t0 = time.time()
    e = evaluate(keep_everything, Config(), 20)
    assert e["gain"] == 0 and e["runs"] == 0
    e = evaluate(_perfect, Config(), 60)
    assert e["gain"] > 0 and e["good_removed"] == 0
    u = User(Config(noise=0, used=1, pass_task_sd=0, cost_task_sd=0, idle_cost=0), 3)
    t = u.own_task()
    rel = {i for i in range(u.n) if t._relevant[i]}
    assert abs(u.run(t, u.all).log_steps - u.run(t, set()).log_steps - sum(u._cost[i] for i in rel)) < 1e-9
    show(BASELINES, users=80)
    print(f"\n{time.time()-t0:.0f}s")
