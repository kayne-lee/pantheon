"""Held-out tournament comparing all four strategy families and Red Team stress tests.

Uses held-out seeds starting at 3,000,000 (never seen during tuning).
Runs three suites without modifying world.py:
  A. Original 9 SCENARIOS (with shared-draw session_loss bug fix)
  B. Red Team's 10 STRESS scenarios from stress.py
  C. Red Team's Patched Realistic World (unlabelled history/session logs,
     task-difficulty confounding, rare essential items, crowding, heavy tails)
Also reports paired per-user differences and net value over future task horizons.
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
import math
import time

import numpy as np

import world
from stress import STRESS
import s_items
import s_setup
import s_hybrid
import s_passive


@dataclass(frozen=True)
class PatchedConfig(world.Config):
    confound: float = 0.0
    essential: float = 0.0
    crowd: float = 0.0
    tail_df: float = 0.0
    unlabelled_history: bool = False
    unlabelled_session: bool = False


class PatchedUser(world.User):
    """Applies Red Team bug fixes and optional realism patches cleanly."""

    def __init__(self, cfg, seed):
        super().__init__(cfg, seed)
        self._hist_cache = None
        if getattr(cfg, "essential", 0.0):
            r_ess = np.random.default_rng([seed, 3])
            mask = (~self._always) & (r_ess.random(self.n) < cfg.essential)
            self._pass[mask] += 0.6

    def history(self, n=50):
        if self._hist_cache is None:
            out = [self._run(self._r, self.own_task(), self.all) for _ in range(50)]
            if getattr(self._cfg, "unlabelled_history", False):
                out = [replace(res, passed=None) for res in out]
            self._hist_cache = out
        return list(self._hist_cache[:max(0, min(n, 50))])

    def session(self, on):
        self.sessions += 1
        t = self.own_task()
        draw = self._r.random(self.n)
        self._session_loss += self._utility(t, self.all, draw) - self._utility(t, frozenset(on), draw)
        res = self._run(self._r, t, on)
        if getattr(self._cfg, "unlabelled_session", False):
            res = replace(res, passed=None)
        return res

    def table(self, pairs=100):
        return super().table(pairs=100)

    def _task(self, r, own):
        c = self._cfg
        rel = self._rel if own else self._rel * self._generic
        base, log = r.beta(c.beta, c.beta), r.normal(3, c.task_sd)
        conf = getattr(c, "confound", 0.0)
        if conf:
            rel = rel * math.exp(conf * (log - 3) / c.task_sd - conf**2 / 2)
        return world.Task(
            own, base, log, r.random(self.n) < rel,
            self._cost + r.normal(0, c.cost_task_sd, self.n),
            self._pass + r.normal(0, c.pass_task_sd, self.n),
        )

    def _eff_used(self, on_count):
        crowd = getattr(self._cfg, "crowd", 0.0)
        return self._cfg.used * math.exp(-crowd * on_count) if crowd else self._cfg.used

    def _run(self, r, t, on):
        m = self._mask(on)
        k = int(m.sum())
        used = t._relevant & m & (r.random(self.n) < self._eff_used(k))
        lg, p = self._means(t, used, k)
        tdf = getattr(self._cfg, "tail_df", 0.0)
        eps = self._cfg.noise * (r.standard_t(tdf) if tdf else r.normal())
        return world.Result(bool(r.random() < p), lg + eps, frozenset(np.flatnonzero(used).tolist()))

    def _utility(self, t, on, draw=None):
        m = self._mask(on)
        k = int(m.sum())
        d = self._r.random(self.n) if draw is None else draw
        lg, p = self._means(t, t._relevant & m & (d < self._eff_used(k)), k)
        return self._cfg.pass_value * p - lg


def score_patched(user, off, tasks=300):
    r = np.random.default_rng([user._seed, 2])
    keep = user.all - set(off)
    ideal = frozenset(np.flatnonzero(user._worth() > 0).tolist())
    ts = [(user._task(r, True), r.random(user.n)) for _ in range(tasks)]

    def mean(on):
        m = user._mask(on)
        k = int(m.sum())
        eff = user._eff_used(k)
        cost, ok = 0.0, 0.0
        for t, d in ts:
            lg, p = user._means(t, t._relevant & m & (d < eff), k)
            cost += lg
            ok += p
        return cost / tasks, ok / tasks

    (c0, p0), (c1, p1), (c2, p2) = mean(user.all), mean(keep), mean(ideal)
    v, w = user._cfg.pass_value, user._worth()
    return {
        "gain": v * (p1 - p0) - (c1 - c0),
        "ideal": v * (p2 - p0) - (c2 - c0),
        "cost": c1 - c0,
        "pass": p1 - p0,
        "runs": user.runs,
        "sessions": user.sessions,
        "session_loss": user._session_loss,
        "removed": len(set(off)),
        "good_removed": int(sum(w[i] > 0.02 for i in off)),
        "bad_found": int(sum(w[i] < -0.05 for i in off)),
        "bad_total": int((w < -0.05).sum()),
    }


ALL_STRATEGIES = {
    "remove_everything": world.remove_everything,
    "remove_unused": world.remove_unused,
    "current_plan": world.current_plan,
    **s_items.STRATEGIES,
    **s_setup.STRATEGIES,
    **s_hybrid.STRATEGIES,
    **s_passive.STRATEGIES,
}

BASE = PatchedConfig()
SOURCED = replace(BASE, cost_mean=0.07)

REALISTIC = {
    "real_sourced_p12": replace(SOURCED, confound=0.5, essential=0.15, unlabelled_history=True, unlabelled_session=True),
    "real_sourced_all": replace(SOURCED, confound=0.5, essential=0.15, crowd=0.02, tail_df=2.5, unlabelled_history=True, unlabelled_session=True),
    "real_middle_p12": replace(BASE, confound=0.5, essential=0.15, unlabelled_history=True, unlabelled_session=True),
    "real_good_p12": replace(BASE, pass_mean=0.10, cost_mean=0.05, confound=0.5, essential=0.15, unlabelled_history=True, unlabelled_session=True),
    "real_culprit_p12": replace(BASE, cost_mean=0.0, cost_sd=0.10, culprit=0.70, confound=0.5, essential=0.15, unlabelled_history=True, unlabelled_session=True),
    "real_mixed_p12": replace(BASE, cost_mean=0.07, cost_sd=0.40, pass_sd=0.15, confound=0.5, essential=0.15, unlabelled_history=True, unlabelled_session=True),
}


def _eval_one(args):
    sc_name, cfg, strat_name, users, seed0 = args
    fn = ALL_STRATEGIES[strat_name]
    rows = []
    for s in range(users):
        u = PatchedUser(cfg, seed0 + s)
        rows.append(score_patched(u, set(fn(u))))
    gains = np.array([x["gain"] for x in rows], float)
    ideals = np.array([x["ideal"] for x in rows], float)
    runs = np.array([x["runs"] for x in rows], float)
    sloss = np.array([x["session_loss"] for x in rows], float)
    return (sc_name, strat_name, {
        "gains": gains,
        "gain": float(gains.mean()),
        "se": float(gains.std(ddof=1) / math.sqrt(users)),
        "of_ideal": float(gains.sum() / max(ideals.sum(), 1e-9)),
        "worse": float((gains < -0.02).mean()),
        "runs": float(runs.mean()),
        "sessions": float(np.mean([x["sessions"] for x in rows])),
        "sloss": float(sloss.mean()),
        "goodcut": float(np.mean([x["good_removed"] for x in rows])),
        "badfound": float(sum(x["bad_found"] for x in rows) / max(sum(x["bad_total"] for x in rows), 1)),
        "net200": float((200.0 * gains - runs - sloss).mean()),
        "net500": float((500.0 * gains - runs - sloss).mean()),
    })


def run_suite(title, scenarios, strategies, users=200, seed0=1_000_000):
    jobs = [(sc, cfg, st, users, seed0) for sc, cfg in scenarios.items() for st in strategies]
    res = {}
    with ProcessPoolExecutor(max_workers=4) as ex:
        for sc, st, out in ex.map(_eval_one, jobs):
            res[(sc, st)] = out

    print(f"\n{'='*105}\n{title} (users={users}, seed0={seed0})\n{'='*105}")
    # Summary across scenarios in suite
    print(f"{'strategy':22}{'avgGain':>8}{'avg%Idl':>8}{'avgWrs':>7}{'maxWrs':>7}{'runs':>6}{'sess':>6}{'sloss':>7}{'net200':>8}{'net500':>8}{'gdCut':>6}{'badFnd':>7}")
    summary = []
    for st in strategies:
        ms = [res[(sc, st)] for sc in scenarios]
        row = (
            float(np.mean([m["gain"] for m in ms])),
            st,
            float(np.mean([m["of_ideal"] for m in ms])),
            float(np.mean([m["worse"] for m in ms])),
            float(np.max([m["worse"] for m in ms])),
            float(np.mean([m["runs"] for m in ms])),
            float(np.mean([m["sessions"] for m in ms])),
            float(np.mean([m["sloss"] for m in ms])),
            float(np.mean([m["net200"] for m in ms])),
            float(np.mean([m["net500"] for m in ms])),
            float(np.mean([m["goodcut"] for m in ms])),
            float(np.mean([m["badfound"] for m in ms])),
        )
        summary.append(row)
    summary.sort(reverse=True)
    for g, st, idl, wrs, mwrs, rn, ss, sl, n2, n5, gc, bf in summary:
        print(f"{st:22}{g:8.3f}{100*idl:7.1f}%{100*wrs:6.1f}%{100*mwrs:6.1f}%{rn:6.0f}{ss:6.0f}{sl:7.2f}{n2:8.1f}{n5:8.1f}{gc:6.2f}{100*bf:6.1f}%")
    return res


def print_per_scenario(res, scenarios, strategies):
    hdr = f"{'strategy':22}" + "".join(f"{sc[:11]:>12}" for sc in scenarios)
    print("\nPer-scenario gain (%ideal / worse%):")
    print(hdr)
    for st in strategies:
        cells = []
        for sc in scenarios:
            m = res[(sc, st)]
            cells.append(f"{m['gain']:5.2f}/{100*m['worse']:2.0f}w")
        print(f"{st:22}" + "".join(f"{c:>12}" for c in cells))


def print_paired(res, scenarios, a, b):
    diffs = np.concatenate([res[(sc, a)]["gains"] - res[(sc, b)]["gains"] for sc in scenarios])
    mean = diffs.mean()
    se = diffs.std(ddof=1) / math.sqrt(len(diffs))
    win = (diffs > 0.005).mean()
    lose = (diffs < -0.005).mean()
    print(f"  {a:20} vs {b:20}: diff = {mean:+.4f} ± {se:.4f} (z={mean/max(se,1e-9):+.1f}, win={100*win:.0f}% / lose={100*lose:.0f}%)")


if __name__ == "__main__":
    t0 = time.time()
    strat_names = list(ALL_STRATEGIES.keys())

    # Suite A: Original 9 scenarios
    orig_cfgs = {k: PatchedConfig(**v.__dict__) for k, v in world.SCENARIOS.items()}
    res_a = run_suite("SUITE A: ORIGINAL 9 SCENARIOS", orig_cfgs, strat_names, users=200, seed0=3_000_000)
    print_per_scenario(res_a, ["middle", "one_culprit", "good_setup", "bloated_setup", "heavy_setup", "clashing"], strat_names)

    # Suite B: Red Team's 10 STRESS scenarios
    stress_cfgs = {k: PatchedConfig(**v.__dict__) for k, v in STRESS.items()}
    res_b = run_suite("SUITE B: RED TEAM 10 STRESS SCENARIOS", stress_cfgs, strat_names, users=200, seed0=3_000_000)
    print_per_scenario(res_b, ["cost_as_sourced", "mixed_items", "pass_value_6", "scan_useless", "table_misleads", "rarely_triggered"], strat_names)

    # Suite C: Red Team Patched Realistic World (unlabelled logs + confound + essential)
    res_c = run_suite("SUITE C: RED TEAM PATCHED REALISTIC WORLD (unlabelled logs + confound + essential)", REALISTIC, strat_names, users=200, seed0=3_000_000)
    print_per_scenario(res_c, list(REALISTIC.keys()), strat_names)

    print("\n=== PAIRED HEAD-TO-HEAD ON SUITE C (PATCHED REALISTIC WORLD) ===")
    top = ["items_60", "items_30", "setup_60", "setup_30", "hybrid_60", "hybrid_30", "hybrid_table_30", "table_guess_rest", "daily_adaptive", "remove_everything"]
    for opp in top[1:]:
        print_paired(res_c, REALISTIC, "items_60", opp)
    print("--- At 30 runs ---")
    for opp in ["setup_30", "hybrid_30", "hybrid_table_30", "table_guess_rest", "daily_adaptive", "remove_everything"]:
        print_paired(res_c, REALISTIC, "items_30", opp)
    print("--- Sourced + all 4 patches (real_sourced_all) ---")
    for a, b in [("items_60", "setup_60"), ("items_60", "hybrid_60"), ("items_60", "hybrid_table_30"), ("items_60", "daily_adaptive"), ("items_30", "setup_30"), ("items_30", "hybrid_30"), ("items_30", "remove_everything")]:
        print_paired(res_c, {"real_sourced_all": REALISTIC["real_sourced_all"]}, a, b)

    print(f"\nDone in {time.time() - t0:.1f}s")
