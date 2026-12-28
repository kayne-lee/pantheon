# pantheon

Does the agent context pantheon actually answer prayers, or just eat offerings?

Pantheon evaluates whether the things people add to an agent's context (skills,
MCP servers, memory, and similar) help it finish tasks, or just cost tokens. It
measures each addition the same way, so the answers can be compared.

**Status: design stage.** There is no harness here yet and no results. Numbers
from other people's work are labelled as such below.

## Why

Skills, MCP servers and memory systems are easy to add and rarely measured. The
prior work collected so far suggests that is a problem:

- SkillsBench reports that skills raise pass rates by about 16 percentage points
  on average, with high variance across models and harnesses.
- Its worst case was a drop of 39.3 points, on work the base model already
  handled well.
- Benefit peaks at roughly 2 to 3 loaded skills, then falls as context fills.
- An ETH Zurich study found developer-written context files improved task
  completion by only about 4%.

These figures were carried over from skillForge's notes and are to be checked
against the original papers.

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
| Skills | One skill, a bundle, or a new version of a skill | Contribution within the bundle |
| MCP servers | Server present or absent, tool descriptions, schemas, number of tools | Tool selection accuracy, argument validity, chain length |
| Memory | None, full history, or a memory system | Recall accuracy, handling of contradicted facts |

All of them report task pass rate, tokens, latency and cost.

## Method

One run is identified by `(task, model, harness, condition, seed, repetition)`.

- **Paired.** Both conditions run the same tasks with the same model, harness
  and seed. The result is the mean per-task difference in percentage points.
- **Repeated.** Agents are non-deterministic, so each cell runs k times (default
  5) and a task's pass rate is a value from 0 to 1.
- **Honest intervals.** 95% confidence intervals come from bootstrapping over
  tasks, not runs, because the claim is about tasks like these.
- **Stopped early.** A sequential test ends a comparison once it is decided. An
  alpha-spending function keeps repeated peeking from inflating false positives.
- **Corrected.** Benjamini-Hochberg across a family of tests, with effect sizes
  next to every p-value and a minimum practical effect set before running.
- **Priced.** Uplift is also reported per 1,000 tokens of context added.
- **Cached.** The run without the addition is computed once per task, model,
  harness and seed, then reused.

### Attribution within a bundle

Additions interact, so helping alone does not mean helping in the setup someone
actually loads. Pantheon estimates each addition's Shapley value: its marginal
contribution averaged over the orders in which the bundle could be assembled.
Exact computation needs 2^n combinations, so it samples permutations, using
antithetic pairs, cached coalitions and stratification by size. Contributions
must sum to the bundle's total uplift, and the sample count is always published.

### Measuring and improving MCP tools

A proxy sits between the client and any MCP server. It forwards calls unchanged,
records them, and can serve different descriptions and schemas over the
originals. The server is never modified, so it can be one nobody here wrote.

The log separates failures by cause: wrong tool, malformed arguments, right tool
with wrong arguments, or right call with an empty result. That points at the fix:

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
3. **MCP conditions.** The recording proxy, tool selection scoring and the
   failure breakdown.
4. **The grid.** A second model and harness, cost per point of uplift, and
   per-task regressions.
5. **Memory conditions.** Multi-session tasks compared with a full-history
   baseline.
6. **Attribution.** Shapley estimates across mixed bundles of skills, servers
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

Background research is in [`research/`](research/).
