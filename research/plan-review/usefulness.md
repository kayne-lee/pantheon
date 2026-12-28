# Would an ordinary user get a useful answer and act on it?

**Verdict: not as planned.** The need is real, but the first user's question, "which of my things should I turn off?", is postponed to milestone 8. Before that they get 25 separate checks that mostly end in "can't tell", on tasks most of their skills would never touch. Narrow it to finding the culprit in one setup, on the user's own tasks, judged on wasted work first.

Claims with links come from sources. Items marked *inference* are mine. Nothing was run on a model.

## Three users

### A. Developer, 25 skills, 3 servers, worse after an upgrade

| Step | Runs | What they see |
|---|---|---|
| `scan` | 0 | Token sizes, duplicates |
| `setup` | 12 assumed; the plan gives no figure | Better, worse or unclear |
| `check` on 25 skills | 25 x 12 = **300** | Mostly "can't tell" |
| `check` on 3 servers | 36 | Only local, no-account servers are covered |
| **Total** | **348** | |

- Reusing one baseline of 6 runs per task set cuts the 25 skills to 156 runs. PLAN.md does not say so.
- At the target of 5% of a five-hour allowance per check, 25 skills use 125% of one allowance, or 250% on two models. The target is unmeasured.
- Using the formula in [the benchmark proposal](../README.md), 6 tasks detect about 34 points at an assumed SD of 0.30. The [average gain in SkillsBench](https://arxiv.org/html/2602.12670v4) is 16.6 points, which needs about 26 tasks, or 52 runs.
- `--more` cannot reach that. There are 6 development tasks until milestone 4, then "12 or more". Twelve detect about 24 points, so "can't tell" may be permanent.
- With 28 checks and a 5% false alarm rate, expect one or two innocent items to be blamed (*inference*).

**Gives up:** after two or three "can't tell" results. Turning everything off is free.

### B. Skill author wanting proof

They run `check ./my-skill` for 12 runs. If the skill is specialised, the generic tasks never trigger it and the result says nothing. If it does trigger, 5 of 6 against 4 of 6 is not proof. They need their own tasks (milestone 7).

Meanwhile, [`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals) already helps write cases and compares against a baseline. The plan says its gap is "any of five agents", but two MIT tools now cover much of that:

- [agent-skill-eval](https://pypi.org/project/agent-skill-eval/): Claude Code, Codex and OpenCode, with and without the skill, reporting tokens, time and whether the skill loaded. Last release 21 December 2026.
- [skill-ab-eval](https://cskwork.github.io/skill-ab-eval/): Claude, Codex, Gemini and Antigravity.

I read their pages but did not test them. The plan mentions neither.

**Gives up:** at the first result, or before starting.

### C. Office user, writing skill and email server

The writing check arrives at milestone 5. The email server needs an account, so the first server tasks exclude it, and mailbox actions wait for a mock inbox. They must also use a terminal and approve a cost in "runs".

**Gives up:** at installation. Drop this user from version one.

## Do generic tasks fit real skills?

I read names and descriptions in the three folders on this machine, including subfolders of synced skills, and removed copies, trash and staging files. That leaves **46 skills**, sorted by my judgement.

| Type | Count | Share |
|---|---|---|
| Fairly testable: office files, PDF, prose editing | 5 | 11% |
| Development, but needs a purpose-written task: code review, splitting changes, building on a particular SDK | 7 | 15% |
| Configuring the agent, or writing and installing skills | 13 | 28% |
| Needs an account, device, browser or hosted service | 13 | 28% |
| Session control commands | 4 | 9% |
| Image, canvas, product help, open-ended research | 4 | 9% |

- **About 11% fit the three categories,** or 26% with purpose-written tasks.
- **About 74% would never trigger,** and 89% would not on the plan's current example tasks.

This is one machine and mostly vendor-supplied skills. Plugins were not counted. Treat it as a warning, not a population estimate.

Even a matching task is shaky evidence. In [the 1,251-skill study](https://arxiv.org/html/2610.32322), repeat runs of one task agreed well (0.90), but two different tasks for the same skill agreed poorly (0.41).

## Why people rerun other tools

- **Lighthouse:** scores [change without a code change](https://raw.githubusercontent.com/GoogleChrome/lighthouse/HEAD/docs/variability.md), so its docs advise the median of 5 runs. Reruns are nearly free there; here they cost allowance.
- **Bundle size:** [size-limit](https://github.com/ai/size-limit) checks every commit, fails on a limit the user set, and has `--why` to name the cause.
- **Dependency audits:** one maintainer's [well-known complaint](https://overreacted.io/npm-audit-broken-by-design/) is that constant false alarms teach people to ignore warnings.
- **Prompt evaluation:** [promptfoo's action](https://www.promptfoo.dev/docs/integrations/github-action) runs when a prompt changes, compares before and after, and caches calls to save money.

Data on why users stayed or left: **not found**. The shared pattern is my inference: an automatic trigger, a stable number, a named cause, and few false alarms. Pantheon's natural trigger is a model upgrade, and nothing in the plan uses it.

## Is static analysis enough?

**No, and on Claude Code much of it already ships.**

- [`/skill-doctor`](https://code.claude.com/docs/en/skills) lists each skill's context cost and use, and flags those never invoked.
- `/doctor prompt-audit` (same page) checks instruction files and skills for outdated or conflicting instructions. It uses a model, so it is not free.

`scan` would add value mainly on the other four agents.

**Reliable:** listing size, duplicates, truncated descriptions, broken references, skills that are never used where logs exist.

**Unreliable:** whether a skill helps or harms.

- [The harm study](https://arxiv.org/html/2608.11888) blames excessive procedure for 114 of 182 slowdowns, 67 of them excessive checking. It found this from paired runs, on one agent and one model, and tested no detector that works in advance.
- In the 1,251-skill study, a text-only predictor scored 0.575 AUC on the skills with the strongest evidence, indistinguishable from chance.
- Counts of words such as "verify" and "check" in the 46 skills mostly tracked length (rank correlation 0.68), so a word search would largely report long skills.

Static output should say "test this first", never "remove".

## Scope for one developer

The full plan is too much.

**Smallest useful version, one sitting:** Claude Code only. The user supplies 3 to 6 of their own tasks. Compare full setup with clean, then turn off half the additions at a time until the waste disappears. For 28 items that is about 12 runs, plus 5 rounds of 6, plus 12 to confirm: **about 54 runs instead of 348** (*inference*, assuming one main culprit).

Lead with tokens and steps. The harm study counted cases where cost more than doubled while the task still passed. An effect that size should show in 6 pairs far sooner than a pass-rate change, though milestone 1 must confirm it.

| Milestone | Change |
|---|---|
| 1. Proof | Keep. Add finding one planted culprit among 28 items |
| 7. Own tasks | Move to second |
| 8. Which to remove | Merge into 1 and 2. It is the main question. Leave memory out |
| 2. Command | Keep, with `setup` as the only headline command |
| 3. Five agents | Codex only, then wait for requests |
| 6. Published results | Cut to about ten popular skills, after users exist |
| 4, 5. Documents, writing | Cut until someone asks |

## Three different products

1. **Upgrade check.** After a model change, it runs the user's own tasks with their setup on and off. If the setup wastes work, it halves the setup until it names the culprit, then offers to turn it off. **Weakness:** it misses harm from several items interacting, and only sees skills those tasks trigger.
2. **Author's proof kit.** A skill author writes cases once and runs them across agents and models in CI. **Weakness:** the existing tools above already do most of this.
3. **Public compatibility list.** The project tests popular skills on each major model and publishes keep, shorten or remove. Users look up their setup for free. **Weakness:** one person pays for every model release, and private or rare skills are never covered.

**Build the first.** It answers the question people already have, fits one sitting, and ends in an action that can be undone. Stop if milestone 1 cannot find a planted culprit within about 60 runs.
