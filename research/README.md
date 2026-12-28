# Benchmark proposal

Draft, 28 December 2026. Based on three surveys, which hold the sources:

1. [Skills and context files](01-skills-and-context-files.md)
2. [MCP servers and tools](02-mcp-and-tools.md)
3. [Memory and statistics](03-memory-and-statistics.md)

The surveys were written by research agents. The figures repeated below for
SkillsBench, SWE-Skills-Bench, the ETH Zurich study, the bash study and AT-AT
were then checked against the papers. The rest were not checked a second time.
Most sources are preprints, and no benchmark has been run here.

## What the research changed

| Original plan | Now | Why |
|---|---|---|
| Compare with and without an MCP server | Three arms: built-in tools, built-in tools plus server, server only | [Bash alone beat typed tools alone, and adding typed tools to bash gave no detectable gain](https://arxiv.org/abs/2609.11999). The baseline decides the answer. |
| Compare with and without a skill | Add a placebo: irrelevant text of the same length | SkillsBench says its gains [could partly reflect more context](https://arxiv.org/html/2602.12670v4) |
| About 40 tasks for any comparison | Choose the count from a pilot | 40 tasks detect roughly 9 to 18 points, not 5 |
| Sample permutations for Shapley values | Fixed factorial designs | 8 to 17 combinations cover bundles of 3 to 6 |
| Treat description rewriting as an improvement | Treat it as a hypothesis | [Description-only edits gave no significant gain](https://arxiv.org/abs/2610.34679) in the most careful test found |
| Invent a task suite | Reuse public ones | Several are script-graded and openly licensed |

## What is worth doing

Skill benchmarks with comparable numbers already exist, and so do Shapley values
for parts of a skill. Another average uplift figure adds little. The surveys did
not find these, which is not proof that nobody has done them:

1. Skills, servers and memory measured on one scale, with the same method.
2. Attribution across a bundle of separately written additions.
3. The same tasks run with 1, 2, 4 and 8 skills loaded.
4. Uplift for popular third-party MCP servers against an agent that has a shell.

## Experiments

Run in order. Each is useful if the project stops there.

### 0. Pilot

10 tasks, 2 conditions, 5 repeats: 100 runs. It measures how much results vary
between tasks, and the cost and time per run. Those set the size of everything
after it. Pilot runs are not reused in results.

### 1. Skills, against a known answer

- **Suite:** [SkillsBench](https://github.com/benchflow-ai/skillsbench)
  (Apache-2.0), tasks chosen by published baseline and measured runtime.
- **Conditions:** no skill, the supplied skill, the length-matched placebo.
- **Size:** about 45 tasks x 3 conditions x 5 repeats = 675 runs.
- **Done when:** the published average of
  [+16.6 points](https://arxiv.org/html/2602.12670v4) is reproduced or the
  difference is explained. This tests the runner before it makes new claims.

[SWE-Skills-Bench](https://github.com/ControllableModel/SWE-Skills-Bench) (MIT)
is the second suite. It found about [+0.3 points](https://arxiv.org/html/2603.15401)
over 98 public skills, so together they cover a large effect and almost none.

### 2. MCP servers, three arms

- **Suite:** the filesystem and Postgres tasks in
  [MCPMark](https://github.com/eval-sys/mcpmark) (Apache-2.0), 51 tasks graded by
  scripts.
- **Conditions:** shell only, shell plus server, server only.
- **Size:** 51 x 3 x 5 = 765 runs.
- **Done when:** each server has a pass rate and cost against a shell, with proxy
  logs showing whether it was used. "Attached but unused" is reported separately.

### 3. Memory

- **Suite:** ordered task streams built from
  [BFCL](https://github.com/ShishirPatil/gorilla) (Apache-2.0) and
  [ALFWorld](https://github.com/alfworld/alfworld) (MIT), following EvoMemBench,
  which declares no licence itself.
- **Conditions:** no memory, full history, plain search over past text, and the
  memory system.
- **Done when:** a memory system has been compared with plain search on finished
  tasks, counting the tokens spent writing memory as well as reading it.

### 4. Mixed bundles

A factorial design over 3 to 6 additions of different kinds, then the 1, 2, 4 and
8 skill test. This is the most original part, and it depends on the first three.

## Statistics

- **Size first.** Tasks needed = (2.8 x SD / effect)^2, where SD is the standard
  deviation of per-task differences. For 80% power at a two-sided 0.05 level:

  | SD | Smallest effect with 40 tasks | Tasks for 10 points | Tasks for 5 points |
  |---|---|---|---|
  | 0.20 | 9 points | 34 | 128 |
  | 0.30 | 14 points | 73 | 285 |
  | 0.40 | 18 points | 128 | 505 |

  The SDs are assumptions until the pilot runs.
- **Prefer tasks to repeats** once the budget is fixed.
- **Resample whole groups.** Tasks from one repository or one memory stream are
  not independent.
- **Early stopping** uses the interval adjusted for repeated looks.
- **Shared baseline:** more repeats than each treatment, rerun when the model or
  harness changes.
- **Undecided is a verdict.** With 40 tasks, "no meaningful effect" usually cannot
  be shown.
- **Held-out tasks** are needed once something is being optimized. Experiments
  0 to 4 only measure, so they can use every eligible task.

### Bundle designs

| Additions | Combinations run | All combinations |
|---|---|---|
| 3 | 8 | 8 |
| 4 | 8 | 16 |
| 5 | 16, plus the missing empty or full bundle | 32 |
| 6 | 16 | 64 |

For 4 or more, the estimate equals the Shapley value only if no three additions
interact. Report it as an average contribution, publish the design, and confirm
any "remove this" advice with fresh runs.

## Report with every result

Model, harness, built-in tools, how tools were loaded, baseline pass rate, input,
cached and output tokens, billed cost, timeouts, and the tasks that got worse.

## Decisions needed

1. **Model and harness** for the pilot.
2. **Spending cap.** Experiments 1 and 2 come to about 1,440 runs. The pilot gives
   the cost per run; do not commit to them before it.
