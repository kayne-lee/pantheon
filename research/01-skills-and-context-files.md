# Skills and context files: evidence and benchmarks

Checked 28 December 2026 against papers, repositories and vendor documentation. Paragraphs marked "Inference" are ours. The rest is as the linked source reports.

## Summary

- The inherited SkillsBench figures come from its first version (February 2026). The current version has different counts, and the task behind the -39.3pp worst case has been pulled from the benchmark as flawed.
- The ETH Zurich "4%" is also a first-version figure. The current version reports 2.4%, not statistically significant, with higher cost.
- Average skill benefit depends heavily on the tasks. SkillsBench finds about +17pp. SWE-Skills-Bench, using public software skills, finds about +0.3pp.
- Three of the four gaps pantheon assumes are open are already partly filled: comparable numbers, attribution and harm reporting. The fourth, re-measurement on model releases, is filled at suite level only.
- What looks open is attribution across a bundle of separately authored skills, and across mixed additions (skills, servers, memory).

## 1. Inherited claims

SkillsBench has four arXiv versions, from [13 February to 14 June 2026](https://arxiv.org/abs/2602.12670). "v1" and "v4" below are the first and latest.

| Claim | Verdict | Detail |
|---|---|---|
| 84 tasks, 11 domains | Confirmed for v1, outdated | v1 evaluates [84 tasks in 11 domains](https://arxiv.org/html/2602.12670v1), though its abstract says 86. v4 has [87 tasks in 8 domains](https://arxiv.org/html/2602.12670v4). |
| About +16pp on average | Confirmed | v1: [+16.2pp over 7 configurations](https://arxiv.org/html/2602.12670v1). v4: [33.9% to 50.5%, +16.6pp over 18 configurations, range +4.1 to +25.7](https://arxiv.org/html/2602.12670v4). |
| Worst case -39.3pp | Confirmed for v1, not in v4 | One task, `taxonomy-tree-merge`, [averaged over configurations](https://arxiv.org/html/2602.12670v1). It is not a skill or a model average. In v4 the worst task drop is [-7.4pp, and 13 of 87 tasks are negative](https://arxiv.org/html/2602.12670v4). |
| Benefit peaks at 2 to 3 loaded skills | Wrong as worded | The figure is skills supplied with a task, not a controlled load test. See below. |
| Smaller model with skills can match a larger one without | Confirmed, for specific pairs | v1: [Haiku 4.5 with skills 27.7%, Opus 4.5 without 22.0%](https://arxiv.org/html/2602.12670v1). v4 gives [MiniMax M2.7 with skills 34.9%, GLM 5.1 without 32.7%](https://arxiv.org/html/2602.12670v4). |
| ETH Zurich: developer files help by about 4% | Confirmed for v1, superseded | v1: [+4% on average](https://arxiv.org/html/2602.11988v1). Current: [+2.4%, p = 0.21](https://arxiv.org/html/2602.11988). |

**The comparison in SkillsBench.** Each task runs with no skills and with the curated skills written for it, [three trials per cell at temperature 0](https://arxiv.org/html/2602.12670v4) (v1 used five). The skills are [drawn from the top quality quartile](https://arxiv.org/html/2602.12670v4), and the authors call this an optimistic setting. Skills the agent writes for itself scored [8.1 to 11.5pp below the no-skill baseline](https://arxiv.org/html/2602.12670v4), partly because the solver often never found them.

**The skill-count result.** v4 reports [+18.0pp for tasks with one skill (23 tasks), +19.0pp for two or three (43) and +10.1pp for four or more (21)](https://arxiv.org/html/2602.12670v4).

*Inference:* these are different tasks in each group, so difficulty is confounded with count. One and two-to-three skills are indistinguishable. The data support "four or more did worse here", not a peak.

**The worst case.** Maintainers [moved this task out of the main set on 8 June 2026](https://github.com/benchflow-ai/skillsbench/pull/916). Their review cites runtime downloads, loose tests, unstable and costly runs, and a skill that closely overlaps the reference solution. v1 itself says the task [consistently timed out with skills](https://arxiv.org/html/2602.12670v1).

*Inference:* the 39.3pp may partly reflect timeouts or task defects, not bad guidance. Do not cite it as evidence of harm without that caveat. Record timeouts separately.

**Cost in SkillsBench.** Token use moved [both ways: Gemini 3.1 Pro on OpenHands went from 1.82M to 4.02M per trial, and Opus 4.7 fell from 1.77M to 1.09M](https://arxiv.org/html/2602.12670v4).

**ETH Zurich conditions.** The study covers [four agent and model pairs, one run each, on 138 instances from 12 Python repositories with developer files, plus 300 SWE-bench Lite tasks with generated files only](https://arxiv.org/html/2602.11988). The baseline is the same repository without the file.

- Developer files: [+2.4%, p = 0.21; up to 19% more cost; helped every agent except Claude Code](https://arxiv.org/html/2602.11988).
- LLM-generated files: [-0.5% on SWE-bench Lite and -2% on the new benchmark, neither significant; cost up 20% and 23%, significant](https://arxiv.org/html/2602.11988).
- Developer files beat generated ones ([p = 0.038](https://arxiv.org/html/2602.11988)).
- With repository documentation removed, generated files [tended to do better than developer files](https://arxiv.org/html/2602.11988v1), which suggests they mostly repeat existing docs.

## 2. Other studies

### Skills

| Study | What it tests | Main finding | Statistics and weaknesses | Availability |
|---|---|---|---|---|
| [SWE-Skills-Bench](https://arxiv.org/html/2603.15401) | 98 public skills, 10 requirements each, Claude Code and Codex, 4 configurations | Pass ratio 76.59% to 76.93%; 4 skills helpful, 2 harmful, 92 no detectable effect; extremes +17.7 and -17.0 points | Exact sign-flip test per skill; one run per cell; skill invoked explicitly, so discovery is not tested | [Code and data, MIT](https://github.com/ControllableModel/SWE-Skills-Bench) |
| [Agent Skills Can Be Harmful](https://arxiv.org/html/2608.11888) | Failure causes on the two benchmarks above | 125 functional failures and 182 efficiency regressions; only 2 of the 125 came from an off-topic skill | Manual labelling of selected cases, so not a base rate | Release not found |
| [SkillFlow (retrieval)](https://icml.cc/virtual/2026/82762) | Selecting skills from about 36,000 | SkillsBench Pass@1 9.2% to 16.4%; no gain on Terminal-Bench | Adjusted p = 0.036; workshop paper; only the abstract was read | Not found |
| [SkillFlow (lifelong)](https://arxiv.org/html/2604.17308) | An unrelated paper: 166 tasks in 20 families, agents build their own skills | Opus 4.6 62.65% to 71.08%; Kimi K2.5 +0.60 points despite 66.87% use | Results vary widely by model | [Code, no licence found](https://github.com/ZhangZi-a/SkillFlow); [tasks, licence "other"](https://huggingface.co/datasets/zhang-ziao/SkillFlow-Task) |
| [SkillOpt](https://arxiv.org/html/2605.23904) | Optimizing skill text; 6 benchmarks, 7 models, 3 execution modes | Best or tied in 52 of 52 cells; some transfer across models and harnesses | Separate train, selection and test splits; tests domain skills, not community ones | [Code, MIT](https://github.com/microsoft/SkillOpt) |
| [Skill availability study](https://arxiv.org/abs/2605.31408) | 30 SkillsBench tasks, 6 conditions, 2 models, 5 trials | Any skill +18 to +36pp; wording and examples made small, uncertain differences | Paired, task as the unit, bootstrap intervals; 30 tasks is few | Release not checked |

*Inference:* SWE-Skills-Bench uses an uncorrected 0.05 threshold on 98 skills. About five would be flagged by chance, and six were. This supports pantheon's plan to correct for multiple tests.

Tooling:

- Anthropic's [skill-creator](https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md) runs each case with and without the skill (or against the old version), reports pass rate, time and tokens as mean and standard deviation, and offers an optional blind comparison. A 60/40 train and held-out split applies to tuning the description, not the skill body. The [skill folder is Apache 2.0](https://github.com/anthropics/skills/blob/main/skills/skill-creator/LICENSE.txt). Authors write their own cases, so results are not comparable across skills.
- LangChain recommends [tracking invocation, completed steps, turns and time](https://www.langchain.com/blog/evaluating-skills). In one task the skill was never invoked, and prompting raised invocation only to 70%. Its [repository](https://github.com/langchain-ai/skills-benchmarks) (MIT) includes distractor skills for interference tests. Tasks centre on LangChain's own products.
- NVIDIA [SkillEvaluator](https://developer.nvidia.com/blog/evaluating-ai-agent-skill-performance-with-nvidia-skillevaluator/) ([Apache 2.0](https://github.com/NVIDIA/SkillEvaluator)) reports with and without scores for over 300 of its own skills. Token effects ranged from -76.9% to +120.3%.

### Context files

- [Lulla et al.](https://arxiv.org/abs/2601.20404): 124 pull requests in 10 repositories. AGENTS.md was associated with 28.64% lower median runtime and 16.58% fewer output tokens, with comparable completion.
- [Two-agent ablation](https://arxiv.org/abs/2607.27250): 17 tasks, 3 repositories, 288 runs, Claude Code and Codex. No measurable effect on correctness. The [equivalence bound is 10 to 15pp and the authors say it is not a powered claim](https://arxiv.org/html/2607.27250). [Code](https://github.com/codeprakhar25/context-files-coding-agents) is MIT.

*Inference:* the cost results conflict because the studies measure different things (total inference cost versus runtime and output tokens). Pantheon should report input, cached and output tokens separately.

## 3. Task suites to reuse

| Suite | Use in pantheon | How it runs | Caveat |
|---|---|---|---|
| [SkillsBench 1.1](https://github.com/benchflow-ai/skillsbench) (Apache 2.0) | First suite: known positive effects and deterministic checks | `bench eval run` with `--skill-mode`; `--sandbox docker` works locally; each task has an oracle solution to run first | Public tasks and answers, so contamination is possible. [28 of 87 tasks are rated over four hours](https://www.skillsbench.ai/blogs/skillsbench-1-1) |
| [SWE-Skills-Bench](https://github.com/ControllableModel/SWE-Skills-Bench) (MIT) | Second suite: near-zero average and candidate harmful skills | One fresh container per cell, `none` or `one` skill, hidden tests; Claude Code or Codex | 76% baseline, so limited headroom; requirements were written from the skills |
| [ETH benchmark](https://github.com/eth-sri/agentbench) (harness MIT) | Context-file condition | `generate.py`, then `evaluate.py`, in Docker | Python only; [no licence on the dataset card](https://huggingface.co/datasets/eth-sri/agentbench). The paper now calls it CTXbench |

*Inference:* start with a subset of SkillsBench chosen by published baseline and runtime, excluding tasks near 0% or 100%. Reproducing a published lift would test the runner before pantheon makes claims of its own. A full grid is expensive: [OpenHands with Opus 4.8 averaged $14 to $23 per trial](https://arxiv.org/html/2602.12670v4).

## 4. What is still unmeasured

| Assumed gap | Status | Evidence |
|---|---|---|
| Comparable numbers across authors | Partly filled | SWE-Skills-Bench applies one protocol to 98 public skills. Tessl's registry shows [a with-versus-without impact figure on plugin pages](https://tessl.io/registry/tessl-labs/review-model-performance), but its scenarios are [generated per skill and scored by a judge](https://docs.tessl.io/improving-your-skills/evaluate-skill-quality-using-scenarios), so the yardstick differs. |
| Attribution inside a bundle | Method is not new; the exact case looks open | [SkillSV](https://arxiv.org/html/2608.04562) and [SkillShapley](https://arxiv.org/html/2608.13173) compute Shapley values for parts of one skill. [CASS](https://arxiv.org/html/2608.22610) does so for skills in a self-evolving agent's bank, mostly on memory and QA tasks. We found none for separately authored SKILL.md bundles. |
| Re-measurement on model releases | Filled for suites, partly for skills | SkillsBench keeps a [live leaderboard, last recomputed 24 November 2026](https://www.skillsbench.ai/leaderboard). [Beyond Gain](https://arxiv.org/html/2610.32322) scores 1,251 skills on four models to decide retirement. A service that alerts authors when a specific skill decays: not found. |
| Reporting harm | Filled in research, weak in products | Both benchmarks and the harm study publish negatives. Tessl's docs describe [small negative differences as usually normal variance](https://docs.tessl.io/improving-your-skills/evaluate-skill-quality-using-scenarios). |

Two findings bear directly on the design:

- SkillSV found that removing one unit at a time [misses redundant pairs entirely](https://arxiv.org/html/2608.04562), which supports Shapley over leave-one-out. SkillShapley found step interactions [largely additive](https://arxiv.org/html/2608.13173), so the extra cost may not always pay.
- Beyond Gain argues that [near-zero lift is ambiguous](https://arxiv.org/html/2610.32322): the model may already know the material, or the skill may simply fail. Pantheon should show the baseline beside every lift.

On model change, SkillsBench reports Claude Code [without and with skills at 23.8% and 49.0% for Opus 4.5, 33.7% and 50.2% for 4.6, and 43.0% and 61.2% for 4.7](https://www.skillsbench.ai/blogs/skillsbench-1-1). *Inference:* lift went from 25.2 to 16.5 to 18.2pp, so it did not fall steadily.

Still open, as far as this search found:

1. **Controlled bundle size.** The same tasks with 1, 2, 4 and 8 skills loaded. SkillsBench lists [skill composition as future work](https://arxiv.org/html/2602.12670v4).
2. **A length-matched placebo.** SkillsBench says gains [could partly reflect more context](https://arxiv.org/html/2602.12670v4) and asks for irrelevant-text controls. Pantheon could add this condition cheaply.
3. **Task-level uncertainty as standard.** SkillsBench v4 uses [binomial intervals over result files](https://arxiv.org/html/2602.12670v4), which ignore clustering by task. Pantheon's bootstrap over tasks is an improvement.
4. **Mixed bundles** of skills, servers and memory on one scale.

## Not verified

- Full text of the SkillFlow retrieval paper, and the release status of several studies marked above.
- Whether Tessl measures published plugins on a fixed schedule.
- Most 2026 papers here are preprints. No results were reproduced.
