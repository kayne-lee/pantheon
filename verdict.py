"""Turn paired clean/full benchmark runs into an honest verdict.

Compares steps (turns) within each task via a paired t-test on log steps,
never judging on tokens alone. Reports pass rates and regressed tasks beside
the steps verdict, lists unused loaded items as not tested, requires a large
effect below 24 runs, and tightens alpha for each extra look.
"""
import math

LARGE_LOG_STEP_EFFECT = math.log(1.35)  # ~35% more steps (or ~26% fewer)


def _betacf(a, b, x):
    """Lentz's continued fraction for the regularized incomplete beta function."""
    eps = 3.0e-12
    fpmin = 1.0e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, 201):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def _betainc(a, b, x):
    """Regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def two_sided_t_pvalue(t_stat, df):
    """Exact two-sided p-value for Student's t distribution with `df` degrees of freedom."""
    if df <= 0:
        return 1.0
    if math.isinf(t_stat):
        return 0.0
    x = df / (df + t_stat * t_stat)
    return _betainc(df / 2.0, 0.5, x)


def alpha_for_look(look):
    """Two-sided alpha threshold tightened for repeated peeking (`look >= 1`)."""
    if look < 1:
        raise ValueError("look must be >= 1")
    if look == 1:
        return 0.05
    return 0.05 / (2 ** look)


def _steps(run):
    turns = run.get("turns")
    if isinstance(turns, (int, float)) and turns > 0:
        return float(turns)
    return None


def judge(pairs, *, loaded_items=None, look=1):
    """Evaluate paired (full, clean) task runs and return a structured verdict.

    Each element of `pairs` is a dict:
        {"task_id": str, "full": run_dict, "clean": run_dict}
    """
    alpha = alpha_for_look(look)
    diffs = []
    full_steps_list = []
    clean_steps_list = []
    graded_pairs = 0
    full_passed = 0
    clean_passed = 0
    worse_tasks = []
    better_tasks = []
    errors = 0
    used_skills = set()
    used_servers = set()

    for pair in pairs:
        task_id = pair.get("task_id", "unknown")
        full = pair.get("full") or {}
        clean = pair.get("clean") or {}

        for s in full.get("skills_called") or []:
            used_skills.add(s)
        for s in full.get("servers_called") or []:
            used_servers.add(s)

        if full.get("status") != "ok" or clean.get("status") != "ok":
            errors += 1
            continue

        f_steps = _steps(full)
        c_steps = _steps(clean)
        if f_steps is not None and c_steps is not None:
            diffs.append(math.log(f_steps) - math.log(c_steps))
            full_steps_list.append(f_steps)
            clean_steps_list.append(c_steps)

        fp = full.get("passed")
        cp = clean.get("passed")
        if isinstance(fp, bool) and isinstance(cp, bool):
            graded_pairs += 1
            if fp:
                full_passed += 1
            if cp:
                clean_passed += 1
            if cp and not fp:
                worse_tasks.append(task_id)
            elif fp and not cp:
                better_tasks.append(task_id)

    n_pairs = len(diffs)
    total_runs = 2 * n_pairs
    verdict = "can't tell"
    p_value = 1.0
    t_stat = 0.0
    mean_log_diff = 0.0
    step_change_pct = 0.0

    if n_pairs >= 2:
        mean_log_diff = sum(diffs) / n_pairs
        step_change_pct = (math.exp(mean_log_diff) - 1.0) * 100.0
        var = sum((d - mean_log_diff) ** 2 for d in diffs) / (n_pairs - 1)
        if var == 0.0:
            if mean_log_diff != 0.0:
                t_stat = math.copysign(math.inf, mean_log_diff)
                p_value = 0.0
        else:
            se = math.sqrt(var / n_pairs)
            t_stat = mean_log_diff / se
            p_value = two_sided_t_pvalue(t_stat, n_pairs - 1)

        large_enough = total_runs >= 24 or abs(mean_log_diff) >= LARGE_LOG_STEP_EFFECT
        if p_value < alpha and large_enough:
            verdict = "more steps" if mean_log_diff > 0 else "fewer steps"

    not_tested = []
    if loaded_items:
        for item in loaded_items:
            kind, name = item.get("kind"), item.get("name")
            if kind == "skill" and name not in used_skills:
                not_tested.append({"kind": kind, "name": name})
            elif kind == "mcp" and name not in used_servers:
                not_tested.append({"kind": kind, "name": name})

    return {
        "verdict": verdict,
        "pairs": n_pairs,
        "runs": total_runs,
        "error_pairs": errors,
        "look": look,
        "alpha": alpha,
        "mean_log_step_diff": round(mean_log_diff, 4),
        "step_change_pct": round(step_change_pct, 1),
        "mean_full_steps": round(sum(full_steps_list) / n_pairs, 2) if n_pairs else None,
        "mean_clean_steps": round(sum(clean_steps_list) / n_pairs, 2) if n_pairs else None,
        "t_stat": round(t_stat, 4) if math.isfinite(t_stat) else t_stat,
        "p_value": round(p_value, 6),
        "graded_pairs": graded_pairs,
        "full_passed": full_passed,
        "clean_passed": clean_passed,
        "worse_tasks": worse_tasks,
        "better_tasks": better_tasks,
        "not_tested": not_tested,
    }


def format_verdict(result):
    """Format a verdict dict as plain text. Never prints 'harmful' from steps alone."""
    lines = [
        f"Verdict: {result['verdict']} "
        f"({result['step_change_pct']:+.1f}% steps, p={result['p_value']:.4f}, "
        f"{result['pairs']} pairs / {result['runs']} runs, look {result['look']})"
    ]
    if result["mean_full_steps"] is not None:
        lines.append(
            f"Mean steps: {result['mean_full_steps']} with setup vs {result['mean_clean_steps']} clean"
        )
    if result["graded_pairs"]:
        lines.append(
            f"Tasks passed: {result['full_passed']}/{result['graded_pairs']} with setup vs "
            f"{result['clean_passed']}/{result['graded_pairs']} clean"
        )
    if result["worse_tasks"]:
        lines.append(f"Tasks that got worse: {', '.join(result['worse_tasks'])}")
    if result["better_tasks"]:
        lines.append(f"Tasks that got better: {', '.join(result['better_tasks'])}")
    if result["error_pairs"]:
        lines.append(f"Skipped pairs with errors: {result['error_pairs']}")
    if result["not_tested"]:
        names = ", ".join(f"{i['kind']}:{i['name']}" for i in result["not_tested"])
        lines.append(f"Not tested (never called in any task): {names}")
    return "\n".join(lines)
