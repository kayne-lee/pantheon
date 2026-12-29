"""Which run design tells a user most about their loaded skills and MCP servers? No agent is run.

    python3 setup_designs.py            # self-check, then fresh evaluation seeds, 2,000 users a cell
    python3 setup_designs.py --dev      # development seeds (the ones used while writing the rules)

World: 80 items, about 70% never called in 30 days, 24,000 idle tokens very unevenly spread, a few
items used often. Costs are log ratios of steps.
Net harm = change in log steps - 3 x change in pass rate.
"""
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace

import numpy as np
DEV, EVAL = 10_000_000, 77_000_000      # user seed ranges, never mixed

@dataclass(frozen=True)
class World:
    # REAL = one real scan. DERIVED = from published data in measurement.md. Everything else is ASSUMED.
    items: int = 80               # REAL
    often: tuple = (3, 6)         # items used often. REAL: "a handful"
    often_rate: tuple = (.15, .9) # share of the user's sessions that use one of them. ASSUMED
    mid: int = 17                 # items used now and then. Set so about 70% show 0 calls (REAL)
    mid_rate: float = .03         # median. ASSUMED
    rare_rate: float = .001       # mean true use of the rest: "0 calls" is not "never". ASSUMED
    sessions: int = 100           # sessions behind the scan. ASSUMED
    used: float = .70             # chance a relevant item is really used in a run. ASSUMED
    idle: float = .05             # net harm of all 24,000 idle tokens (REAL) together. ASSUMED
    base_ctx: float = 40_000      # tokens per turn without the setup. ASSUMED: 400,000 a run / 10 turns
    cost_mean: float = .07        # log steps when used; .18 is DERIVED but for tokens. ASSUMED
    cost_user_sd: float = .12; cost_sd: float = .25; cost_task_sd: float = .15  # noqa: E702  ASSUMED
    pass_mean: float = .03; pass_user_sd: float = .04; pass_sd: float = .08     # noqa: E702  ASSUMED
    pass_task_sd: float = .13     # DERIVED
    essential: float = .10        # share of items that add 40 points when used. ASSUMED
    clash: float = 0.0            # extra log steps for each pair of items used together. ASSUMED
    noise: float = .27; task_sd: float = .57    # noqa: E702  log steps, within and between tasks. DERIVED
    tail: float = 0.0             # >0: Student t noise with this many degrees of freedom. ASSUMED
    token_extra: float = .13      # makes token noise .30 in total. ASSUMED
    beta: float = .75             # spread of baseline pass rate. ASSUMED
    pass_value: float = 3.0       # 10 points of pass rate = .30 log steps. ASSUMED
    generic_ok: float = .26       # share of items a generic task can trigger. ASSUMED
    null: str = ""                # "same": identical arms. "inert": tokens load, behaviour is unchanged

class User:
    def __init__(self, w, seed, tasks="matched"):
        self.w, self.seed, self.kind = w, seed, tasks
        r = np.random.default_rng([seed, 1])
        self.r, n = np.random.default_rng([seed, 2]), w.items
        k = r.integers(*w.often, endpoint=True)
        self.rate = np.concatenate([r.uniform(*w.often_rate, k),
                                    np.minimum(.5, w.mid_rate * np.exp(.7 * r.normal(size=w.mid))),
                                    np.minimum(.1, r.exponential(w.rare_rate, n - k - w.mid))])
        self.calls = r.binomial(w.sessions, self.rate)          # what `scan` shows
        size = np.exp(1.5 * r.normal(size=n))
        self.tokens = 24_000 * size / size.sum()                # what `scan` shows
        self.cost = r.normal(w.cost_mean + r.normal(0, w.cost_user_sd), w.cost_sd, n)
        self.gain = r.normal(w.pass_mean + r.normal(0, w.pass_user_sd), w.pass_sd, n)
        self.gain += .4 * (r.random(n) < w.essential)
        self.idle = w.idle * self.tokens / 24_000
        if w.null:
            self.cost, self.gain, self.idle = np.zeros(n), np.zeros(n), np.zeros(n)
        self.generic = r.random(n) < w.generic_ok
        self.called, self.top = np.flatnonzero(self.calls), np.argsort(-self.calls, kind="stable")[:4]
        self.rows, self.tasks = [], []                          # everything the design has seen

    def new_task(self):
        w, r = self.w, self.r
        rel = np.minimum(1, self.rate / w.used)                 # "own": a random past task
        if self.kind == "matched":                              # past tasks that called a top item
            rel[self.top[len(self.tasks) % len(self.top)]] = 1
        rel = rel * {"generic": self.generic, "none": 0}.get(self.kind, 1)
        z = not w.null
        self.tasks.append((r.random(w.items) < rel, r.normal(3, w.task_sd), r.beta(w.beta, w.beta),
                           self.cost + z * r.normal(0, w.cost_task_sd, w.items),
                           self.gain + z * r.normal(0, w.pass_task_sd, w.items)))
        return len(self.tasks) - 1

    def run(self, t, on, arm=""):
        w, r = self.w, self.r
        rel, lg, base, cost, gain = self.tasks[t]
        used = rel & on & (r.random(w.items) < w.used)
        eps = r.normal() if not w.tail else r.standard_t(w.tail) / math.sqrt(w.tail / (w.tail - 2))
        steps = lg + cost[used].sum() + self.idle[on].sum() + w.noise * eps
        steps += (not w.null) * w.clash * used.sum() * (used.sum() - 1) / 2
        extra = 0 if w.null == "same" else math.log1p(self.tokens[on].sum() / w.base_ctx)
        ok = r.random() < min(1, max(0, base + gain[used].sum()))
        self.rows.append((t, arm, used, steps, steps + extra + r.normal(0, w.token_extra), float(ok)))

    def mask(self, idx):
        return np.isin(np.arange(self.w.items), list(idx))

    def truth(self, off_sets, n=600):
        """Net harm, and steps alone, of each kept set against nothing, on the user's own work."""
        w, r = self.w, np.random.default_rng([self.seed, 3])
        used, z = r.random((n, w.items)) < self.rate, not w.null
        cost, gain = (used * (mean + z * r.normal(0, sd, used.shape)) for mean, sd in ((self.cost, w.cost_task_sd),
                      (self.gain, w.pass_task_sd)))
        base, out = r.beta(w.beta, w.beta, n), []
        for off in off_sets:
            on = ~self.mask(off)
            k = used[:, on].sum(1)
            s = (cost[:, on].sum(1) + w.clash * k * (k - 1) / 2).mean() + self.idle[on].sum()
            out.append((s - w.pass_value * (np.clip(base + gain[:, on].sum(1), 0, 1) - base).mean(), s))
        return out

# --- shared by every design, so only the choice of runs differs ---
def t_crit(df, z):                      # Cornish-Fisher, within 2% for df >= 3
    return z + (z**3 + z) / (4 * df) + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * df**2)

def verdict(u, measure="steps", z=1.645, a="all", b="none"):
    """+1 costs more, -1 costs less, 0 cannot tell: one-sided 5% t-tests over task means."""
    by = {}
    for t, arm, _, s, tok, ok in u.rows:
        y = {"steps": s, "tokens": tok, "pass": -ok, "net": s - u.w.pass_value * ok}[measure]
        by.setdefault(t, {a: [], b: []}).setdefault(arm, []).append(y)
    d = np.array([np.mean(v[a]) - np.mean(v[b]) for v in by.values() if v[a] and v[b]])
    if len(d) < 3 or abs(d.mean()) <= t_crit(len(d) - 1, z) * d.std(ddof=1) / math.sqrt(len(d)):
        return 0
    return int(np.sign(d.mean()))

def flags(u, lam=1.0):  # C, D: 1.0, E: .25, the least cautious with few false cuts on DEV
    """Items to switch off: estimated net harm exceeds lam standard errors (Bayesian regression
    of within-task differences on which items each run used)."""
    tid = np.array([x[0] for x in u.rows])
    X, Y = (np.array(z, float) for z in ([x[2] for x in u.rows], [[x[3], x[5]] for x in u.rows]))
    for t in np.unique(tid):
        for M in (X, Y):
            M[tid == t] -= M[tid == t].mean(0)
    if not len(seen := np.flatnonzero(np.abs(X).sum(0) > 0)):
        return set()
    A, m, v = X[:, seen], 0.0, 0.0
    for j, mean, sd, common, noise, value in ((0, .07, .28, .12, .30, 1), (1, .05, .12, .04, .39, -3)):
        P = np.linalg.inv(sd**2 * np.eye(len(seen)) + common**2)
        C = np.linalg.inv(P + A.T @ A / noise**2)
        m = m + value * (C @ (P @ np.full(len(seen), mean) + A.T @ Y[:, j] / noise**2))
        v = v + value**2 * np.diag(C)
    return {int(i) for i, a, b in zip(seen, m, v) if a > lam * math.sqrt(b)}

def on_off(u, k, reps=1):
    for _ in range(k):
        t = u.new_task()
        for arm, on in (("all", range(u.w.items)), ("none", [])) * reps:
            u.run(t, u.mask(on), arm)

def looks_bad(u, a):                    # the loose gate in s_setup.py
    m = [np.mean([(x[3], x[5]) for x in u.rows if x[1] == arm], 0) for arm in (a, "none")]
    return (m[0][0] - m[1][0]) - .45 * (m[0][1] - m[1][1]) >= .05

def halves(u, items, budget):
    while len(u.rows) + 2 <= budget:
        order = np.argsort(-u.calls[items] + u.r.random(len(items)))   # balance the busy items
        side = u.r.permuted(np.tile([True, False], (len(items) + 1) // 2).reshape(-1, 2), axis=1).ravel()
        t, a = u.new_task(), items[order][side[:len(items)]]
        for on in (a, set(items) - set(a)):
            u.run(t, u.mask(on), "half")

def confirm(u, budget, lam=1.0):
    off = flags(u, lam)
    while off and len(u.rows) + 2 <= budget:
        t = u.new_task()
        for cut in (set(), off):
            u.run(t, ~u.mask(cut), "confirm")

# --- designs: return (verdict, items to switch off) ---
def A(u, B, measure="steps", reps=1):
    on_off(u, B // (2 * reps), reps)
    return (v := verdict(u, measure)), set(range(u.w.items)) if v > 0 else set()

def B_(u, B):                           # s_setup.py in short: its run plan and gate; .25 matches its error rates
    on_off(u, {12: 3, 24: 5, 36: 5, 60: 6}[B])
    v = verdict(u)
    if not looks_bad(u, "all"):
        return v, set()
    halves(u, np.arange(u.w.items), B - (4 if B > 36 else 2))
    confirm(u, B, .25)
    return v, flags(u, .25)

def C(u, B):
    unused = set(range(u.w.items)) - set(u.called)
    for _ in range({12: 4, 24: 4, 36: 6, 60: 10}[B]):
        t = u.new_task()
        for arm, on in (("all", range(u.w.items)), ("called", u.called), ("none", [])):
            u.run(t, u.mask(on), arm)
    v = verdict(u)
    if verdict(u, a="all", b="called") < 0:     # the never-called group clearly helps: keep it
        unused = set()
    if looks_bad(u, "called"):
        halves(u, u.called, B - (4 if B > 36 else 2))
        confirm(u, B)
        return v, unused | flags(u)
    return v, unused

def D(u, B):
    for _ in range(B // ((m := 2 if B <= 24 else 4) + 2)):
        on_off(u, 1)
        for i in u.top[:m]:
            u.run(len(u.tasks) - 1, u.mask([i]), "one")
    return verdict(u), (set(range(u.w.items)) - set(u.called)) | flags(u)

def E(u, B):
    """Everything goes on on/off pairs. Only a clear harm buys narrowing: take one busy item out of
    the full setup, on tasks already run where that item was used, so the "all" run is reused."""
    unused = set(range(u.w.items)) - set(u.called)
    looks = {12: [6], 24: [8, 12], 36: [10, 18], 60: [12, 20, 30]}[B]
    z = {1: 1.645, 2: 1.88, 3: 1.99}[len(looks)]           # one-sided 5% over all looks
    for k in looks:
        on_off(u, k - len(u.tasks))
        if v := verdict(u, z=z):
            break
    if v <= 0:
        return v, unused
    todo = [(t, i) for t, arm, used, *_ in u.rows if arm == "all" for i in np.flatnonzero(used)]
    n_of, end = {}, B - (4 if B > 24 else 0)
    while todo and len(u.rows) < end:
        t, i = min(todo, key=lambda x: (n_of.get(x[1], 0) - 3 * u.calls[x[1]] / u.w.sessions))
        todo.remove((t, i))
        n_of[i] = n_of.get(i, 0) + 1
        u.run(t, ~u.mask([i]), "minus")
    confirm(u, B, .25)
    return v, unused | flags(u, .25)

DESIGNS = {"A": A, "B": B_, "C": C, "D": D, "E": E}

def one(args):
    w, seed, name, budget, tasks, kw = args
    u = User(w, seed, tasks)
    v, off = DESIGNS[name](u, budget, **kw)
    assert len(u.rows) <= budget
    (h, s), (h2, _) = u.truth([set(), off])
    item, cut = u.rate * (u.cost - w.pass_value * u.gain) + u.idle, u.mask(off)
    bad, good, H, S = item > .05, item < -.02, *(0 if abs(x) < .10 else int(np.sign(x)) for x in (h, s))
    # (numerator, denominator) summed over users, in the order of COLS
    return ((v == H, 1), (v == S, 1), (v * H < 0, 1), (v > 0 and H > 0, H > 0), (v > 0 and S > 0, S > 0),
            ((bad & cut).sum(), bad.sum()), ((good & cut).sum(), good.sum()), (h - h2 < -.02, 1),
            (v > 0, 1), (cut[u.called].any(), 1), (h - h2, 1), (len(u.rows), 1), (H > 0, 1), (H < 0, 1), (S > 0, 1),
            *((v > 0 and lo <= s < hi, lo <= s < hi) for lo, hi in BANDS))
BANDS = ((.1, .2), (.2, .4), (.4, 99))    # true extra log steps: +10-22%, +22-49%, +50% or more
COLS = ("right:net", "right:stp", "opposite", "caught:net", "caught:stp", "bad found", "good cut", "worse off",
        "same:harm", "same:cut", "gain x100", "runs")

def cell(pool, w, name, budget, tasks="matched", users=2000, seed0=EVAL, **kw):
    """Each measure as (percent, Monte Carlo standard error)."""
    a = np.array(list(pool.map(one, [(w, seed0 + s, name, budget, tasks, kw) for s in range(users)],
                               chunksize=50)), float)
    ratio = a[..., 0].sum(0) / np.maximum(a[..., 1].sum(0), 1)
    se = (a[..., 0] - ratio * a[..., 1]).std(0) / np.maximum(a[..., 1].mean(0), 1e-9) / math.sqrt(users)
    return 100 * np.stack([ratio, se], 1)

def line(pool, seed0, name, budget, label="", null="same", world=None, **kw):
    w = replace(World(), **(world or {}))
    e, z = (cell(pool, x, name, budget, seed0=seed0, **kw) for x in (w, replace(w, null=null)))
    e[8:10] = z[8:10]                   # false alarms come from the setup that does nothing
    print(f"{name} {label:26}{budget:3}", *(f"{a:6.1f}±{b:3.1f}" for a, b in e[:11]), f"{e[11][0] / 100:5.0f}")
    return e

def check():
    u = User(w := World(noise=0, used=1, cost_task_sd=0, token_extra=0), 5, "own")
    on_off(u, 1)
    a, b = u.rows
    assert abs(a[3] - b[3] - u.cost[a[2]].sum() - w.idle) < 1e-9 and not b[2].any()
    assert abs(a[4] - b[4] - (a[3] - b[3]) - math.log(1.6)) < 1e-9
    assert u.truth([range(80)])[0] == (0, 0) and User(World(null="same"), 1).truth([set()])[0] == (0, 0)
    assert abs(t_crit(5, 1.645) - 2.015) < .04
CHANGES = {
    "noise .12": dict(noise=.12), "noise .52": dict(noise=.52), "heavy tails": dict(tail=3.),
    "cost_mean 0": dict(cost_mean=0.), "cost_mean .18": dict(cost_mean=.18), "cost_mean .41": dict(cost_mean=.41),
    "no essential items": dict(essential=0.), "idle tokens harm .30": dict(idle=.30),
    "0 calls but used in 1%": dict(rare_rate=.01), "used half as often": dict(often_rate=(.07, .45)),
    "clash .10": dict(clash=.10), "pass_value 1": dict(pass_value=1.), "pass_value 6": dict(pass_value=6.),
    "pass effects vary x2": dict(pass_sd=.16), "effect by task varies x2": dict(cost_task_sd=.30)}

def main(seed0):
    check()
    sections = {
        "DESIGNS (matched tasks, steps)": [(d, b, "", {}) for b in (12, 24, 36, 60) for d in DESIGNS],
        "DO THE TASKS TRIGGER THE ITEMS?": [(d, b, k, dict(tasks=k)) for k in ("matched", "own", "generic", "none")
                                            for d, b in (("A", 24), ("D", 60), ("E", 60))] + [
            ("A", 24, f"{k}, used in 5-30%", dict(tasks=k, world=dict(often_rate=(.05, .3)))) for k in ("matched", "own")],
        "MEASURE (does-nothing column: tokens load, nothing else changes)": [
            ("A", b, m, dict(measure=m, null="inert"))
            for b in (24, 60) for m in ("steps", "tokens", "pass", "net")],
        "TASKS x REPEATS": [("A", b, f"{b // (2 * r)} tasks x {r}", dict(reps=r)) for b in (24, 60) for r in (1, 2, 3)],
        "CHANGED ASSUMPTIONS": [(d, b, k, dict(world=c)) for k, c in CHANGES.items()
                                for d, b in (("A", 24), ("B", 60), ("C", 60), ("D", 60), ("E", 60))]}
    with ProcessPoolExecutor() as pool:
        for title, rows in sections.items():
            print(f"\n{title}\n{'':28}runs " + " ".join(f"{c:>10}" for c in COLS))
            for d, b, label, kw in rows:
                e = line(pool, seed0, d, b, label, **kw)
            if title.startswith("DESIGNS"):
                print("true share of users: net harmful %.0f%%, net helpful %.0f%%, more steps %.0f%%" % tuple(e[12:15, 0]))
                print("chance `setup` says more steps when the truth is +10-22%, +22-49%, +50% or more")
                for n in (8, 12, 18, 24, 36, 48, 60):
                    print(n, *(f"{a:6.1f}±{b:3.1f}" for a, b in cell(pool, World(), "A", n, seed0=seed0)[15:]))

if __name__ == "__main__":
    main(DEV if "--dev" in sys.argv else EVAL)
