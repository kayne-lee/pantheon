"""Item-by-item testing: shared-baseline leave-one-out on the user's own tasks.

Each paid run goes to the item with the highest one-step expected value of sample
information (EVSI) above the opportunity cost of opening a fresh task. All runs are
analyzed jointly by a hierarchical Bayesian linear model that shares setup-wide mean
information across items and shrinks noisy estimates so good setups are not harmed.
"""
import math

import numpy as np

# Priors grounded in ../plan-review/measurement.md, with a near-neutral mean worth
# (3 * 0.04 - 0.10 = +0.02) and wide shared-mean doubt so tested items adapt the prior
# up on good setups and down on bloated ones.
COST_MEAN, COST_SD, COST_DOUBT = 0.10, 0.25, 0.20
COST_NOISE, COST_TASK_EFF, COST_TASK_SD = 0.27**2, 0.15, 0.57
PASS_MEAN, PASS_SD, PASS_DOUBT = 0.04, 0.08, 0.06
PASS_NOISE, PASS_TASK_EFF, PASS_TASK_SD = 0.15, 0.13, 0.32
SCAN_MEAN, SCAN_SD = 0.04, 0.06      # empirical-Bayes slope on static scan (shrinks to 0 if useless)
PASS_VALUE = 3.0                     # exchange rate between pass rate and log steps
IDLE_COST = 0.002                    # cost of keeping an unused item installed
STOP = 2e-5                          # stop when expected per-run gain falls below this


def _norm_loss(mean, sd):
    """Expected value of learning an update of std `sd` on a decision with mean `mean`."""
    sd = np.maximum(sd, 1e-12)
    z = np.abs(mean) / sd
    tail = np.array([0.5 * math.erfc(v * 0.7071067811865475) for v in z])
    return sd * np.exp(-0.5 * z * z) * 0.3989422804014327 - np.abs(mean) * tail


def _fit_gp(used, y, task, mu0, prior, noise, task_eff_sd, task_sd):
    """Exact Bayesian linear regression with task intercepts and per-task effect spread."""
    m = used.shape[0]
    if m == 0:
        return mu0.copy(), prior.copy()
    same = (task[:, None] == task).astype(float)
    # Within-task covariance captures both shared task difficulty and per-task item effect spread;
    # the large constant (+100) profiles out the unknown overall baseline level without bias.
    k_task = (task_sd**2 + task_eff_sd**2 * (used @ used.T)) * same
    xp = used @ prior
    cov = xp @ used.T + k_task + noise * np.eye(m) + 100.0
    chol = np.linalg.cholesky(cov)
    v = np.linalg.solve(chol, xp)
    alpha = np.linalg.solve(chol.T, np.linalg.solve(chol, y - used @ mu0))
    return mu0 + xp.T @ alpha, prior - v.T @ v


def _strategy(budget, cut_margin=0.08):
    def strategy(user):
        n = user.n
        if n == 0:
            return set()

        # Use free history ONLY for usage frequency (ignores h.passed, safe if unlabelled).
        logs = user.history(50)
        seen = np.array([sum(i in log.used for log in logs) for i in range(n)], float)
        scan = user.scan()

        # Rank-1 scan term lets tested items learn whether static scan predicts cost here.
        mu0_c = np.full(n, COST_MEAN) + SCAN_MEAN * scan
        mu0_p = np.full(n, PASS_MEAN)
        c_prior = COST_SD**2 * np.eye(n) + COST_DOUBT**2 + SCAN_SD**2 * np.outer(scan, scan)
        p_prior = PASS_SD**2 * np.eye(n) + PASS_DOUBT**2

        rows = []
        base_seen = np.zeros(n)
        base_n = 0.0

        def often():
            """Posterior usage rate blending rare-item shrinkage with always-on frequency."""
            tot_s = seen + base_seen
            tot_n = float(len(logs) + base_n)
            p_rare = (tot_s + 0.85) / (tot_n + 24.0)
            p_alw = (tot_s + 0.5) / (tot_n + 1.0)
            rate = tot_s / tot_n if tot_n > 0 else np.zeros(n)
            w_alw = np.clip((rate - 0.15) / 0.20, 0.0, 1.0)
            return (1.0 - w_alw) * p_rare + w_alw * p_alw

        def fit():
            if rows:
                used = np.array([[i in r.used for i in range(n)] for _, r in rows], float)
                task_arr = np.array([k for k, _ in rows], int)
                steps = np.array([r.log_steps for _, r in rows], float)
                passed = np.array([float(r.passed) for _, r in rows], float)
            else:
                used = np.zeros((0, n))
                task_arr = np.zeros(0, int)
                steps = np.zeros(0)
                passed = np.zeros(0)
            cm, ccov = _fit_gp(used, steps, task_arr, mu0_c, c_prior, COST_NOISE, COST_TASK_EFF, COST_TASK_SD)
            pm, pcov = _fit_gp(used, passed, task_arr, mu0_p, p_prior, PASS_NOISE, PASS_TASK_EFF, PASS_TASK_SD)
            return cm, ccov, pm, pcov

        pair_c = 2.0 * COST_NOISE + COST_TASK_EFF**2
        pair_p = 2.0 * PASS_NOISE + PASS_TASK_EFF**2
        task_no = 0

        while user.runs < budget - 1:
            freq = often()
            cm, ccov, pm, pcov = fit()
            cv = np.maximum(np.diag(ccov), 1e-12)
            pv = np.maximum(np.diag(pcov), 1e-12)
            net_m = freq * (PASS_VALUE * pm - cm) - IDLE_COST

            # One-step EVSI (Knowledge Gradient): prioritizes items whose next run actually
            # reduces decision uncertainty, rather than looping on irreducible pass noise.
            tau = freq * np.sqrt(cv * cv / (cv + pair_c) + PASS_VALUE**2 * pv * pv / (pv + pair_p))
            evsi = _norm_loss(net_m, tau)

            # Exact fractional-knapsack rate of opening a fresh task (cost 1 baseline + expected
            # LOO runs). Skip low-value items on this task while higher-value items need runs.
            order = np.argsort(-evsi)
            new_rate = float((np.cumsum(freq[order] * evsi[order]) / (1.0 + np.cumsum(freq[order]))).max())
            if new_rate < STOP:
                break

            # Own tasks trigger specialized skills; running full setup first reveals which items
            # actually fired so every leave-one-out run produces a guaranteed contrast.
            task = user.own_task()
            base = user.run(task, user.all)
            rows.append((task_no, base))
            base_n += 1.0
            for i in base.used:
                base_seen[i] += 1.0

            thr = max(STOP, new_rate)
            for i in sorted(base.used, key=lambda i: -evsi[i]):
                if user.runs >= budget:
                    break
                # On the final remaining run a new task is impossible, so test any useful item.
                item_thr = STOP if user.runs == budget - 1 else thr
                if evsi[i] >= item_thr:
                    rows.append((task_no, user.run(task, user.all - {i})))
            task_no += 1

        freq = often()
        cm, ccov, pm, pcov = fit()
        net_m = freq * (PASS_VALUE * pm - cm) - IDLE_COST
        net_sd = freq * np.sqrt(np.maximum(np.diag(ccov), 0.0) + PASS_VALUE**2 * np.maximum(np.diag(pcov), 0.0))
        # Mild safety margin avoids coin-flip removals that hurt users with good setups.
        return {i for i in range(n) if net_m[i] < -cut_margin * net_sd[i]}

    return strategy


STRATEGIES = {
    "items_30": _strategy(30),
    "items_60": _strategy(60),
    "items_120": _strategy(120),
    "items_60_safe": _strategy(60, cut_margin=0.25),
}
