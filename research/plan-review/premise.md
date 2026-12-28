# Plan review: is the premise true, and does this exist?

28 December 2026. Preprints and vendor posts are marked. Nothing was run here.

## Verdict

**Do not build the plan as written.** The premise is half true. Old instructions often waste money on newer Claude models, and a few break them. But curated skills still help every recent model measured, so "newer model, so skills hurt" is false as a general rule. The runner in milestones 2 and 3 largely exists as free software. What was not found is a cheap answer for ordinary users: shared tasks, a verdict across an upgrade, and single MCP servers tested against a shell.

## 1. The premise

**For**

- One small vendor-run test comes closest. On Opus 5.5, a legacy CLAUDE.md plus four skills [passed the same 19 of 20 runs as an empty repo, at 2.1 times the cost](https://www.ayautomate.com/blog/delete-claude-md-benchmark). One line asking for written-out reasoning got all 10 runs refused. A three-line file was cheapest. Limits: 10 small tasks, two runs each, one model, a legacy file composed as a worst case.
- Anthropic says older skills are [often too prescriptive for Fable 5 and can degrade output quality](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5), and that verification instructions [cause over-verification on Opus 5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5). This is guidance, with no per-skill data.
- Two preprints find smaller gains on stronger models: [larger impact for smaller models](https://arxiv.org/html/2606.17819), and [+58 points for Haiku 4.5 against +19 for Sonnet 5](https://arxiv.org/html/2612.12725). The second adds that the stronger model closed no smaller a share of its remaining headroom.

**Same tasks, several generations**

[Vals AI's SkillsBench run](https://vals.ai/benchmarks/skillsbench) (21 December) uses one harness. Its chart shows 10 models. The figures below come from data embedded in the page source, and the lifts are my subtraction:

| Model | Without | With | Lift |
|---|---|---|---|
| Opus 4.8 | 43.7 | 59.2 | +15.6 |
| Opus 5 | 45.2 | 60.4 | +15.2 |
| Opus 5.6 | 48.6 | 61.1 | +12.5 |
| Sonnet 4.6 | 27.8 | 49.1 | +21.2 |
| Sonnet 5 | 35.1 | 46.5 | +11.4 |
| Sonnet 5.6 | 51.5 | 55.5 | +4.0 |

*Inference:* lift shrinks but stays positive. Each score has a standard error of 4 to 5 points, so the Opus change is not distinguishable from noise. Opus 5.6 also cost slightly less per test with skills ($3.21 against $3.39). All 39 models had a positive average lift.

**Against**

- Tessl (vendor) tested [the same 21 skills on Kimi K2.5 and K2.6](https://dev.to/tessl-io/evaluating-kimi-25-vs-kimi-26-what-happens-to-agent-skills-when-the-model-gets-smarter-c84): lift was +17.05 and +17.20. One skill went from +8.0 to -4.8, while two that hurt the older model stopped hurting.
- arXiv 2604.04323 does report that [weaker models fall below baseline](https://arxiv.org/html/2604.04323v1) with irrelevant retrieved skills (Kimi 21.8 to 19.8, Qwen 20.5 to 19.7) while Opus 4.6 rises (35.4 to 38.4). The drops are 2 points or less, and concern irrelevant skills, not over-detailed ones.
- A user ran [315 sessions on a popular skill pack](https://github.com/obra/superpowers/issues/2377). Its heavy-handed start-up text caused no over-triggering on three models. Removing the text cut correct skill use on Sonnet 5 and Fable 5.1, but not on Opus 5.5.

**MCP across generations:** no controlled test found.

**The 30% and 60% figures**

- **30%:** very likely version 1 of SWE-Skills-Bench: seven skills gained [up to +30%, three lost up to 10%](https://arxiv.org/html/2603.15401v1). The [current version](https://arxiv.org/html/2603.15401) reports a best aggregate gain of about 18 points (59.6 to 77.3). Do not quote 30%.
- **60%:** no source found for a 60% loss. A possible origin, and only a guess, is the harm study's [62.6%](https://arxiv.org/html/2608.11888). That is the share of 182 bad cases caused by excess procedure, not the size of a loss.

## 2. What already exists

| Tool | What it does | Agents | Cost to user | Compares models? | Left for pantheon |
|---|---|---|---|---|---|
| [`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals) | With and without, isolated, cost ceiling, mocked or real MCP | Claude | Plan usage or API | One per run; the docs list new-model regressions as a use | Ready-made tasks, other agents |
| [`/doctor prompt-audit`](https://code.claude.com/docs/en/memory#audit-your-instruction-files) | Finds instructions written for older models in CLAUDE.md and skills, proposes edits | Claude | One session | No runs | Proof that an edit helped |
| [`/doctor`](https://code.claude.com/docs/en/skills#check-your-setup-with-/doctor), [`/skill-doctor`](https://code.claude.com/docs/en/skills#find-unused-skills) | Unused skills, servers and plugins against context cost | Claude | Little | No | `scan` on other agents only |
| [skill-creator](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/skill-creator) | Writes cases, runs with and without | Claude | Plan usage | Not found | Independent tasks |
| [eval-magic](https://github.com/slowdini/eval-magic) (MIT, 3 stars) | With and without, or old and new version; isolated repos; token and cost data | Claude Code, Codex, Antigravity, OpenCode, Cline, plus custom | User's own CLIs | Not as a grid, as far as its README shows | Tasks, MCP as the item tested, plain verdict |
| [agent-skill-eval](https://github.com/tardigrde/agent-skill-eval) (MIT, 4 stars) | With and without, budgets, model pinning, saved baselines with intervals | Claude Code, Codex, OpenCode | User's own CLIs | By comparing saved runs | Same |
| [skill-ab-eval](https://github.com/cskwork/skill-ab-eval) (0 stars) | Lift per agent, labels "dead weight" and "negative" | Claude, Codex, Gemini, Antigravity | User's own CLIs | Across agents | Same |
| [NVIDIA SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator) (Apache-2.0, 5,188 stars) | Static checks without a key, then live runs with and without; [bundles with MCP](https://docs.nvidia.com/skills/skillevaluator/bundle-evaluation) | Claude Code, Codex, OpenCode, two experimental | Provider key for live runs | [Dashboard compares saved runs by model](https://docs.nvidia.com/skills/skillevaluator/performance-dashboard) | Simpler for end users |
| [Tessl](https://docs.tessl.io/improving-your-skills/evaluate-skill-quality-using-scenarios) | Generated scenarios, with and without, custom variants | Several | Credits | Yes | Local, independent tasks |
| [promptfoo](https://www.promptfoo.dev/docs/guides/test-agent-skills/) | Compares skill versions; no-skill arm not described | Claude, Codex, OpenCode SDKs | API spend | Not described for skills | Different audience |
| [SkillsBench](https://www.skillsbench.ai/leaderboard), Vals AI | Published lift by model | Many | Free to read | Yes, on their own skills | Popular third-party skills |
| [SkillCorpus](https://arxiv.org/html/2610.32322) | 1,251 skills, four open-weight models, data and scripts | None directly | Free | Yes | Current commercial models |

Braintrust: a built-in with-and-without skill test was not found; its docs were not opened.

The low star counts cut both ways: no strong small rival, and little sign of demand.

## 3. Demand

**Tests:** the Opus 5.5 benchmark and the 315-session run above. No controlled report on Opus 5.6 was found.

**Anecdotes and advice**

- Claude Code's lead publicly recommended [deleting CLAUDE.md, skills and hooks every six months](https://dev.to/reporails/opus-5-delete-your-claudemd-9ga) to see what the model does.
- A forum post relays that one team [deleted its skills on Opus 5 and "it got dramatically better"](https://www.skool.com/claude-code-pirates-8106/delete-your-skills-before-you-judge-opus-5). It is second-hand and unmeasured.

*Inference:* the worry is real, but people respond by deleting or auditing, which is almost free. No post was found asking for a benchmark. Reddit was not searched directly.

## 4. What is wrong in the plan

1. **The runner is mostly solved.** "What already exists" names `claude plugin eval` and two benchmarks, but none of the four cross-agent runners. The claim to sit alone "between them" does not hold. Only Grok had no ready support in the tools checked.
2. **Milestone 1 tests the wrong contrast.** Opus 5.5 and 5.6 are neighbours, and six tasks cannot show a change in effect that 87 tasks could not. Compare a clearly older model with 5.6, and make cost and steps the main outcome.
3. **It leads with pass rate, but the best harm evidence is cost.** The Opus 5.5 test found equal quality at double the price. Paired cost differences showed on all 10 tasks, so they suit small samples better.
4. **`scan` duplicates `/doctor` and `/skill-doctor` on Claude,** and omits `prompt-audit`, the direct answer to "was this written for an older model?"
5. **The 37% figure needs a caveat.** It covers [three Qwen models and one DeepSeek model](https://arxiv.org/html/2610.32322), with model-judged tasks. Rerunning one model alone flipped 5% to 9% of verdicts.
6. **Five agents and three categories come before any proof of demand.**

Worth keeping: per-model verdicts, "can't tell", `setup` first, and the shell comparison for MCP.

## 5. Different solutions

**A. Publish, do not ship a tool.** Test about 30 popular skills and servers on an older and a current model whenever a major model ships, and publish a searchable keep, trim or remove table. Users pay nothing, and sample sizes can be large enough to mean something. *Main weakness:* the project pays for every run, and private skills are never covered.

**B. Trim and prove.** A static check flags known harmful patterns (written-out reasoning, repeated verification, compulsory planning files), then writes a shorter version. It runs old, short and none on a few tasks and reports cost first. *Main weakness:* the audit half competes with `/doctor prompt-audit`, and small samples can miss lost quality.

**C. Learn from normal work.** Switch one skill off at random across the user's real sessions, and compare tokens, turns, retries and corrections from local logs. It adds almost no usage and tests the user's own tasks, including private skills. *Main weakness:* real tasks differ, so answers may take weeks and outcomes are only proxies.

**Recommendation (judgement):** start with A using an existing runner, add B if the table shows that trimming works, and build a new runner only if both hit a limit.
