# Memory benchmarks and evaluation statistics

Checked 28 December 2026. "Reported" means the source says it. "Inference" means it is my reading or calculation. Licences are what each repository or dataset page declared on that date.

## Summary

- **Memory benchmarks mostly test question answering.** A smaller, newer group scores task completion: MemoryArena, EvoMemBench, SWE-ContextBench and LifelongAgentBench.
- **Simple baselines are hard to beat.** Full history wins on accuracy when it fits the window. BM25, or files plus grep, is often competitive when it does not. Memory systems save tokens mainly when one store is queried many times.
- **The best suite to reuse is EvoMemBench's cross-episode execution track.** It scores success and tokens and includes BM25 and no-memory baselines. It has no licence, so rebuild it from its permissively licensed sources or ask the authors.
- **40 tasks at k=5 can detect about 9 to 18pp, and about 14pp in the middle case.** It cannot detect 5pp. That takes roughly 130 to 500 tasks.
- **Do not sample Shapley permutations for 3 to 6 items.** Run a full factorial for 3, and a fractional factorial for 4 to 6.

## Part A. Memory

### 1. Benchmarks

**Question answering**

| Benchmark | Measures | Grading | Code and data |
|---|---|---|---|
| [LoCoMo](https://arxiv.org/abs/2402.17753) | Recall over 10 long two-person chats | Token F1 originally; later work often uses an LLM judge | [Public, CC BY-NC 4.0](https://github.com/snap-research/locomo) |
| [LongMemEval](https://arxiv.org/abs/2410.10813) | 500 questions: extraction, multi-session and temporal reasoning, updates, abstention; about 115k or 1.5M tokens of history | GPT-4o judge, over 97% agreement with experts reported | [Public, MIT](https://github.com/xiaowu0162/LongMemEval) |
| [MemoryAgentBench](https://arxiv.org/abs/2507.05257) | Retrieval, test-time learning, long-range understanding, selective forgetting | Metric varies by dataset, some LLM-judged | [Public, MIT](https://github.com/HUST-AI-HYZ/MemoryAgentBench) |
| [ConvoMem](https://arxiv.org/abs/2511.10523) | 75,336 question-answer pairs | Rubric-based LLM judge for some categories; the rest not checked | [Public, Apache-2.0 repo](https://github.com/SalesforceAIResearch/ConvoMem) |
| [LongMemEval-V2](https://arxiv.org/abs/2605.12493) | 451 questions about web-agent trajectories, up to 100M+ tokens | String match, or an LLM judge for free-form answers | [Public, Apache-2.0 repo](https://github.com/xiaowu0162/LongMemEval-V2) |

**Task completion**

| Benchmark | Measures | Grading | Code and data |
|---|---|---|---|
| [MemoryArena](https://arxiv.org/abs/2602.16313) | Linked subtasks across sessions: shopping, travel, search, formal reasoning (701 task groups) | Task success and subtask progress | [Code](https://github.com/ZexueHe/MemoryArena) and [data](https://huggingface.co/datasets/ZexueHe/memoryarena) public; no licence declared |
| [EvoMemBench](https://arxiv.org/abs/2605.18421) | Memory within and across episodes, for knowledge and for execution | Success rate and total tokens on execution tasks | [Public](https://github.com/DSAIL-Memory/EvoMemBench); no licence declared |
| [SWE-ContextBench](https://arxiv.org/abs/2602.08316) | 376 GitHub issues related to 1,100 earlier ones; Lite version has 99 related tasks | Repository tests, time, cost | Release link not found |
| [LifelongAgentBench](https://arxiv.org/abs/2505.11942) | Dependent database, operating system and knowledge graph tasks | Automatic state or query checks | [Public](https://github.com/caixd-220529/LifelongAgentBench); no licence declared |

**Main findings**

- MemoryArena reports that agents near the ceiling on LoCoMo [do poorly on its linked tasks](https://arxiv.org/html/2602.16313). Mean success over all tasks was 0.09 to 0.20 across methods, and zero on travel planning for all of them.
- Even near-ideal memory [raised MemoryArena success by only 0.016 to 0.16](https://arxiv.org/html/2602.16313). Inference: the agent is the limit there, so it separates memory systems poorly.
- SWE-ContextBench Lite reports [26.3% resolved without memory and 34.3% with a hand-matched summary, but 22.2% when the agent picked its own summary](https://arxiv.org/html/2602.08316v3). On 99 tasks the first gap is about 8 tasks.

**Known criticisms**

- **Label errors.** One [audit of LoCoMo](https://github.com/dial481/locomo-audit) reports wrong gold answers for 99 of 1,540 questions (6.4%), and a judge that accepted 63% of deliberately vague wrong answers. It is self-published, and [Penfield, which claims the audit](https://penfieldlabs.substack.com/p/we-audited-locomo-64-of-the-answer), [sells a memory product](https://penfield.app). Separately, [LazyMem's authors](https://arxiv.org/html/2607.22690) found gold-answer errors in 19 of the 314 LoCoMo questions they used. LongMemEval's authors have also [reissued cleaned histories](https://github.com/xiaowu0162/LongMemEval), so record the version used.
- **Too short.** LoCoMo is [about 20k tokens](https://arxiv.org/html/2602.19320), which fits in current windows.
- **Contested vendor numbers.** All of these are vendor claims about their own or a rival's product. Mem0 scored [Zep at 65.99%](https://arxiv.org/html/2504.19413) on LoCoMo. Zep claimed 84%, then [corrected itself to 75.14%](https://blog.getzep.com/lies-damn-lies-statistics-is-mem0-really-sota-in-agent-memory/). Mem0's CTO [recomputed 58.44%](https://github.com/getzep/zep-papers/issues/5).

### 2. Memory systems against simple baselines

**Accuracy and cost on question answering**

- Mem0's own paper reports [full context at 72.9%, against 66.9% for Mem0 and 68.4% for its graph version](https://arxiv.org/html/2504.19413), while claiming over 90% fewer tokens.
- A separate study found long context [ahead of a Mem0-based system by 35.2pp on LoCoMo and 33.4pp on LongMemEval](https://arxiv.org/html/2603.04814). With prompt caching and 100k tokens of history, memory became cheaper after about 10 turns and was 26% cheaper at 20.
- ConvoMem, from Salesforce, reports [70 to 82% for full context against 30 to 45% for Mem0](https://arxiv.org/html/2511.10523) on its harder multi-message cases, with histories under 150 conversations.
- An eight-system comparison gave the best cross-task rank among existing methods to a [grep-and-read agent over raw text](https://arxiv.org/html/2606.04315). Its lead depends on size: 16.5pp worse than long context on LoCoMo, which fits the window, and 29.5pp better on a corpus that does not.
- On LongMemEval-V2, [Codex searching trajectory files scored 69.9%, against 51.0% for the best plain retrieval baseline](https://arxiv.org/html/2605.12493) on the small tier. The cost is speed: about 182 seconds a query.
- Letta's vendor claim of 74% on LoCoMo with plain files was not checked at source, because its post refused automated access. [ConvoMem repeats the figure](https://arxiv.org/html/2511.10523).

**Task completion**

- In EvoMemBench's tool-use track (4 domains, 50 tasks each), the [same model averaged 45.0% without memory, 63.5% with BM25, 53.0% with Mem0 and 68.5% with ReasoningBank](https://arxiv.org/html/2605.18421). The averages are mine, from its Table 6. The best method changed by domain.
- On ALFWorld, one study found that [no memory system beat long context (46.7%), while a hand-written rule sheet reached 71.7%](https://arxiv.org/html/2606.04315). Inference: what is stored matters more than the storage system.
- With Qwen3-32B, another controlled study found [distilled strategies best on ALFWorld (32.1% against 22.4% with no memory) and plain BM25 best on hard coding tasks (19.6% against 17.6%)](https://arxiv.org/html/2608.15008). The ALFWorld gaps to no memory fall within its intervals.

**Recommendation (inference)**

1. Use the EvoMemBench cross-episode design on [BFCL multi-turn](https://github.com/ShishirPatil/gorilla) (Apache-2.0) and [ALFWorld](https://github.com/alfworld/alfworld) (MIT). Check task-data terms before redistributing.
2. Always run four conditions: no memory, full history, BM25 or files plus grep, and the memory system. Count tokens spent writing memory as well as reading it.
3. Keep LongMemEval as a cheap recall check, never as the headline.
4. Treat an ordered task stream as one cluster. Memory carries over between tasks, so tasks in a stream are not independent. Use many short streams and vary their order.

## Part B. Statistics

### 3. Published guidance against the plan

| Topic | Published guidance | The plan |
|---|---|---|
| Pairing | [Analyse question-level paired differences](https://arxiv.org/html/2411.00640) | Agrees |
| Clusters | [Cluster standard errors for related questions; they were up to 3 times larger](https://arxiv.org/html/2411.00640) | **Gap.** Resample whole repositories, task families or memory streams |
| Repetitions | [Resample until within-task noise is small beside between-task variance](https://arxiv.org/html/2411.00640), then add tasks | k=5 is reasonable, but more tasks usually help more |
| Power | Fix the smallest effect of interest and [compute the sample first](https://arxiv.org/html/2411.00640) | **Gap.** A minimum effect is set, but no power calculation |
| Run variance | [Identical runs differed by 2.2 to 6.0pp on SWE-bench Verified, even at temperature 0](https://arxiv.org/html/2602.07150v2) | Repeating is right. A shared seed will not make runs match |
| Intervals | A handbook citing earlier work warns that [bootstraps ran about 10% false positives with under ten runs](https://arxiv.org/html/2608.13867) | Fine at 40 tasks, risky in small subgroups |
| Early stopping | [Fixed-sample tests do not control error under repeated looks](https://neurips.cc/virtual/2026/172171); valid sequential intervals were 1.6 to 1.9 times wider in that study | Alpha spending is right, but the stopping rule must use the adjusted interval, not the plain 95% bootstrap |

Further points, all inference:

- **Shared baseline.** Reusing one cached baseline makes every comparison share its noise. Give the baseline more repetitions than each treatment, and rerun it when the model or harness changes.
- **"Negligible" needs more data than "helpful".** With 40 tasks and a delta standard deviation of 0.30, the 95% interval is about ±9.3pp. It cannot fit inside ±5pp bounds, so the honest verdict will usually be "undecided".
- **Selecting mid-difficulty tasks** raises run noise as well as signal. Screen and measure on separate runs.

### 4. Smallest detectable effect

Formula, following [Miller's equations 9 and 10](https://arxiv.org/html/2411.00640):

```
SD_delta^2 = omega^2 + (w_A + w_B) / k
MDE        = (z_0.975 + z_0.80) * SD_delta / sqrt(n)
n          = ((z_0.975 + z_0.80) * SD_delta / MDE)^2
z_0.975 + z_0.80 = 2.802
```

`omega` is the standard deviation of the true effect across tasks. `w` is the average of p(1-p) within a task, for each arm. `n` counts independent tasks. The table applies the exact paired t-test, which is slightly stricter than the formula. It assumes roughly normal task deltas, one comparison and no interim looks.

| SD of task delta | MDE, 40 tasks | Tasks for 5pp | Tasks for 10pp |
|---|---|---|---|
| 0.15 | 6.8pp | 73 | 20 |
| 0.20 | 9.1pp | 128 | 34 |
| 0.25 | 11.4pp | 199 | 52 |
| 0.30 | 13.6pp | 285 | 73 |
| 0.35 | 15.9pp | 387 | 99 |
| 0.40 | 18.2pp | 505 | 128 |

**Which row applies?** With k=5 and w=0.21 (tasks passing about 30% or 70% of the time), run noise alone gives an SD of 0.29. Adding a 0.20 spread in true effects gives 0.35. Working back from the [run-level standard deviations of 0.7 to 1.8pp over 500 SWE-bench tasks](https://arxiv.org/html/2602.07150v2) gives w of about 0.02 to 0.16, or 0.10 to 0.25 from noise alone. So 0.20 to 0.40 is a fair planning range. Replace it with a pilot estimate.

A simulation with k=5, mixed task difficulty and a true gain of 14.5pp matched this: about 84% power by t-test. With no true effect, the percentile bootstrap gave 6.3% false positives against 5.0% for the t-test, so its intervals look slightly narrow at 40 tasks.

**Consequences**

- Corrections raise the threshold. At SD 0.30, Bonferroni over 10 comparisons moves the approximate MDE from 13.3 to 17.3pp. Benjamini-Hochberg falls between.
- For the same 400 runs, spreading helps. With omega 0.20 and w 0.21, the MDE is 16.0pp for 40 tasks at k=5, 14.1pp for 100 at k=2, and 13.5pp for 200 at k=1.
- The 40 tasks must all be held-out tasks. Splitting 40 into development and test sets weakens every figure above.

### 5. Attribution within a bundle

**What exists**

- **AgentSHAP** treats tools as players. It evaluates [about n + 0.5 x 2^n subsets, or 130 for 8 tools](https://arxiv.org/html/2512.12597). It scores similarity to the full-tool answer, not task success, and its stability check used 9 prompts and 3 runs.
- **ShapleyFlow** attributes gains to upgraded workflow parts. It [runs all 16 combinations of 4 parts](https://arxiv.org/html/2502.00510), with no sampling.
- **A five-component scaffold study** [ran all 32 subsets, with up to 10 seeds](https://arxiv.org/html/2605.05716). A main-effects model explained 91.6% of variance and beat a pairwise model. It also found sign-flipping interactions, and the full bundle was never better than the best smaller set.
- **A simulator-agent study** used a [half fraction, 8 cells for 4 components](https://arxiv.org/html/2606.09774), because one-at-a-time removal cannot separate main effects from interactions.
- A Shapley study of bundles of agent skills scored on task success: not found. A general sample-count rule for agents: not found.

**Why not sample permutations?** For small bundles, sampling visits nearly every subset anyway. In my simulation, 10 permutations (5 antithetic pairs) touched 14.9 of 16 subsets for 4 items. Twenty touched 29.8 of 32 for 5 items. Exact enumeration costs about the same and removes the sampling error.

**Recommendation (inference)**

| Items | Design | Cells | Full factorial |
|---|---|---|---|
| 3 | Full factorial, exact Shapley | 8 | 8 |
| 4 | Half fraction, resolution IV | 8 | 16 |
| 5 | Half fraction, resolution V | 16, plus the missing empty or full cell | 32 |
| 6 | Quarter fraction, resolution IV | 16 | 64 |

Cell counts and resolutions are from the [NIST design table](https://itl.nist.gov/div898/handbook/pri/section3/pri3347.htm).

- Each main effect uses every run, so it is precise. With 40 tasks, k=5, w=0.21 and run noise only, the MDE is about 12.8pp for leave-one-out, 6.4pp for 8 cells and 4.5pp for 16 cells. Variation in effects between tasks makes all three worse.
- This allows k=2 per cell. Sixteen cells x 40 tasks x 2 is 1,280 runs, against 12,800 for the plan's exact six-item case, with a noise-only MDE near 7.2pp.
- If interactions involve at most two items, the factorial main effect equals the Shapley value. Three-way interactions break that, so call the result an "average contribution" and publish the design. Complete the factorial if the fitted model misses the measured full bundle.
- Resolution IV mixes pairs of interactions together. It answers "how much does each item add?", not "which two clash?".
- Leave-one-out needs only n+1 cells and answers a different question: "what happens if I remove this?". Use it to confirm a removal on fresh runs. Two redundant items will both look useless.
- Get intervals by resampling whole tasks across all cells together. Checking that contributions sum to total uplift catches code errors, not noise.

## Limits

- I read arXiv papers in their HTML versions. Most memory results are the authors' own and I found no independent replication of the EvoMemBench or SWE-ContextBench figures.
- I did not run any benchmark or inspect its data. Licences of data nested inside each benchmark were not checked.
- The effect-size table rests on assumed variances. A pilot of the actual tasks should replace them.
