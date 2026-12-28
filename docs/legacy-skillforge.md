# Legacy: skillForge (distilled preservation document)

> Distilled from **`skillForge`** — https://github.com/kayne-lee/skillForge — archived into
> **`pantheon`** in **Dec 2026** ahead of archiving the original repository.
>
> This document preserves skillForge's motivation, empirical claims and their sources,
> evaluation methodology, Monte Carlo Shapley attribution design, skill/task specs, data
> model, system architecture, security model, CI and PR-gating templates, prior art, and
> roadmap. Numbers, field names, formulas, thresholds, and paper/project names below are
> taken directly from the source repository.

---

## 0. Provenance and repository state at archiving (read this first)

At the time of consolidation, `skillForge` consisted of **design documents and templates only**:

- Git history: a single commit on `main` (`5ad56fa Init`). No other branches or stashes.
- Present files: `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `LICENSE`
  (MIT), `Makefile`, `docker-compose.yml`, `.gitignore`, `docs/` (`SHAPLEY.md`,
  `ARCHITECTURE.md`, `DATA_MODEL.md`, `SKILL_SPEC.md`, `PRIOR_ART.md`, `ROADMAP.md`,
  `EVALUATION.md`), `templates/` (`README.md`, `skill-eval.yml`), and `.github/`
  (`workflows/ci.yml`, `PULL_REQUEST_TEMPLATE.md`, and issue templates `bug_report.yml`,
  `measurement_dispute.yml`, `task_proposal.yml`).
- **Not present:** the `api/`, `web/`, `harnesses/`, `tasks/`, `tests/`, or `.env.example`
  paths referenced by the `Makefile`, `docker-compose.yml`, `ci.yml`, and docs. None of the
  Python (`skillforge`) package, CLI (`skillforge gate`, `python -m skillforge.cli ...`),
  worker, or web UI was implemented in the repo.
- **Roadmap status:** every checkbox in `README.md` ("Status") and `docs/ROADMAP.md` was
  unchecked (`[ ]`).
- **Results status:** the `README.md` results table was an explicit placeholder
  (`_pending_`), under the project's hard rule: *"This table gets filled with real numbers
  from a real run, or it does not get filled at all. Do not ship this repo with invented
  figures."* Nothing in skillForge's own `Results` table was ever measured by skillForge.

**How to read numbers in this document:**
1. **External empirical claims** come from prior work cited by skillForge (primarily
   **SkillsBench** and the **ETH Zurich context-file study**) — not from skillForge runs.
2. **Design parameters / defaults / gates** are values chosen by skillForge's specs (e.g.,
   `k = 5`, `B = 10,000`, `--tolerance-pp 2.0`, `budget_usd: 5.00`).
3. **Illustrative examples** (e.g., the 6-skill Shapley breakdown summing to `+13.2pp`) are
   mock UI numbers used to explain the display format — **not measured results**.
4. **Cost estimates** are rough order-of-magnitude planning arithmetic from `EVALUATION.md`.

skillForge's tagline was: **"A registry for agent skills where every skill ships with a
measured uplift number."** Its ethos: *"Everyone is writing agent skills. Almost nobody knows
whether their skill actually helps."* And unlike author-run benchmarks, it committed to
reporting when a skill makes an agent **worse** — *"the number nobody else is incentivized to
publish."*

---

## 1. Problem, motivation, and empirical claims

Since the **Agent Skills open standard** landed, skill authoring exploded while skill quality
measurement did not keep up. skillForge summarized the published research as four blunt
findings:

1. **Average uplift is modest and high-variance.** Skills lift pass rates by roughly
   **+16 percentage points (pp) on average**, but with high variance across model and
   harness combinations. A single headline number for a skill is misleading.
2. **Skills can actively hurt.** In **SkillsBench**, the worst measured case dropped
   performance by **39.3 percentage points** (`README.md`; described elsewhere in the docs
   as "nearly 40 percentage points" / "nearly 40pp"), because the base model already knew
   the task and the skill got in the way.
3. **More skills is not better.** Benefit peaks at roughly **2 to 3 loaded skills**, then
   falls as **context bloat** / context dilution sets in.
4. **Skills rot silently.** A skill tuned for one model version can quietly lose ground on
   the next model release, and nothing alerts the author.

An additional sanity check cited in `PRIOR_ART.md`: the **ETH Zurich context-file study**
found developer-written context files improved agent task completion by **only about 4%**.

The four practical questions a skill author or consumer actually has:

1. Does this skill help *on my model*, or only on the author's?
2. Does it still help now that I already have four other skills loaded?
3. Which of my loaded skills is dragging me down?
4. Did my last edit make it better, or did I just make it longer?

skillForge's planned seven core capabilities (`README.md`):

| Capability | Description |
|---|---|
| **Submit** | Push a `SKILL.md` to the registry. It gets versioned and queued. |
| **Measure** | Paired evaluation: every task runs with and without the skill, `k` times, in isolated containers. |
| **Report** | A skill card with uplift, confidence intervals, a per-model matrix, and a **"where this hurts"** section listing the tasks it degraded. |
| **Attribute** | For a bundle of skills, a Monte Carlo Shapley estimate of each skill's marginal contribution. Find the skill that is costing you points. |
| **Watch** | Re-run the suite when a new model ships. Get alerted when a skill regresses. |
| **Gate** | A GitHub Action that fails the PR if a skill edit reduces measured uplift. |
| **Evolve** | A critic agent reads failing traces, proposes an edit, and the system A/B tests the new generation against its parent. Winners get promoted. Every edge in the skill lineage graph carries a measured delta. |

skillForge's four self-declared differentiators (the gap it targeted):

1. **Comparable numbers** — same suite, same harness, same statistical procedure, so skill A
   and skill B can be compared side by side rather than against their own authors' tests.
2. **Marginal, not standalone** — Shapley attribution inside a bundle, which existing tools
   do not report.
3. **Continuous** — re-measurement when new models ship, making skill rot visible.
4. **Adversarial** — explicit reporting of the tasks where a skill degrades performance.

---

## 2. Prior art and citations named in the repo

`docs/PRIOR_ART.md` named the following works/projects (the repo gave **names and findings
only — no URLs, DOIs, or arXiv IDs**, so none are invented here):

### Benchmarks and studies

- **SkillsBench** — "The first large-scale benchmark measuring whether agent skills actually
  improve performance":
  - Scale: **84 tasks**, **11 domains**, thousands of agent runs, multiple harnesses and
    models.
  - Findings skillForge took as given:
    - Skills lift pass rates by roughly **+16pp** on average, with high variance across
      model and harness configurations.
    - Skills can degrade performance substantially (worst measured case **39.3pp** in
      README / "nearly 40 percentage points" in `PRIOR_ART.md`).
    - Benefit peaks at a small number of loaded skills (**~2–3**) and declines with context
      bloat.
    - Skills help most where success depends on **procedures and conventions**, least where
      the base model **already has the knowledge** ("Skills close procedural gaps, not
      knowledge gaps").
  - skillForge planned to use **SkillsBench-derived tasks as its initial suite**
    (`skillsbench-lite`) rather than inventing one: *"A benchmark you invented yourself is a
    benchmark nobody trusts."*
- **ETH Zurich context-file study** — developer-written context files improved agent task
  completion by only **~4%**, used as a sanity check against optimistic priors.

### Tooling

- **Anthropic `skill-creator`** — has **create, eval, improve, and benchmark** modes. Runs
  evals in parallel with **isolated agents to avoid context bleed**, and uses **blinded
  comparator agents** to A/B two skill versions without the judge knowing which is which.
  - skillForge explicitly **borrowed the blinding design directly** and praised it as
    "genuinely good" for local, single-author testing.
  - Limitation: numbers are **local and not comparable across authors**. Every author
    writes their own evals, so skill A's `+20%` and skill B's `+15%` are measured against
    different yardsticks.
- **LangChain skill evaluation** — published heuristics for evaluating skills on coding
  agents: **task completion**, **partial credit across steps**, and **efficiency in turns
  and wall clock**. skillForge noted the partial-credit idea informed its repetition-based
  pass rate (a continuous `[0, 1]` pass rate over `k` runs rather than a single boolean).

### Research

- **SkillOpt (Microsoft Research)** — treats skills as **trainable parameters** and optimizes
  them, reporting large gains across benchmarks, models, and harnesses, including **transfer
  across harnesses**.
  - Relationship: adjacent but orthogonal and composable — *"SkillOpt makes a skill better,
    SkillForge tells you whether a skill is better."* Automatic skill optimization beyond
    the critic loop was explicitly out of scope for skillForge.
- **SkillFlow** — skill **retrieval and selection**. Shows that downstream gains depend
  heavily on **library coverage**, and that a **poor retrieval layer produces no significant
  improvement at all**.
  - Takeaway: skill selection is a first-class problem, which is why **bundle-level
    attribution** matters rather than only per-skill standalone scores.

### Summary prior-art table (from `README.md`, enriched with `PRIOR_ART.md`)

| Existing work | What it gives you | What it does not |
|---|---|---|
| Anthropic `skill-creator` eval and benchmark modes | Local, single-author testing with parallel isolated agents (no context bleed) and blinded comparators | Numbers are local and not comparable across authors (different yardsticks) |
| SkillsBench (84 tasks, 11 domains) | A rigorous one-off benchmark of skills in general (+16pp mean uplift, -39.3pp worst case, ~2–3 skill peak) | Not a live service; your skill is not in it; no continuous re-measurement |
| SkillOpt (Microsoft Research) | Optimizing skills as trainable parameters, with cross-model/harness transfer | Not a registry, not a measurement layer for community skills |
| SkillFlow | Skill retrieval and selection (gains depend on library coverage and retrieval quality) | Assumes the library is already good; does not attribute marginal bundle credit |
| ETH Zurich context-file study | Sanity-check empirical result (~4% completion gain from developer context files) | A study, not a registry or per-skill attribution service |
| LangChain skill evaluation | Heuristics: task completion, partial credit across steps, turn/wall-clock efficiency | Heuristic guidance, not paired cross-author uplift with CIs |

### Honest risk assessment recorded in `PRIOR_ART.md`

skillForge acknowledged that **Anthropic could ship a hosted, shared skill registry with
benchmarks attached at any time**, which would subsume differentiators **1 (comparable
numbers), 3 (continuous re-measurement), and 4 (adversarial reporting)**. It judged
**point 2 — Shapley attribution over bundles — to be the part that is genuinely novel and
most worth defending**.

---

## 3. Evaluation methodology (`docs/EVALUATION.md` and related docs)

skillForge's stated standard: *"A registry that publishes confident numbers derived from
sloppy statistics is worse than no registry, because people would actually act on it."*

### 3.1 Unit of measurement

An **eval cell** is the tuple:

```
(task, model, harness, condition, seed, repetition)
```

where `condition` is a specific skill bundle, and the **empty bundle is the baseline**.
(In the `runs` SQL table, `condition` is stored as `bundle_id` and each individual rollout
stores a boolean `passed`.)

A **comparison** is a set of **paired cells that differ only in `condition`**.

### 3.2 Pairing

- Every task is run under both conditions (skill loaded vs. baseline absent) with the **same
  model, harness, and task seed**.
- Report the **per-task delta**, not two independent means:

```
d_i = pass_rate(task_i | skill) - pass_rate(task_i | baseline)
```

- The reported headline statistic is the **mean paired delta, in percentage points (pp)**.
- Why: task difficulty varies enormously and its variance swamps the skill effect in an
  unpaired comparison. Pairing cancels task difficulty variance, which is what makes a
  **student-sized compute budget** viable.

### 3.3 Repetition

- Agent runs are non-deterministic: **`n = 1` is noise**.
- Each cell is run **`k` times**; `k` is a config parameter with **default `k = 5`**, and the
  sequential test decides whether to spend more repetitions/runs.
- `pass_rate(task_i | condition)` is therefore a value in **`[0, 1]`**, not a boolean. This
  captures **"the skill made success more reliable"** even when it did not flip a failure
  into a success — and reliability is often the actual benefit of a skill.

### 3.4 Confidence intervals: bootstrap over tasks, not runs

- **Bootstrap over tasks, not over runs.** The population being generalized to is *"tasks
  like these,"* not *"reruns of these exact tasks."* Resampling runs gives a *"tight,
  confident, wrong interval"*; resampling tasks gives an honest one.
- Procedure and parameters:

```
for b in 1..B:
    sample tasks with replacement
    compute mean paired delta on the resample
report the 2.5th and 97.5th percentiles
```

- **`B = 10,000`** bootstrap resamples; **95% CI** (`ci_low_pp`, `ci_high_pp`).
- The interval must **always** be reported next to the point estimate: *"A skill card that
  shows `+12.4pp` without an interval is a skill card that is lying by omission."*

### 3.5 Sequential testing and early stopping

Most comparisons are decided long before budget is exhausted — *"Skills that do nothing look
like they do nothing after 30 paired runs."* After each batch of paired runs, evaluate three
decision outcomes (plus a fourth reported verdict in the schema, `harmful`):

- **Decided helpful** — the interval **excludes zero on the positive side** AND the effect
  **exceeds the minimum practical effect size**. **Stop.**
- **Decided negligible** — the interval is **tight and contained within the practical
  equivalence bounds**. **Stop**, and publish **"no significant uplift"** (treated as a real,
  publishable result).
- **Undecided** — continue, **up to the budget cap**.
- Reported verdict enum in `uplift.decided` (and on skill cards): **`helpful` | `negligible` |
  `harmful` | `undecided`**. (Analysis-layer wording in `ARCHITECTURE.md` is
  `decide / continue / abandon`.)

**Alpha-spending requirement:** use an **alpha-spending function** so repeated peeking does
not inflate the false positive rate. Naive repeated significance testing at `p < 0.05` after
every batch will produce a "significant" result for a useless skill with near certainty if
you peek often enough.

### 3.6 Multiple comparisons

- The registry runs many skills against many tasks; without correction it publishes noise.
- Adjust p-values across the **family of tests within a submission** using
  **Benjamini–Hochberg**, controlling **false discovery rate (FDR)** rather than family-wise
  error rate (FWER), because *"the cost of a missed real effect is not catastrophic here."*
- Stored as `uplift.p_adj` (`numeric(8,6)`).
- **Always report effect size alongside every p-value**: statistical significance on a
  **`+0.4pp`** effect *"is a fact about your sample size, not a reason to install anything."*

### 3.7 Minimum practical effect (MPE) and cost/token accounting

- Define the **minimum practical effect (MPE)** **before running anything**.
- A skill that produces a real but tiny uplift while adding **2,000 tokens** to every prompt
  is **not a good skill**.
- Report **uplift per 1,000 tokens of context added** (`delta_per_1k_tok`) alongside raw
  uplift (`delta_pp`), using `skill_versions.token_count` as the context-cost denominator.
- Concrete ranking example from `SKILL_SPEC.md`: a skill that buys **`+3pp` for 2,000 tokens**
  is ranked **below** one that buys **`+2pp` for 200 tokens**.

### 3.8 Reporting harm ("where this hurts") — non-negotiable

- Every skill card **must** include a **"where this hurts"** section: the tasks on which the
  paired delta was negative, **with traces**.
- Stated rationale: skills have been measured degrading performance by **nearly 40pp** (39.3pp)
  on tasks the base model already handled well; a registry that only surfaces the mean hides
  the single most actionable finding.
- It **cannot be disabled or suppressed** (`SKILL_SPEC.md`, `CONTRIBUTING.md`). PRs or
  submissions attempting to disable it are rejected outright.
- Backed by the `task_regressions` table (`delta_pp` negative, `example_trace`).

### 3.9 Model × harness matrix

- **Do not report a single number.** Skill efficacy varies substantially across model and
  harness combinations; a skill tuned on one frontier model may do nothing on a small one.
  Uplift depends on the **harness as much as the model**.
- A skill card reports a **grid (matrix)** over models × harnesses.
- Cells that have **not been measured are blank — not zero, and not interpolated**.

### 3.10 Guarding against overfitting and contamination (`dev`/`test` split)

Because the critic loop mutates skills to improve measured performance, optimizing and
reporting on the same tasks would make the reported number meaningless.

- Split the task suite into **`dev`** and **`test`**.
- The **critic agent sees only `dev` traces and `dev` scores**.
- **Every published number comes from `test`** (held-out).
- The split is **fixed and committed to the repo**, never regenerated. A task's `split`
  assignment **never changes once assigned**; moving a task between splits **invalidates
  every published number that used it**.
- `uplift` rows carry `split` in their primary key `(skill_version_id, model, harness, split)`.
- **Report `dev` uplift vs. `test` uplift side by side**: if a skill's `dev` uplift is large
  and its `test` uplift is not, that gap is itself reported as an interesting finding
  (overfitting signal).

### 3.11 Grading, judge blinding, and judge calibration

Two grading paths (`verifier` column: `'programmatic'` or `'judge'`):

1. **Programmatic (strongly preferred / mandatory where possible).**
   - Task ships a verifier script (`verify.sh` returning exit `0` on pass, non-zero on fail).
     Deterministic, cheap; *"Any task that can be graded this way must be."*
   - **Verifier runs outside and is never reachable from inside the agent container.**
     *"If your task requires the agent to run the tests itself, it is not a valid task here."*
   - Grading runs **after the container exits**, on a **fresh copy of the fixture with the
     agent's diff applied**. The agent never has write access to the verifier (*"A skill
     cannot instruct an agent to edit its own exam"*).
2. **Blinded judge (only when a deterministic check is genuinely impossible).**
   - Compares two outputs **without being told which condition produced which**; **order is
     randomized per comparison**.
   - **Judge calibration / audit:** a held-out calibration set of **programmatically
     gradable tasks** is passed through the judge to measure its **agreement rate with
     ground truth**. That agreement rate is **published alongside every judge-graded
     result** (and tasks carry the judge's calibration score). **Any judge below the
     agreement threshold is not used.**
   - Known pitfall (**judge bias**): judges favor **longer, more confident outputs** — exactly
     the failure mode a **verbose skill** would exploit to game grading. Blinding, randomized
     order, and the ground-truth agreement audit are the countermeasures.

### 3.12 Task signal quality (baseline pass-rate band)

- A new task requires: a content-addressed **fixture** (starting state), a **prompt**, a
  **verifier** (`verify.sh` / programmatic preferred), and a permanent **`split`**
  assignment (`dev` or `test`). Task metadata lives in `task.yaml` (prompt, domain, split,
  verifier type, timeout).
- **Baseline it before submitting it** (issue template specifies baseline pass rate over
  **5 runs**): a task the base model passes **100%** of the time and one it passes **0%** of
  the time **both carry zero signal about skills**. The useful band is **the middle**.
- Rationale from `SKILL_SPEC.md` / research: run the baseline before writing the skill; the
  worst regressions come from skills written for tasks the model already handled.

### 3.13 Cost accounting, caching, and model budget defaults

Rough order-of-magnitude cost estimate for **one skill submission, one model, one harness**
(`docs/EVALUATION.md`):

```
tasks (40) x conditions (2) x repetitions (5) = 400 rollouts
minus baseline cache hits (~50%)              = ~200 paid rollouts
with sequential early stopping                = ~100 to 140 paid rollouts
```

- **Baseline caching is the affordability keystone.** The no-skill baseline for a given
  `(task, model, harness, seed)` is computed **once** and **reused forever** across every
  future skill submission. The same caching applies to any
  `(task, model, harness, bundle_hash, seed)` cell.
- **Default to small/cheap models** (examples use `haiku` and `sonnet`, quickstart defaults to
  `models=haiku,sonnet`). Running a frontier model for every submission is unaffordable, so
  **frontier-model measurement is an explicit, budgeted opt-in**.
- Hard per-submission dollar cap via `budget_usd` (example `5.00`); evaluation stops when the
  cap is hit and publishes whatever the intervals are, labeled as such.
- Aspirational research hypothesis noted in `EVALUATION.md`: *"a smaller model with a good
  skill can outperform a larger model without one. If that reproduces here, the cheap-model
  default becomes a feature rather than a compromise."*

---

## 4. Bundle attribution: Monte Carlo Shapley (`docs/SHAPLEY.md`)

### 4.1 Why standalone uplift is the wrong metric

Skills interact through two mechanisms pulling in opposite directions:

- **Complementarity** — e.g., a skill teaching a file format and a skill teaching a workflow
  compound.
- **Interference** — every loaded skill consumes context. Past roughly **2 to 3 skills**, the
  marginal skill can cost more in **context dilution** than it contributes in guidance, and
  measured benefit falls.

Therefore *"does skill S help?"* is ill-posed. The well-posed question is:

> What does skill S contribute **to the bundle it is actually loaded in**?

### 4.2 The coalition value function

Fix a **task suite, a model, and a harness**. For a coalition `C` (a set of skills):

```
v(C) = mean paired pass rate over the suite with exactly the skills in C loaded
v({}) = the cached no-skill baseline
```

`v` is expensive: every distinct `C` not already cached costs a batch of agent rollouts.

### 4.3 The Shapley value and its axioms

For a bundle `N` of skills, skill `i`'s Shapley value is:

```
phi_i = sum over C subset of N\{i}:
            [ |C|! (|N|-|C|-1)! / |N|! ] * ( v(C union {i}) - v(C) )
```

It is the **unique attribution** satisfying four axioms:

1. **Efficiency** — the contributions sum to total bundle uplift:
   `sum_i phi_i = v(N) - v({})`.
2. **Symmetry**.
3. **Null-player**.
4. **Additivity**.

**Efficiency is the honesty property:** attributions must add up to the bundle's total
measured uplift. *"No skill can be blamed for damage the bundle did not actually take."* It
also justifies concrete statements like *"this skill is costing you 6 points."*

### 4.4 Why exact computation is infeasible

Exact computation requires evaluating **`2^n` coalitions**, each costing hundreds of agent
rollouts:

- For an **`n = 6`** skill bundle: `2^6 = 64` coalitions.
- At **40 tasks × 5 repetitions = 200 rollouts per coalition**: `64 × 200 = 12,800` rollouts
  for **a single bundle**.

### 4.5 Permutation (Monte Carlo) estimator

The Shapley value equals the expected marginal contribution over a uniformly random
permutation `pi` of the skills:

```
phi_i = E_pi [ v(P_i^pi union {i}) - v(P_i^pi) ]
```

where `P_i^pi` is the set of skills **preceding `i`** in permutation `pi`.

Algorithm:

```
sample m permutations
for each permutation:
    walk the prefix, evaluating v incrementally
    record each skill's marginal contribution at its position
average per skill
```

**Key efficiency property:** a **single permutation of `n` skills** yields a marginal
contribution for **every** skill from just **`n + 1` coalition evaluations** (evaluating the
empty prefix plus each of the `n` growing prefixes, reusing each prefix value for the next
step's `v(P_i^pi union {i}) - v(P_i^pi)` difference).

### 4.6 Variance reduction — three levers, in order of value

1. **Antithetic sampling** — for every sampled permutation `pi`, also evaluate its
   **reverse** permutation. The two estimates are **negatively correlated**, so their paired
   average has substantially lower variance than two independent draws.
2. **Coalition caching** — coalitions recur constantly across permutations. Cache `v(C)` by
   the **content hash of the bundle** (`bundle_hash`, and ultimately `runs.cell_hash`).
   *"On a mature registry this is where most of the savings come from."*
3. **Stratification by coalition size** — marginal contributions vary systematically with
   `|C|` (interference kicks in at larger coalition sizes). Stratify sampling so both small
   and large coalitions are adequately sampled rather than leaving sizes to chance.

### 4.7 Stopping rule and reporting requirements

Track the **standard error (`se_pp`)** of each `phi_i` across sampled permutations. Stop when
**either**:

- **every `phi_i` has a confidence interval narrower than the reporting threshold**, **or**
- **the run budget is exhausted** — in which case **publish the intervals as they stand and
  explicitly say the budget ran out**.

**Always publish `m`, the number of permutations sampled** (stored in `shapley.permutations`),
alongside `phi_pp` and `se_pp`. *"An attribution without its sample count is not a result."*

### 4.8 Illustrative UI output (mock example from `SHAPLEY.md` — not measured data)

```
Bundle: 6 skills          pass rate 61.2%   (baseline 48.0%, uplift +13.2pp)

  pdf-extraction        +8.1pp  [+5.9, +10.3]
  sql-conventions       +6.4pp  [+4.1,  +8.7]
  test-first            +2.9pp  [+0.8,  +5.0]
  git-hygiene           +0.4pp  [-1.9,  +2.7]   no measurable contribution
  verbose-explainer     -1.1pp  [-3.4,  +1.2]   no measurable contribution
  pdf-formatting        -3.5pp  [-5.8,  -1.2]   REMOVE: negative contribution
                       -------
                       +13.2pp  (sums to bundle uplift, by efficiency)
```

Note how the example separates **statistically indistinguishable from zero**
(`git-hygiene` `+0.4pp [-1.9, +2.7]` and `verbose-explainer` `-1.1pp [-3.4, +1.2]` → "no
measurable contribution") from a **statistically supported negative contributor**
(`pdf-formatting` `-3.5pp [-5.8, -1.2]` → "REMOVE: negative contribution"). The UI labels sum
to `+13.2pp` by efficiency. skillForge called this bottom line *"the product. Nobody else can
produce it."*

### 4.9 Known limitations stated up front

1. **Noisy value function / interval composition:** `v` is a noisy estimate from a finite
   number of stochastic rollouts. The reported intervals account for **permutation sampling
   error**; they should **also account for rollout noise**. Composing the two via **nested
   bootstrap** is acknowledged as **expensive and "currently approximated"** in the design.
2. **Relative to a task distribution:** a skill with a negative Shapley value on a given
   suite is **not a bad skill in general**. The skill card must state this explicitly.
3. **Order effects inside the context window:** skills are loaded in an order and a model may
   attend to them unequally. The coalition value function treats a bundle as an unordered
   **set**, which is an approximation. Mitigation: **randomize skill order within each
   rollout** so the approximation is honest rather than hiding order effects. Order is
   deliberately not a column in the schema.

### 4.10 The efficiency invariant as a CI test

`DATA_MODEL.md` and `.github/workflows/ci.yml` require testing the efficiency axiom in CI:

```
sum(shapley.phi_pp) == uplift(bundle).delta_pp   (within estimator tolerance)
```

Rationale: it is *"the single cheapest way to catch a bug in the Shapley implementation"* —
if attributions do not sum to bundle uplift, the estimator (and every published attribution)
is wrong.

---

## 5. Skill manifest, submission spec, and versioning (`docs/SKILL_SPEC.md`)

### 5.1 Skill package format (Agent Skills standard)

skillForge consumes the **Agent Skills open standard** unchanged — a skill that already runs
in **Claude Code, VS Code, or any harness speaking the standard** runs in skillForge without
modification.

- A skill is a **directory** containing **`SKILL.md`** with **YAML frontmatter** plus a
  Markdown body:

```markdown
---
name: pdf-extraction
description: Extract structured tables from PDF documents into CSV.
---

# Instructions

...the skill body...
```

- Only **`name`** and **`description`** frontmatter fields are specified.
- Optional supporting files (**scripts, templates, references**) live alongside `SKILL.md`
  and are **mounted into the run container read-only**.

### 5.2 Registry metadata: `skillforge.yaml`

To submit to skillForge, place a **`skillforge.yaml`** beside `SKILL.md`. Exact example from
the spec:

```yaml
suite: skillsbench-lite        # which task suite to evaluate against
models:                        # which models to measure on
  - haiku
  - sonnet
harnesses:
  - claude-code
budget_usd: 5.00               # hard cap; the eval stops when hit
tags: [pdf, extraction, data]
```

Field meanings:

| Field | Meaning |
|---|---|
| `suite` | Task suite slug to evaluate against (initial suite: `skillsbench-lite`, derived from SkillsBench). |
| `models` | List of model identifiers to measure on (e.g., `haiku`, `sonnet`). |
| `harnesses` | List of harness adapter names to measure on (e.g., `claude-code`). |
| `budget_usd` | Hard USD budget cap; evaluation stops when hit. |
| `tags` | Free-form categorization tags. |

### 5.3 Versioning, dependencies, and compatibility metadata — what is and isn't in the spec

To avoid reading features into the spec that were never specified:

- **Versioning is registry-side, content-addressed, and integer-based**, not semver in
  frontmatter:
  - `skills` holds identity (`id`, `slug`, `owner`).
  - `skill_versions` holds immutable versions: integer `version` (unique per `skill_id` via
    `unique (skill_id, version)`), `content_hash` (**sha256 of the `SKILL.md` body**, globally
    `unique`), `body` (full text), `token_count`, `created_at`.
  - **Lineage fields for evolution:** `parent_id` (self-FK to `skill_versions(id)` for critic
    mutations) and `origin` (`'human'` or `'critic'`).
  - Note: `content_hash` is specified as **sha256 of the `SKILL.md` body** (not a hash of
    supporting files in the schema text).
- **Dependencies between skills are not declared in the manifest.** Bundles are modeled
  separately in the registry as **order-agnostic sets of skill versions**
  (`bundles.bundle_hash` = hash of the **sorted set of `content_hash`es**, `size`, and the
  `bundle_members` join table).
- **Compatibility metadata** is expressed through the target `models` / `harnesses` in
  `skillforge.yaml` and the **measured model × harness matrix** on the skill card — not
  declared version-range constraints in `SKILL.md` frontmatter.
- **Identity/auth for submission:** GitHub OAuth is the only user identity mechanism
  (`DATA_MODEL.md`: public, read-mostly registry; user accounts deliberately not modeled
  beyond GitHub OAuth).

### 5.4 What happens on submission

1. The body is **hashed**. If this exact content was evaluated before, return the **cached
   result immediately and spend nothing**.
2. An **eval plan** is built: the set of needed eval cells **minus cells already in cache**
   (baselines are almost always already cached).
3. Cells are **queued**; the web UI streams progress live (**SSE**).
4. When the **sequential test decides** or the **budget cap is hit**, the **skill card
   publishes**.

API submission example from `README.md`:

```bash
curl -X POST localhost:8000/v1/skills \
  -F "file=@./my-skill/SKILL.md" \
  -F "suite=skillsbench-lite" \
  -F "models=haiku,sonnet"
```

Expected latency: *"Expect a few minutes, not seconds: a single submission fans out to
hundreds of agent rollouts."*

### 5.5 What the skill card reports

- **Uplift with a 95% confidence interval, per model, per harness** (model × harness grid;
  unmeasured cells blank).
- **Uplift per 1,000 tokens of context added**.
- A **verdict**: `helpful`, `negligible`, `harmful`, or `undecided`.
- **Where this hurts**: every task the skill made worse, **with traces** (non-optional, cannot
  be suppressed).

### 5.6 Research-backed skill authoring guidance (from `SKILL_SPEC.md`)

- **Skills close procedural gaps, not knowledge gaps.** They help most when success depends
  on concrete procedures, constraints, and verifier-facing details the base model lacks;
  they help least — and can actively hurt — when the model already knows the task.
- **Check that the base model actually fails first.** Run the baseline before writing the
  skill.
- **Shorter is usually better.** Every token added is charged against the skill in the
  uplift-per-token metric.
- **Do not assume portability.** A skill tuned on a frontier model may do nothing on a small
  one or under a different harness.

---

## 6. Data model (`docs/DATA_MODEL.md`)

Core principle: **Postgres. Skills are immutable versions, runs are immutable facts, and
everything else is derived and recomputable.** Derived tables can be blown away and rebuilt
from `runs` (`make reset` → `docker compose exec api python -m skillforge.cli recompute --all`,
which *"drops derived tables and recompute[s] from runs (runs are never dropped)"*).

### 6.1 Core tables (verbatim schema)

```sql
-- A skill is an identity. Versions carry the content.
create table skills (
  id            uuid primary key,
  slug          text unique not null,
  owner         text not null,
  created_at    timestamptz not null default now()
);

create table skill_versions (
  id            uuid primary key,
  skill_id      uuid not null references skills(id),
  version       int  not null,
  content_hash  text not null,              -- sha256 of the SKILL.md body
  body          text not null,
  token_count   int  not null,              -- context cost, needed for uplift-per-token
  parent_id     uuid references skill_versions(id),  -- lineage: critic mutations
  origin        text not null,              -- 'human' | 'critic'
  created_at    timestamptz not null default now(),
  unique (skill_id, version),
  unique (content_hash)
);

-- Tasks and suites.
create table tasks (
  id            uuid primary key,
  suite         text not null,
  slug          text not null,
  domain        text not null,
  split         text not null check (split in ('dev','test')),  -- fixed, committed
  verifier      text not null check (verifier in ('programmatic','judge')),
  fixture_ref   text not null,              -- content-addressed fixture bundle
  unique (suite, slug)
);

-- Bundles: an ordered-agnostic set of skill versions, identified by content.
create table bundles (
  id            uuid primary key,
  bundle_hash   text unique not null,       -- hash of the sorted set of content_hashes
  size          int not null
);

create table bundle_members (
  bundle_id        uuid not null references bundles(id),
  skill_version_id uuid not null references skill_versions(id),
  primary key (bundle_id, skill_version_id)
);
```

### 6.2 `runs`: the fact table that is also the cache

*"The run table is the whole system. Every paid unit of compute lands here exactly once, and
never changes. This table is the cache."*

```sql
create table runs (
  id            uuid primary key,
  cell_hash     text unique not null,       -- see below
  task_id       uuid not null references tasks(id),
  bundle_id     uuid not null references bundles(id),  -- empty bundle = baseline
  model         text not null,
  harness       text not null,
  seed          int  not null,
  repetition    int  not null,

  passed        boolean,
  grade_source  text check (grade_source in ('programmatic','judge')),
  judge_id      text,                        -- null unless judge-graded

  tokens_in     int,
  tokens_out    int,
  wall_ms       int,
  cost_usd      numeric(10,6),

  trace_ref     text,                        -- blob store pointer
  status        text not null,               -- queued|running|done|failed|timeout|budget
  error         text,
  created_at    timestamptz not null default now()
);

create index on runs (task_id, bundle_id, model, harness);
create index on runs (bundle_id, model, harness) where status = 'done';
```

Cache key / uniqueness formula:

```
cell_hash = sha256(task.fixture_ref, bundle.bundle_hash, model, harness, seed, repetition)
```

Consequences:

1. A baseline run is computed once and reused by every future skill submission, forever.
2. A Shapley coalition that recurs across permutations costs nothing the second time.
3. Changing a skill body (`content_hash` → `bundle_hash`), a task fixture (`fixture_ref`), a
   harness version (`harness` — `ARCHITECTURE.md` explicitly states harness version changes
   must invalidate), or a model identifier (`model`) changes `cell_hash` and forces
   recomputation. Nothing else does. Because every input is in the hash, **no field a
   submitter controls sits outside the key**, preventing cross-cell **cache poisoning**.
4. Per-run `passed` is a boolean; the per-task `pass_rate` in `[0, 1]` used by pairing is the
   average over `k` repetitions (`runs` rows sharing task/bundle/model/harness/seed).

### 6.3 Derived tables (recomputable from `runs`)

```sql
-- One row per (skill_version, model, harness, split): the headline number.
create table uplift (
  skill_version_id uuid not null references skill_versions(id),
  model            text not null,
  harness          text not null,
  split            text not null,

  baseline_pass    numeric(5,4) not null,
  treatment_pass   numeric(5,4) not null,
  delta_pp         numeric(6,3) not null,
  ci_low_pp        numeric(6,3) not null,
  ci_high_pp       numeric(6,3) not null,
  p_adj            numeric(8,6),
  n_tasks          int not null,
  k_reps           int not null,
  bootstrap_b      int not null,
  decided          text not null,   -- 'helpful' | 'negligible' | 'harmful' | 'undecided'

  delta_per_1k_tok numeric(6,3),    -- uplift normalized by context cost

  computed_at      timestamptz not null default now(),
  primary key (skill_version_id, model, harness, split)
);

-- The "where this hurts" section. One row per degraded task.
create table task_regressions (
  skill_version_id uuid not null references skill_versions(id),
  task_id          uuid not null references tasks(id),
  model            text not null,
  harness          text not null,
  delta_pp         numeric(6,3) not null,   -- negative
  example_trace    text,
  primary key (skill_version_id, task_id, model, harness)
);

-- Shapley attributions, per bundle.
create table shapley (
  bundle_id        uuid not null references bundles(id),
  skill_version_id uuid not null references skill_versions(id),
  model            text not null,
  harness          text not null,

  phi_pp           numeric(6,3) not null,
  se_pp            numeric(6,3) not null,
  permutations     int not null,            -- m; publish it or the number means nothing

  primary key (bundle_id, skill_version_id, model, harness)
);
```

**Schema detail worth noting for reuse:** `shapley` rows are keyed by
`(bundle_id, skill_version_id, model, harness)` (no `split` column in the original DDL, unlike
`uplift`), and `shapley` has no `ci_low_pp`/`ci_high_pp` columns (only `se_pp` and
`permutations`), even though `SHAPLEY.md` describes publishing intervals — an implementer
rebuilding this would want to reconcile SE-based vs. percentile bootstrap CIs and record the
split.

### 6.4 What is deliberately not modeled

- **Skill order within the context window** — bundles are sets; order effects are handled by
  randomizing order per rollout, documented as a limitation rather than modeled.
- **User accounts** — public, read-mostly registry; **GitHub OAuth** authenticates submission
  and that is the extent of the identity model.

---

## 7. Architecture, components, and sandboxing

### 7.1 Three driving design constraints (`ARCHITECTURE.md`)

1. **Agent runs are expensive.** A single skill submission implies hundreds of rollouts.
   Caching, early stopping, and deduplication are *"not optimizations, they are the difference
   between the system existing and not existing."*
2. **Agent runs are untrusted.** A skill is arbitrary text steering an agent with tool/shell
   access. *"Every rollout is hostile code by default."*
3. **Agent runs are slow** (minutes, not milliseconds). Nothing happens in a request handler:
   everything is a background job and the client watches it happen (SSE).

### 7.2 Stack and component flow

- **Stack:** Python **3.12** (CI), **FastAPI**, **Postgres 16**, **Redis 7**, **Docker**,
  **Next.js**, **TypeScript**, **Node 22** (CI). Tooling: `ruff`, `mypy`, `pytest` for Python;
  `npm run lint` / `npm test` / `npm run build` / `npm run format` for web.
- **Flow:**

```
submit SKILL.md
      |
      v
+---------------------------------------------------------------+
|  API  (FastAPI)                                               |
|   - skill submission, versioning, content-addressed storage   |
|   - eval plan construction (which cells actually need running)|
|   - SSE endpoint for live run progress                        |
+---------------------------------------------------------------+
           |                                    ^
           | enqueue eval cells                 | results
           v                                    |
+--------------------+                +---------------------+
|  Queue (Redis)     |                |  Postgres           |
|   - durable        |                |   skills, versions  |
|   - budget-capped  |                |   tasks, suites     |
|   - deduplicated   |                |   runs, results     |
+--------------------+                |   bundles, shapley  |
           |                          +---------------------+
           v                                    ^
+---------------------------------------------------------------+
|  Worker pool                                                  |
|   for each (task, model, harness, condition, repetition):     |
|     1. cache lookup   -> hit? return, spend nothing           |
|     2. spin container -> mount task + skill bundle            |
|     3. run agent      -> capture trace, tokens, wall clock    |
|     4. grade          -> programmatic check, or blinded judge |
|     5. write result   -> publish to SSE channel               |
+---------------------------------------------------------------+
           |
           v
+---------------------------------------------------------------+
|  Analysis layer                                               |
|   - paired deltas, bootstrap CIs                              |
|   - sequential test: decide / continue / abandon              |
|   - Shapley estimator over bundle coalitions                  |
|   - regression detection across model versions                |
+---------------------------------------------------------------+
           |
           v
+---------------------------------------------------------------+
|  Web (Next.js)                                                |
|   skill card | uplift matrix | where-it-hurts | bundle builder |
|   lineage graph | leaderboard | live eval progress (SSE)      |
+---------------------------------------------------------------+
```

- **Cache is the product:** cache key is a content hash of the full eval cell, so changes to
  skill body, task definition/fixture, harness version, or model identifier all invalidate.
  On a mature registry, cache hit rate should be high enough that a new submission mostly
  measures only what is genuinely new.

### 7.3 Harness adapter interface

Adapters live in `harnesses/<name>/` and implement a single function (interface from
`ARCHITECTURE.md` and signature from `CONTRIBUTING.md`):

```python
def run(task: Task, bundle: SkillBundle, model: str, seed: int) -> Trace:
    ...
```

- Must be **pure with respect to the host**: everything happens inside the container it is
  handed.
- Adding a harness adapter is the **second highest-leverage contribution** after adding
  tasks, because uplift depends on the harness as much as the model.

### 7.4 Critic loop and lineage (the "Evolve" / "Watch" loops)

- **Critic loop:** reads failing traces from the **`dev` split only** and proposes a skill
  edit. The new version is stored with `origin = 'critic'` and `parent_id` pointing at its
  parent `skill_versions` row. The system **A/B tests the mutation against its parent**
  (paired, on `test` for published numbers) and **promotes winners**.
- **Lineage graph:** a graph over skill versions where **every edge carries a measured delta**
  (mutation vs. parent uplift change), with `dev` vs. `test` uplift reported side by side as
  the overfitting guard.
- **Model release watcher:** when a new model ships, automatically re-runs the suite and
  emits **regression alerts** so silent skill rot is caught.

### 7.5 Docker Compose topology (`docker-compose.yml`)

Five services (note: build contexts `./api` and `./web` were planned, not committed):

| Service | Image / build | Ports / mounts / settings |
|---|---|---|
| `db` | `postgres:16` | User/db/password `skillforge`; port `5432:5432`; volume `pgdata:/var/lib/postgresql/data`; healthcheck `pg_isready -U skillforge` (5s interval, 10 retries). |
| `redis` | `redis:7` | Port `6379:6379`. |
| `api` | build `./api` | `env_file: .env`; depends on healthy `db` and started `redis`; port `8000:8000`; mount `./blobs:/blobs` (shared trace/fixture blob store). |
| `worker` | build `./api`, command `python -m skillforge.worker` | `env_file: .env`; depends on `db` (healthy) and `redis`; mounts `./blobs:/blobs` **and `/var/run/docker.sock:/var/run/docker.sock`** to launch sibling rollout containers; `deploy.replicas: 4`. |
| `web` | build `./web` | `env_file: .env`; depends on `api`; port `3000:3000`. |

**Trusted computing base caveat (explicit in `docker-compose.yml` comments):** the worker
needs the Docker socket to spawn sibling rollout containers, which is a real privilege —
**the worker itself is part of the trusted computing base**, while **rollout containers are
not**.

### 7.6 Security threat model and controls (`SECURITY.md`, `ARCHITECTURE.md`)

**Five realistic attacks from a malicious skill:**

1. **Prompt injection into the harness** — instructs the agent to exfiltrate environment
   variables, API keys, or other users' traces.
2. **Sandbox escape** — directs the agent to write and execute code breaking out of the
   container.
3. **Budget exhaustion** — drives the agent into a tool-call loop burning tokens and money.
4. **Grader manipulation** — writes output crafted to fool the judge model rather than solve
   the task, or tries to overwrite the verifier script.
5. **Cache poisoning** — crafted so a cached result is later served for a different cell.

**Controls:**

- **Rollout containers are untrusted:**
  - **No network egress** except the model API endpoint, reached through an **outbound proxy
    that is the only reachable endpoint** and **enforces the token budget**.
  - **API keys live in the proxy, not the container.** **No environment variables** are
    passed into the container beyond the task fixture.
  - **No host volume mounts, no Docker socket, no privileged flags.** Read-only root
    filesystem with a scratch overlay; read-only mount of task fixture copied to a scratch
    layer.
  - **Hard wall-clock timeout and hard token cap enforced outside the container by the
    worker** — so an agent cannot talk its way past its own limits (and can never modify the
    cap from inside).
  - Runs that attempt exfiltration, escape, or budget burn **fail the run and get flagged**
    (`runs.status` values include `failed`, `timeout`, `budget`, with `error` details) rather
    than crashing the platform.
- **Verifier isolation:** verifier runs after container exit on a fresh fixture copy with
  the agent's diff applied; never mounted into the agent's environment.
- **Judge defenses:** blinded condition labels, randomized output order, calibration against
  programmatic ground truth on a held-out set, published agreement rate, and exclusion below
  threshold.
- **Cache integrity:** `cell_hash` covers `fixture_ref`, `bundle_hash`, `model`, `harness`,
  `seed`, `repetition` — no submitter-controlled input sits outside the key.

---

## 8. CI, PR gating template (`skill-eval.yml`), and governance

### 8.1 Reusable skill-repo PR gate (`templates/skill-eval.yml`)

`templates/README.md` states these files are **not consumed by skillForge's own CI**; they
are meant to be **copied into `.github/workflows/` of other repositories that hold skills**.
Prerequisites: a **`SKILLFORGE_TOKEN`** GitHub Actions secret and the **`skillforge` CLI**
available on the runner.

Header intent: *"This is the point of the whole project: skills become software, with
tests."* (Note: although line 1 calls it a "Reusable action", the file is a standard
**GitHub Actions workflow** that shells out to the `skillforge` CLI, not a composite action
with `runs:`).

Full behavior of `skill-eval.yml`:

- **`name: skill-eval`**
- **Trigger (`on`):**
  - Event: **`pull_request`** (no branch filter specified).
  - Path filter: **`paths: ["skills/**/SKILL.md"]`** — only runs when a `SKILL.md` under
    `skills/` changes.
- **Job `measure`** (`runs-on: ubuntu-latest`):
  1. **Checkout:** `actions/checkout@v4` with **`fetch-depth: 0`** (full git history so
     three-dot diff against base ref works).
  2. **Identify changed skills** (`id: changed`):
     - Runs:
       ```bash
       git diff --name-only origin/${{ github.base_ref }}...HEAD \
         | grep 'SKILL.md$' > changed.txt || true
       echo "count=$(wc -l < changed.txt)" >> $GITHUB_OUTPUT
       ```
     - Produces `changed.txt` (list of changed `SKILL.md` files) and step output `count`.
  3. **Evaluate against baseline** (guarded by `if: steps.changed.outputs.count != '0'`):
     - Env: `SKILLFORGE_TOKEN: ${{ secrets.SKILLFORGE_TOKEN }}`.
     - Command:
       ```bash
       skillforge gate \
         --changed-from changed.txt \
         --base-ref origin/${{ github.base_ref }} \
         --tolerance-pp 2.0 \
         --fail-on-new-regression
       ```
     - What it does (per the inline comments and flags):
       - Submits **both the PR version and the base version** for evaluation.
       - **Waits for the sequential test to decide**, and prints a comparison.
       - **Exits non-zero (fails the PR)** if **either**:
         1. **Uplift dropped by more than the tolerance: `--tolerance-pp 2.0` (2.0 percentage
            points)** relative to base, **or**
         2. **The new version introduces a new task regression that the old version did not
            have** (`--fail-on-new-regression`).
       - Expected side effect: writes a Markdown report to **`skillforge-report.md`** in the
         working directory (read by the next step).
  4. **Comment results on the PR** (guarded by
     `if: always() && steps.changed.outputs.count != '0'` — so results are commented even when
     the gate fails):
     - Uses `actions/github-script@v7`.
     - Reads `skillforge-report.md` with `fs.readFileSync` and posts it via
       `github.rest.issues.createComment` to `context.issue.number` in `context.repo.owner` /
       `context.repo.repo`.
     - Implementation gap to know if reviving: the workflow has **no explicit
       `permissions:` block** granting `pull-requests: write` / `issues: write`, so on repos
       with read-only default `GITHUB_TOKEN` the comment step would need permissions added;
       it also assumes `skillforge` is preinstalled on `ubuntu-latest`.

### 8.2 Repository's own CI (`.github/workflows/ci.yml`)

- Triggers: **`push` to `main`** and **`pull_request`** (all paths).
- Job **`api`** (`ubuntu-latest`):
  - Service containers: **`postgres:16`** (`POSTGRES_USER: skillforge`,
    `POSTGRES_PASSWORD: skillforge`, `POSTGRES_DB: skillforge_test`, port `5432`, health
    options `pg_isready` 5s / 10 retries) and **`redis:7`** (port `6379`).
  - `actions/checkout@v4`, `actions/setup-python@v5` with **`python-version: "3.12"`** and
    `cache: pip`.
  - Steps: `pip install -e ".[dev]"` → `ruff check .` → `mypy skillforge` → `pytest -q` with
    `DATABASE_URL: postgresql://skillforge:skillforge@localhost:5432/skillforge_test` and
    `REDIS_URL: redis://localhost:6379/0`.
- Job **`estimator-invariants`** (`ubuntu-latest`, Python 3.12):
  - Runs:
    ```bash
    pytest -q tests/test_shapley_invariants.py tests/test_sequential_test.py
    ```
  - Explicitly tests **Shapley efficiency invariants** (attributions sum to bundle uplift)
    and **the sequential test** (alpha-spending / stopping logic).
- Job **`web`** (`ubuntu-latest`):
  - `actions/setup-node@v4` with **`node-version: "22"`**, `cache: npm`,
    `cache-dependency-path: web/package-lock.json`.
  - In `web/`: `npm ci` → `npm run lint` → `npm run build`.

### 8.3 Makefile targets (`Makefile`)

| Target | Command | Purpose |
|---|---|---|
| `make up` | `docker compose up -d --build` | Start postgres, redis, api, worker, web |
| `make down` | `docker compose down` | Stop services |
| `make reset` | `docker compose exec api python -m skillforge.cli recompute --all` | Drop derived tables and recompute from `runs` (`runs` never dropped) |
| `make seed` | `docker compose exec api python -m skillforge.cli seed --suite skillsbench-lite` | Load task suite (`skillsbench-lite`) and baseline/community skills |
| `make eval SKILL=...` | `docker compose exec api python -m skillforge.cli eval --skill $(SKILL)` | Evaluate a local skill directory |
| `make test` | `pytest -q` and `cd web && npm test` | Run Python and web tests |
| `make lint` | `ruff check .` and `cd web && npm run lint` | Lint |
| `make fmt` | `ruff format .` and `cd web && npm run format` | Format |

Quickstart flow (`README.md`): clone → `cp .env.example .env` (add model API keys) → `make up`
→ `make seed` → open `http://localhost:3000`.

### 8.4 Contribution and anti-bullshit governance rules

**Contribution ranking (`CONTRIBUTING.md`):**
1. **A task** (highest-leverage; suite coverage bounds what the whole registry can measure).
2. **A harness adapter** (adds columns to the model × harness matrix).
3. **A statistical review** — if `SHAPLEY.md` or the sequential test in `EVALUATION.md` is
   wrong, *"that is the most important bug in the repo."*
4. **A skill** — welcome, but the registry measures skills rather than needing to own them.

**Task directory layout and rules:**

```
tasks/<suite>/<slug>/
  task.yaml         # prompt, domain, split, verifier type, timeout
  fixture/          # starting state, mounted read-only into the container
  verify.sh         # exits 0 on pass, non-zero on fail. Runs OUTSIDE the agent container.
```

- Programmatic verifiers strongly preferred; judge only when genuinely impossible.
- `split` is permanent once assigned.
- Verifier must not be reachable from inside the agent container.
- Baseline pass rate must be in the informative middle (0% and 100% carry no signal).

**Pull request rules (`CONTRIBUTING.md` and `.github/PULL_REQUEST_TEMPLATE.md`):**
- One logical change per PR. Imperative-mood commit messages (*"History is a document."*).
- Touching **statistics/estimator** requires: an included **test**,
  `tests/test_shapley_invariants.py` passing, and a statement of **the estimator's error
  bound and how it was verified**.
- Touching the **task suite** requires: `dev`/`test` split declared and unchanged for
  existing tasks, programmatic verifier or justification, and an explicit list of **which
  published numbers this invalidates**.
- **Reproducibility checkbox:** *"Any number I have added to a doc or the README is
  reproducible from a committed run id."*

**What gets rejected outright:**
- Numbers in the README that are **not reproducible from a committed run**.
- Skills submitted with the **regression ("where this hurts") section disabled**.
- Anything that **widens what a rollout container can reach**.

**Issue templates (`.github/ISSUE_TEMPLATE/`):**
- `measurement_dispute.yml` ("Measurement dispute", label `measurement`):
  - Banner: *"Disputes are welcome and are the healthiest thing that can happen to this
    project. Bring the run ids."*
  - Required fields: **Skill and version**, **Model / harness / split**, **What you think the
    correct result is, and why**, and **Evidence** — *"Run ids, traces, or a reproduction.
    Vibes are not evidence."*
- `task_proposal.yml` ("Task proposal", labels `task`, `suite`): task slug, domain, verifier
  (`programmatic (preferred)` vs. `judge (justify below)`), baseline pass rate over 5 runs
  ("Tasks at 0% or 100% carry no signal"), and why the task discriminates between skills.
- `bug_report.yml` ("Bug report", label `bug`): what happened, expected behavior, optional
  run/submission id, and area dropdown (`registry / API`, `worker / sandbox`,
  `statistics / estimator`, `web`, `docs`).

**Culture (`CODE_OF_CONDUCT.md`):** *"Be direct and be kind."* *"Criticize the measurement,
not the person. A result that does not replicate is a finding, not an accusation."*
*"Disagree with evidence."*

---

## 9. Roadmap, phases, and exit/acceptance criteria (`docs/ROADMAP.md`)

Ordering principle: *"Ordered by dependency, not by excitement. The measurement has to be
trustworthy before any of the interesting parts mean anything."*

All phases and checkboxes were **uncompleted (`[ ]`) at archiving**.

### Phase 1: the registry
- [ ] Skill submission, content hashing, versioning
- [ ] Task suite loader, dev/test split committed to the repo
- [ ] Postgres schema, blob store for traces and fixtures
- [ ] Skill list and skill detail pages
- *(No separate bold exit criterion line stated for Phase 1.)*

### Phase 2: the runner
- [ ] Sandboxed rollout container, no egress, hard caps enforced from outside
- [ ] One harness adapter end to end
- [ ] Programmatic verifier path
- [ ] Baseline cache, keyed by cell hash
- **Exit criterion:** *"a single task runs, passes or fails, and the result is cached."*

### Phase 3: paired evaluation
- [ ] Fan-out through the queue, worker pool, retries
- [ ] `k` repetitions per cell, paired deltas
- [ ] Bootstrap over tasks, 95% CIs
- [ ] Sequential test with alpha spending, early stopping
- [ ] Live progress over SSE
- [ ] First real skill card with a real number
- **Exit criterion:** *"submit a community skill and get an honest uplift figure with an
  interval. This is the minimum shippable version of the whole idea."*

### Phase 4: the matrix
- [ ] Second model, second harness
- [ ] Model × harness grid on the skill card
- [ ] Uplift per 1,000 tokens of added context
- [ ] "Where this hurts": per-task regressions with traces
- **Exit criterion:** *"reproduce the published finding that skill efficacy varies
  substantially across configurations. If it does not reproduce, that is the more
  interesting result and it goes in the README."*

### Phase 5: bundle attribution
- [ ] Coalition value function over cached runs
- [ ] Monte Carlo permutation Shapley, antithetic sampling, stratification
- [ ] Stopping rule on standard error
- [ ] Efficiency invariant test in CI
- [ ] Bundle builder UI with live attributions
- **Exit criterion:** *"point at a real six-skill bundle and correctly identify the member
  with negative marginal contribution."*

### Phase 6: the loop
- [ ] Critic agent: read dev-split failure traces, propose a skill edit
- [ ] A/B the mutation against its parent, promote winners
- [ ] Lineage graph with measured deltas on every edge
- [ ] Overfitting guard: dev uplift vs test uplift reported side by side
- *(No separate bold exit criterion line stated for Phase 6.)*

### Phase 7: keeping it honest
- [ ] Model release watcher, automatic re-measurement, regression alerts
- [ ] GitHub Action that fails a PR when a skill edit reduces uplift
- [ ] Public leaderboard
- *(No separate bold exit criterion line stated for Phase 7.)*

### Explicitly out of scope (`docs/ROADMAP.md`)

- **Hosting or serving skills at inference time.** *"This is a measurement layer, not a
  runtime."*
- **Optimizing skills automatically beyond the critic loop.** See **SkillOpt**, which does
  that properly.
- **Being the benchmark.** The suite is **borrowed and extended, not invented**.

---

## 10. Consolidated pitfalls & design lessons worth carrying into pantheon

1. **Headline averages lie twice:** skills average ~+16pp on SkillsBench yet can drop a task
   by **-39.3pp**, and vary strongly by model **and** harness. Always pair, always show CIs,
   always show the matrix and per-task regressions.
2. **Bootstrap over tasks, never over runs** (`B = 10,000`, 2.5th/97.5th percentiles).
   Resampling stochastic reruns of fixed tasks underestimates uncertainty about task
   generalization.
3. **Repetition gives reliability signal:** `k = 5` default makes `pass_rate ∈ [0, 1]` capture
   consistency gains, not just binary flips.
4. **Peeking without alpha-spending manufactures false positives** at `p < 0.05`. Pair
   alpha-spending sequential stopping with pre-registered **minimum practical effect**
   (equivalence bounds for "negligible", positive practical threshold for "helpful") and
   **Benjamini–Hochberg FDR** within a submission.
5. **Tokens are a cost, not a free lunch:** rank/report **uplift per 1,000 added tokens**
   (`+2pp` on 200 tokens beats `+3pp` on 2,000 tokens); benefit peaks around **2–3 skills**.
6. **Cache baselines forever, content-address everything:** `cell_hash` over
   `(fixture_ref, bundle_hash, model, harness, seed, repetition)` turns 400 rollouts into
   ~100–140 paid rollouts via ~50% baseline cache hits + early stopping. Keep `runs`
   immutable and derived tables rebuildable.
7. **Marginal (Shapley) credit ≠ standalone uplift:** interactions (complementarity vs.
   interference) mean a skill that helps alone can hurt in a bundle. Permutation sampling
   gets all `n` marginals in `n + 1` coalition evaluations per permutation; add antithetic
   (reverse) permutations, coalition caching, size stratification; publish `m` and SE; test
   `sum(phi_i) == bundle uplift` in CI.
8. **Separate permutation variance from rollout noise:** `SHAPLEY.md` explicitly flags that
   CIs must combine permutation sampling error and rollout noise (nested bootstrap),
   which skillForge only approximated on paper — an open methodological item to solve
   properly rather than inherit silently.
9. **Prevent Goodhart / contamination loops:** critic/evolution sees `dev` only; published
   numbers come from fixed, committed `test` only; report `dev` vs `test` uplift side by side.
10. **Judges are attack surfaces:** verbose/confident outputs bias judges (exploitable by
    verbose skills). Prefer programmatic verifiers run **outside** the sandbox on a fresh
    fixture + diff; blind and randomize judge comparisons and publish ground-truth agreement
    on a held-out calibration set, rejecting judges below threshold.
11. **Sandbox everything external to the agent:** API keys in an egress/token-budget proxy,
    never in container env; no network egress except proxy, no Docker socket in rollouts, no
    host mounts, read-only root + scratch overlay, external wall-clock/token caps; remember
    the **worker spawning sibling containers is in the trusted computing base**.
12. **Gate edits with tolerance + new-regression checks, never blanket bans on tiny noise:**
    `skill-eval.yml` fails a PR only if uplift drops by **> 2.0pp tolerance** or adds a
    **new task regression** the base version lacked — while still publishing results on
    every PR (`if: always()`) and keeping "where this hurts" un-suppressible.
13. **Context additions beyond skills:** skillForge's designs (paired cells, cached empty
    baseline per `(task, model, harness, seed)`, content-hashed `condition`/`bundle`,
    token-normalized uplift, model × harness matrix) were written for skill bundles, but its
    `condition` abstraction ("a specific skill bundle, and the empty bundle is the baseline")
    generalizes conceptually to other agent context additions (such as pantheon's MCP
    servers/tools and memory). *(That last sentence is a bridging observation for pantheon,
    not a claim skillForge made about MCP or memory.)*
