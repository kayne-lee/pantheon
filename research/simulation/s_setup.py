"""Whole-setup-then-narrow-down strategies for finding harmful skills.

All strategies first compare the full setup against a clean baseline on the
user's own tasks and stop early if there is no clear harm; otherwise they
narrow down to the harmful items. Uses only public User methods (no table()
or session()) and handles unlabelled history logs (h.passed is None) safely.
"""
import math

import numpy as np


def setup_halving(u):
    """Plain halving baseline (usefulness.md): full vs clean, bisect, confirm."""
    if u.n == 0:
        return set()
    tasks = [u.own_task() for _ in range(6)]
    r_full = [u.run(t, u.all) for t in tasks]
    r_clean = [u.run(t, set()) for t in tasks]
    dc = float(np.mean([a.log_steps - b.log_steps for a, b in zip(r_full, r_clean)]))
    dp = float(np.mean([int(a.passed) - int(b.passed) for a, b in zip(r_full, r_clean)]))
    # Stop early if the full setup shows no clear net harm (downweight noisy pass diff).
    if dc - 0.5 * dp < 0.18:
        return set()

    # Maintain [base, base | cands] cost bracket so each round compares left vs right cleanly.
    cands = list(range(u.n))
    base = set()
    c_lo = float(np.mean([r.log_steps for r in r_clean]))
    c_hi = float(np.mean([r.log_steps for r in r_full]))
    while len(cands) > 1:
        mid = len(cands) // 2
        left, right = cands[:mid], cands[mid:]
        c_mid = float(np.mean([u.run(t, base | set(left)).log_steps for t in tasks]))
        if (c_mid - c_lo) >= (c_hi - c_mid):
            cands, c_hi = left, c_mid
        else:
            base, cands, c_lo = base | set(left), right, c_mid

    # Confirm the single suspect on fresh tasks before switching it off.
    culprit = cands[0]
    conf_tasks = [u.own_task() for _ in range(6)]
    r_on = [u.run(t, u.all) for t in conf_tasks]
    r_off = [u.run(t, u.all - {culprit}) for t in conf_tasks]
    cc = float(np.mean([a.log_steps - b.log_steps for a, b in zip(r_on, r_off)]))
    cp = float(np.mean([int(a.passed) - int(b.passed) for a, b in zip(r_on, r_off)]))
    return {culprit} if (cc - 0.5 * cp > 0.12) else set()


def _pick_off_portfolio(freq, mu_c, Cov_c, mu_p, Cov_p, w_pass=3.0, lam=0.52, idle_bonus=0.0015):
    """Select removal set maximizing risk-adjusted gain: E[G(off)] - lam * SD[G(off)].

    Using the full joint posterior covariance protects good_setup users from
    correlated false cuts across multiple marginal items while still capturing
    multiple true culprits once net harm is well established.
    """
    n = len(freq)
    g_ind = freq * (mu_c - w_pass * mu_p) + idle_bonus
    Cov_g = (Cov_c + (w_pass * w_pass) * Cov_p) * np.outer(freq, freq)
    eligible = [i for i in range(n) if g_ind[i] > 0.0]
    if not eligible:
        return set()

    in_s = np.zeros(n, bool)
    cur_mean = 0.0
    cur_var = 0.0
    cur_obj = 0.0

    # Greedy forward addition, then backward pruning of any now-unhelpful item.
    while True:
        best_i, best_obj = -1, cur_obj
        for i in eligible:
            if in_s[i]:
                continue
            cov_s = float(Cov_g[i, in_s].sum()) if in_s.any() else 0.0
            nv = max(0.0, cur_var + Cov_g[i, i] + 2.0 * cov_s)
            obj = (cur_mean + g_ind[i]) - lam * math.sqrt(nv)
            if obj > best_obj + 1e-9:
                best_obj, best_i = obj, i
        if best_i < 0:
            break
        cov_s = float(Cov_g[best_i, in_s].sum()) if in_s.any() else 0.0
        in_s[best_i] = True
        cur_mean += g_ind[best_i]
        cur_var = max(0.0, cur_var + Cov_g[best_i, best_i] + 2.0 * cov_s)
        cur_obj = best_obj

    while in_s.any():
        best_i, best_obj = -1, cur_obj
        for i in np.flatnonzero(in_s):
            cov_s = float(Cov_g[i, in_s].sum() - Cov_g[i, i])
            nv = max(0.0, cur_var - Cov_g[i, i] - 2.0 * cov_s)
            obj = (cur_mean - g_ind[i]) - lam * math.sqrt(nv)
            if obj > best_obj + 1e-9:
                best_obj, best_i = obj, int(i)
        if best_i < 0:
            break
        in_s[best_i] = False
        cur_mean -= g_ind[best_i]
        cur_var = max(0.0, cur_var - Cov_g[best_i, best_i] - 2.0 * float(Cov_g[best_i, in_s].sum()))
        cur_obj = best_obj

    return set(np.flatnonzero(in_s).tolist())


def _setup_group(u, budget, k_init, confirm_pairs):
    """Whole-setup gate -> EVOI complementary group splits -> Bayesian portfolio cut."""
    n = u.n
    if n == 0:
        return set()
    rng = np.random.default_rng(0)

    # Free pre-analysis: usage frequency only (ignores h.passed to stay safe if None/confounded).
    hist = u.history(50)
    counts = np.zeros(n, int)
    for h in hist:
        for i in h.used:
            counts[i] += 1
    freq = (counts + 0.5) / (len(hist) + 1.0)
    scan = u.scan()

    # Hierarchical Gaussian priors: shared user-level mean adapts to good vs bloated setups;
    # cost and pass are modeled separately because pass noise is ~20x higher relative to signal.
    ones = np.ones((n, 1), float)
    eye = np.eye(n, dtype=float)
    P0_c = np.linalg.inv((0.28 ** 2) * eye + (0.18 ** 2) * (ones @ ones.T))
    prior_c = 0.05 + 0.06 * scan
    P0_p = np.linalg.inv((0.08 ** 2) * eye + (0.06 ** 2) * (ones @ ones.T))
    prior_p = np.full(n, 0.03, float)

    # Exact within-task paired sufficient statistics (task fixed effects cancel cleanly).
    XtX = np.zeros((n, n), float)
    Xty_c = np.zeros(n, float)
    Xty_p = np.zeros(n, float)
    dcs, dps = [], []

    def add_pair(r1, r2):
        d = np.zeros(n, float)
        if r1.used:
            d[list(r1.used)] += 1.0
        if r2.used:
            d[list(r2.used)] -= 1.0
        if np.any(d):
            nonlocal XtX, Xty_c, Xty_p
            XtX += 0.5 * np.outer(d, d)
            Xty_c += 0.5 * d * (r1.log_steps - r2.log_steps)
            Xty_p += 0.5 * d * (float(r1.passed) - float(r2.passed))

    # Phase 1: Whole-setup check (full vs clean on user's own tasks).
    for _ in range(k_init):
        if u.runs + 2 > budget:
            break
        t = u.own_task()
        rf = u.run(t, u.all)
        if not rf.used:
            # Skip clean run when nothing loaded: no item effect occurred on this task.
            dcs.append(0.0)
            dps.append(0.0)
            continue
        rc = u.run(t, set())
        dcs.append(rf.log_steps - rc.log_steps)
        dps.append(int(rf.passed) - int(rc.passed))
        add_pair(rf, rc)

    # Whole-setup gate: stop early when the setup as a whole shows no clear harm.
    if not dcs or (float(np.mean(dcs)) - 0.45 * float(np.mean(dps)) < 0.05):
        return set()

    def fit():
        inv_sc2, inv_sp2 = 1.0 / 0.09, 1.0 / 0.16
        Cov_c = np.linalg.inv(P0_c + XtX * inv_sc2)
        mu_c = Cov_c @ (P0_c @ prior_c + Xty_c * inv_sc2)
        Cov_p = np.linalg.inv(P0_p + XtX * inv_sp2)
        mu_p = Cov_p @ (P0_p @ prior_p + Xty_p * inv_sp2)
        return mu_c, Cov_c, mu_p, Cov_p

    # Phase 2: Adaptive complementary group splits (S vs active - S) on fresh own tasks.
    # Complementary pairs test both halves at once and average down task-level effect variance.
    narrow_budget = budget - 2 * confirm_pairs
    inv_sqrt2 = 1.0 / math.sqrt(2.0)
    w_pass = 3.0

    while u.runs + 2 <= narrow_budget:
        mu_c, Cov_c, mu_p, Cov_p = fit()
        h = mu_c - w_pass * mu_p + (0.0015 / freq)
        sd = np.sqrt(np.maximum(np.diag(Cov_c) + (w_pass ** 2) * np.diag(Cov_p), 1e-9))
        z = h / sd
        # Focus variance reduction on high-frequency items near the keep/cut boundary.
        w = (freq ** 2) * np.exp(-0.5 * np.minimum(z ** 2, 16.0) / 2.25)
        if w.sum() < 1e-12:
            w = freq ** 2

        # Exclude already-confirmed culprits so their task variance/clash stops polluting splits.
        pruned = (z > 2.2) & (np.diag(XtX) >= 2.0)
        active = ~pruned if (~pruned).any() else np.ones(n, bool)
        act_idx = np.flatnonzero(active)
        order = act_idx[np.argsort(-(w * active)[act_idx])]

        M = (rng.random((28, n)) < 0.5) & active
        M[0] = False
        M[0, order[0::2]] = True
        M[1] = False
        M[1, order[:1]] = True
        sign = np.where(active, np.where(M, 1.0, -1.0), 0.0)
        V = sign * (freq * inv_sqrt2)
        CV_c = V @ Cov_c
        CV_p = V @ Cov_p
        scores = (
            ((CV_c * CV_c) @ w) / (0.09 + np.sum(V * CV_c, axis=1))
            + (w_pass ** 2) * (((CV_p * CV_p) @ w) / (0.16 + np.sum(V * CV_p, axis=1)))
        )
        bi = int(np.argmax(scores))
        S1 = set(np.flatnonzero(M[bi]).tolist())
        S2 = set(np.flatnonzero(active & (~M[bi])).tolist())

        t = u.own_task()
        add_pair(u.run(t, S1), u.run(t, S2))

    # Phase 3: Direct confirmation (full vs proposed keep set) fed back into the model.
    if confirm_pairs > 0 and u.runs + 2 <= budget:
        mu_c, Cov_c, mu_p, Cov_p = fit()
        off_cand = _pick_off_portfolio(freq, mu_c, Cov_c, mu_p, Cov_p)
        if off_cand:
            keep_cand = u.all - off_cand
            for _ in range(confirm_pairs):
                if u.runs + 2 > budget:
                    break
                t = u.own_task()
                add_pair(u.run(t, u.all), u.run(t, keep_cand))

    mu_c, Cov_c, mu_p, Cov_p = fit()
    return _pick_off_portfolio(freq, mu_c, Cov_c, mu_p, Cov_p)


def setup_30(u):
    return _setup_group(u, budget=34, k_init=5, confirm_pairs=1)


def setup_60(u):
    return _setup_group(u, budget=68, k_init=6, confirm_pairs=2)


def setup_120(u):
    return _setup_group(u, budget=136, k_init=8, confirm_pairs=3)


STRATEGIES = {
    "setup_halving": setup_halving,
    "setup_30": setup_30,
    "setup_60": setup_60,
    "setup_120": setup_120,
}
