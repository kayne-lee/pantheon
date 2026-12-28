# pantheon

Does the agent context pantheon actually answer prayers, or just eat offerings?

Pantheon evaluates whether the things people add to an agent's context (skills,
MCP servers, memory, and similar) help it finish tasks, or just cost tokens. It
measures each addition the same way, so the answers can be compared.

**Status: design stage.** There is no harness here yet and no results. Numbers
from other people's work are labelled as such below.

## Why

Skills, MCP servers and memory systems are easy to add and rarely measured in the
setup where they are used. Published results disagree about whether they help:

- **Skills:** [SkillsBench](https://arxiv.org/html/2602.12670v4) reports +16.6
  points on average for curated skills.
  [SWE-Skills-Bench](https://arxiv.org/html/2603.15401) reports about +0.3 points
  over 98 public ones.
- **Tools:** [one study](https://arxiv.org/abs/2609.11999) found that adding typed
  tools to an agent that already had bash gave no detectable overall gain.
- **Context files:** [an ETH Zurich study](https://arxiv.org/html/2602.11988)
  found files written by developers improved completion by 2.4%, which was not
  statistically significant, while raising cost.

## Questions

1. Does this addition help on *my* model and harness, or only on its author's?
2. Does it still help once other things are loaded alongside it?
3. Which of the things I have loaded is dragging the agent down?
4. Is the gain worth the tokens, latency and extra calls?
5. Did the last edit make it better, or only longer?
6. Does it still help after a new model ships?

## What gets measured

Every addition is a **condition**, compared against the same agent without it.

| Addition | What varies | Extra measures |
|---|---|---|
| Skills | No skill, the skill, irrelevant text of the same length, or a bundle | Contribution within the bundle |
| MCP servers | Built-in tools only, built-in tools plus server, server only; then descriptions, schemas and number of tools | Tool selection accuracy, argument validity, chain length |
| Memory | None, full history, plain search over past text, or a memory system | Tokens spent writing and reading memory |

All of them report task pass rate, tokens, latency and cost.

## Method

One run is identified by `(task, model, harness, condition, seed, repetition)`.

- **Paired.** Both conditions run the same tasks with the same model, harness
  and seed. The result is the mean per-task difference in percentage points.
- **Repeated.** Agents are non-deterministic, so each cell runs k times (default
  5) and a task's pass rate is a value from 0 to 1.
- **Sized first.** A pilot measures how much results vary, and that sets the
  number of tasks. 40 tasks can detect roughly 9 to 18 points, not 5.
- **Honest intervals.** 95% confidence intervals come from bootstrapping over
  tasks, not runs, because the claim is about tasks like these.
  Related tasks are resampled as a group.
- **Stopped early.** A sequential test ends a comparison once it is decided. It
  uses intervals adjusted for repeated peeking, which would otherwise inflate
  false positives.
- **Corrected.** Benjamini-Hochberg across a family of tests, with effect sizes
  next to every p-value and a minimum practical effect set before running.
- **Priced.** Uplift is also reported per 1,000 tokens of context added.
- **Cached.** The run without the addition is computed once per task, model,
  harness and seed, then reused.

### Attribution within a bundle

Additions interact, so helping alone does not mean helping in the setup someone
actually loads. Pantheon estimates each addition's Shapley value: its marginal
contribution averaged over the orders in which the bundle could be assembled.
Running every combination takes 2^n cells, so bundles of 4 to 6 use a fixed
fraction of them (8 to 17). That matches the Shapley value only when no three
additions interact, so the design is always published with the result.

### Measuring and improving MCP tools

A proxy sits between the client and any MCP server. It forwards calls unchanged,
records them, and can serve different descriptions and schemas over the
originals. The server is never modified, so it can be one nobody here wrote.

The log separates failures by cause: wrong tool, malformed arguments, right tool
with wrong arguments, or right call with an empty result. That points at
possible fixes, each a hypothesis to test. Published evidence that rewriting
descriptions helps is mixed.

- **Rewrite descriptions** that overclaim or underclaim.
- **Tighten schemas** so common mistakes cannot be expressed, without breaking
  any call that used to work.
- **Combine recurring call chains** into one composite tool, and find the point
  where extra tools start to hurt selection.

Pantheon does not generate or run new tool code.

## Rules

1. The benchmark exists before anything is optimized against it.
2. Tasks are split into development and held-out sets, enforced in code.
   Optimization sees only development tasks. Published numbers come only from
   held-out tasks, with the development number beside them.
3. Every report lists the tasks an addition made worse.
4. Results are a model by harness grid. Unmeasured cells stay blank.
5. A null or negative result is published like any other.
6. Prefer programmatic checks to model judges. A judge is blinded, and used only
   if it agrees well enough with ground truth on a calibration set.
7. A strong baseline means the tasks are too easy.
8. Skills and servers under test are untrusted input: sandboxed, with no open
   network access and hard token and time limits enforced from outside.
9. No invented numbers, including as placeholders.

## Roadmap

Ordered by dependency.

1. **Runner.** One sandboxed task, one harness, a programmatic check, a cached
   baseline.
2. **Paired evaluation.** Repetitions, intervals and early stopping. Done when
   one real skill has an honest uplift figure.
3. **MCP conditions.** The three arms, the recording proxy, tool selection scoring
   and the failure breakdown.
4. **The grid.** A second model and harness, cost per point of uplift, and
   per-task regressions.
5. **Memory conditions.** Multi-session tasks compared with full history
   and plain search.
6. **Attribution.** Average contributions across mixed bundles of skills, servers
   and memory.
7. **Optimization.** Description, schema and skill edits, each kept only if it
   survives measurement.
8. **Upkeep.** A CI check that fails when an edit reduces uplift, and
   re-measurement when models change.

## Where this came from

Pantheon merges two earlier projects, now archived:

- [skillForge](https://github.com/kayne-lee/skillForge), a design for a skill
  registry with measured uplift. Documents only.
  [Full notes](docs/legacy-skillforge.md).
- [toolsmith](https://github.com/kayne-lee/toolsmith), an optimizer and
  benchmark for MCP tools. Its
  [code](https://github.com/kayne-lee/toolsmith/tree/9953b915efc7fb96404acb996450c0a3f9fa1192)
  stays there: a working seven-tool reference server, the task split and the
  telemetry record types. So do its
  [open issues](https://github.com/kayne-lee/toolsmith/issues).
  [Full notes](docs/legacy-toolsmith.md).

The [benchmark proposal](research/README.md) sets out the first experiments, with
the sourced surveys behind it.

The archived notes are kept as written. Some figures in them, such as the 39.3
point worst case, have since been superseded; the surveys give current ones.
