# Can the measurement work at this cost?

Review of PLAN.md, 28 December 2026.

## Verdict

**Not as written. It can work as a cost check, not as a pass/fail check.**

- **Pass or fail:** six pairs can never support "remove". Only a perfect 6 to 0 split reaches p = 0.03. Even a skill that lowers the pass rate by 50 points almost never produces that.
- **Tokens and steps:** six pairs can detect roughly a doubling at typical noise, or about +30% if the tasks are very stable.
- **What to change:** lead with cost, treat pass/fail as a safety warning, reuse one baseline for all skills, and estimate noise before milestone 1 decides anything.

Labels: **[S]** stated by a source, **[D]** computed here from published data, **[I]** inference or simulation. No agent was run for this review.

## What six pairs can detect

### Pass or fail

Simulated with a 50% average baseline **[I]**. "Net 1 worse" means at least one more loss than wins.

| True effect | Clear at p < 0.05, 6 tasks | 12 tasks | 24 tasks | Net 1 worse, 6 tasks |
|---|---|---|---|---|
| None | 0% | 0% | 2% | 35% |
| -10 points | 0% | 1% | 5% | 50% |
| -30 points | 0% | 7% | 38% | 76% |
| -50 points | 0% | 23% | 80% | 90% |

So the plan's "a large help or a large harm" does not hold for pass rate. One task is also off-category, leaving five, and a 5 to 0 result has p = 0.06.

### Tokens and steps

Smallest change detected 80% of the time, paired t-test on logs **[I]**:

| Noise, SD within a task | 6 tasks | 12 tasks | 24 tasks |
|---|---|---|---|
| 0.12, short stable tasks | +32% | +19% | +12% |
| 0.30, middle | +90% | +49% | +30% |
| 0.50, long open tasks | +193% | +95% | +56% |

If the noise is already known from a pilot, the middle row improves to +67% at 6 tasks and +43% at 12. With four stored baseline runs per task as well, it becomes +52% and +34%.

Continuous measures need far fewer runs, but a typical +20% skill cost is still out of reach for one user.

### Published noise

- On SWE-bench Verified the median within-task log SD of tokens is [0.23 to 0.26, and 0.10 to 0.14 in three shorter settings](https://arxiv.org/html/2604.22750) **[S]**. The tail is heavy: the same paper's variance table implies an RMS of about 0.52 **[D]**.
- Ten repeats per task on Claude Code gave a [largest-to-smallest ratio of about 2.5](https://arxiv.org/html/2605.20049) **[S]**.
- SkillsBench's repository includes [per-run records](https://github.com/benchflow-ai/skillsbench/blob/main/experiments/metrics-dashboard/src/data/metrics-registry.json) from January 2026. I compared 278 pairs of identical no-skill runs **[D]**: within-task log SD was 0.52 for tokens, 0.34 for steps and 0.36 for time. Pass or fail flipped in 21% of pairs. Tokens differed by more than 2x in 29%.

**Steps are less noisy than tokens** in that data, so they should be the main cost measure.

## How large are real effects?

- **SWE-Skills-Bench:** the average is [+0.3 points](https://arxiv.org/html/2603.15401). It labels 4 skills helpful and 2 harmful out of 98 **[S]**. About 2 or 3 in each direction would be expected by chance **[I]**. One harmful case looks real: asyncio-patterns, about -17 points in all four setups **[S]**.
- From its [published results](https://github.com/ControllableModel/SWE-Skills-Bench/tree/main/results/final_results), the true spread between skills is an SD of only 0 to 5 points per setup, once noise is removed **[D]**.
- **SkillsBench:** [+16.6 points](https://arxiv.org/html/2602.12670v4), with 13 of 87 tasks negative, the worst at -7.4, and the best at +92.6 **[S]**. Its skills were chosen for quality and matched to the tasks.
- **Generated skills:** [25% of combinations were negative](https://arxiv.org/html/2605.23899) **[S]**.
- **Cost:** across 19 models, input tokens rose [about 20%](https://arxiv.org/html/2606.17819) on average, from -20% to +58% **[D]**. Loading a skill body [added 37 to 57%](https://arxiv.org/html/2610.04832) in one study **[S]**. Context files cost [about 20% more](https://arxiv.org/html/2602.11988) in one study, while [another](https://arxiv.org/html/2601.20404) found median output tokens 17% lower and total tokens about flat **[S]**.

No source gives a clean distribution of cost effects per skill. **Not found.**

## Weak points, ranked

1. **"Remove" will often be wrong.** If skills vary by about 8 points around zero, a check that is net 2 tasks worse is truly harmful (5 points or more) only 43% of the time, and actually helpful 31% of the time **[I]**. With the smaller spread seen in SWE-Skills-Bench, the first figure falls to 7%.
2. **The "doubles the steps" rule misses and misfires.** A skill that exactly doubles steps falls under the line half the time. Resampling identical runs into six-task checks, token totals looked at least 25% worse in 28% of checks and doubled in 4% **[D]**. Averaging log ratios lowers these to 22% and 1%.
3. **Generic tasks may never use the skill.** SkillsBench agents used the supplied skill in [46 to 99% of runs](https://arxiv.org/html/2602.12670v4) even when it matched the task **[S]**. A testing skill on a generic bug fix may do nothing. That result should read "not used", not "no effect".
4. **Checking many skills creates false alarms.** With 20 useless skills and a 2.5% false-harm rate each, there is a 40% chance of at least one wrong "remove" **[I]**.
5. **Repeated `--more` inflates errors.** Looking after 6, 12, 18 and 24 pairs with an ordinary 5% test gives 13% false results. A threshold of 2.37 instead of 1.96 restores 5% **[I]**.
6. **Claims about two models are expensive.** At middle noise, showing that a cost effect differs by 1.5x takes about 19 tasks and 77 runs. A 1.25x difference takes about 64 tasks and 256 runs **[I]**. "Twice the tasks" holds only if the change is as large as the effect itself.
7. **The 37% figure supports less than the plan implies.** That study compared whether models [could already do the task without the skill](https://arxiv.org/html/2610.32322). It did not show skills helping one model and hurting another. The authors did find that run noise explains little of it **[S]**.
8. **The 114 of 182 figure is not a rate of harm.** Those cases were [selected for exceeding 2x](https://arxiv.org/html/2608.11888) **[S]**. In the SkillsBench records, 13% of identical passing pairs meet the same rule by chance, on different agents and models **[D]**.
9. **Milestone 1 cannot fail properly.** One pass over three extreme items may separate them by luck. The plan specifies no repeats and no same-against-same test.

## Is it cheap enough?

- A 10-turn Claude Code run resends about 32,000 tokens each turn, so roughly 320,000 to 450,000 tokens. Twelve runs come to about 4 to 5 million, mostly cached **[I]**.
- One study's [cost per run](https://arxiv.org/html/2606.17819) implies about $15 for 12 runs on Sonnet 4.6 and $36 to $39 on Opus 4.7 or 4.8 at API prices **[D]**.
- The token size of a basic plan's five-hour allowance was **not found**, so the 5% target cannot be checked on paper. It looks optimistic **[I]**.

## Cheaper designs

| Design | Saves | Assessment |
|---|---|---|
| **Shared baseline** | 8 skills: 54 runs instead of 96 | **Best.** Found the one costly skill (+60%) in 92% of simulations, against 79% for separate checks. Baseline errors affect every skill, so confirm on fresh runs. |
| **Sequential, cost first** | Stops at about 11 pairs for +50%, 6 to 7 for +100% | **Good**, with the corrected threshold and known noise. A +20% effect still ends in "can't tell" 59% of the time. |
| **Pooling users** | About 8 users for +20% cost, 29 for 10 points | **Strongest for small effects.** Each user needs different tasks from a larger bank. Conflicts with "nothing is uploaded", so it must be opt-in. |
| **Whole setup, then bisect** | 12 runs if the setup is fine | **Good first step.** Help and harm can cancel, and "no harm found" at six tasks is weak evidence. |
| **Factorial screen** | 8 skills in 24 to 48 runs | **Worse than a shared baseline here:** 61% correct at 24 runs, 90% at 48. |
| **Published baselines** | Up to half the runs | Only for the same agent version, model and task. |
| **Reading the skill** | All runs | Not for verdicts. An unguided model judge scored [46%, no better than chance](https://arxiv.org/html/2605.23899); a validated rubric reached 74% on the same high-gap pairs **[S]**. Useful for choosing what to test. |
| **Replaying past sessions** | Relevant tasks | Sessions [cannot be replayed word for word](https://arxiv.org/html/2608.10319) and need a simulated user **[S]**. Past logs can show for free which skills are ever used. |

## Recommended changes

1. Replace "remove" with **"looks costly, confirm"** until fresh runs agree.
2. Show an effect and its range. Use steps first, as a mean log ratio.
3. Report pass/fail as a warning. Score tasks by share of checks passed where possible.
4. Before milestone 1, run 6 tasks x 5 repeats with no skill (30 runs) to measure noise and test the false alarm rate.
5. Prefer tasks with low noise, and record whether the skill was used.

## Parameters for simulation

Log SDs use natural logs. Columns are ranges for each row, not three matching scenarios, so shares need not add up within a column.

| Parameter | Low | Middle | High | Status and source |
|---|---|---|---|---|
| Baseline pass rate | 0.34 | 0.50 | 0.77 | Low: measured, SkillsBench. High: measured, SWE-Skills-Bench, share of checks passed. Middle: assumed |
| Spread of baseline between tasks | Beta(3, 3) | Beta(0.75, 0.75) | Beta(0.3, 0.3) | Assumed |
| Spread of pass effect between tasks, SD | 0.05 | 0.13 | 0.25 | Middle: derived, SkillsBench records, with caveat below. Others assumed |
| Pass noise, mean p(1-p) | 0.02 | 0.10 | 0.21 | Low: derived in 03-memory-and-statistics.md. Middle: derived, 278 identical pairs. High: assumed |
| Tokens, log SD within task | 0.12 | 0.30 | 0.52 | Low and high: measured or derived, 2604.22750 and SkillsBench records. Middle: assumed between them |
| Steps, log SD within task | 0.12 | 0.27 | 0.34 | Middle (robust) and high (RMS): derived, SkillsBench records. Low: assumed |
| Tokens, log SD between tasks | 0.49 | 0.65 | 1.02 | Low: derived, 2604.22750 task component. Middle: derived, adding its model-by-task part. High: derived, SkillsBench records |
| Steps, log SD between tasks | 0.35 | 0.57 | 0.75 | Middle: derived, SkillsBench records. Others assumed |
| Spread of cost effect between tasks, log SD | 0.10 | 0.15 | 0.25 | Assumed |
| Skill effect on pass rate, mean | 0 | +0.03 | +0.166 | Low: rounded from the measured +0.003, SWE-Skills-Bench. High: measured, SkillsBench. Middle: assumed |
| Skill effect on pass rate, SD between skills | 0.03 | 0.08 | 0.20 | Low: derived, SWE-Skills-Bench. Others assumed. Add a long positive tail for the high case |
| Skill effect on cost, mean log ratio | 0 | +0.18 | +0.41 | Middle: derived, 2606.17819. High: measured, +50%, 2610.04832. Low: assumed |
| Skill effect on cost, log SD between skills | 0.15 | 0.25 | 0.40 | Assumed. For scale, the spread between models is 0.18 (2606.17819) and 0.33 (SkillsBench), both derived |
| Share harmful on pass rate | 2% | 10% | 25% | Low: measured label, SWE-Skills-Bench. High: measured, 2605.23899, any negative value. Middle: assumed |
| Share useless on pass rate | 25% | 65% | 94% | High: measured label, meaning not detected. Others assumed |
| Share helpful on pass rate | 4% | 25% | 75% | Low: measured label. High: measured, 2605.23899. Middle: assumed |
| Share costing over 25% more | 10% | 35% | 60% | Assumed. The middle roughly follows from the middle cost rows |
| Share of runs that use the skill | 0.46 | 0.70 | 0.99 | Low and high: measured, SkillsBench. Middle: assumed. Generic tasks may be lower |
| Tokens per run | 120,000 | 400,000 | 1,600,000 | Low: derived, Codex clean prompt x 10 turns. Middle: assumed, near the 477,000 median input in 2606.17819. High: measured, OpenHands, 2604.22750 |

## Limits

- **SkillsBench records:** an early, unfinished batch, mostly one agent (Terminus 2), with no Claude Code token counts. I kept runs that ended in pass or fail. Two batches do not state whether skills were on; I assumed they were. This affects the 0.13 value, not the identical-run figures. The records show little average skill gain, unlike the final paper, so I did not use them for effect size.
- **SWE-Skills-Bench:** one run per cell, so run noise and real task differences cannot be separated. Its release has no token data.
- **Simulations** assume bell-shaped noise on the log scale. Real noise has heavier tails, so real results would be somewhat worse.
- **Sources** are mostly preprints. I read the relevant sections, not every paper in full.
