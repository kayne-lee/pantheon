# pantheon

Are your skills and MCP servers worth it, or just eating your context?

People load dozens of skills and MCP servers into their coding agent. Each one takes
up context in every session. Pantheon answers two questions about each:

1. **What does it cost?** The context it uses, and the extra tokens and steps.
2. **Does it help?** The same tasks run with and without it, on the model you use now.

**Status: early.** `scan` works and covers the first question for Claude Code. Nothing
here measures the second one yet, and there are no benchmark results. Numbers from
other people's work are labelled as such below.

## Try it

Needs Python 3.9 or newer, and nothing else. It makes no model calls and sends nothing anywhere.

```
git clone https://github.com/kayne-lee/pantheon && cd pantheon
python3 pantheon.py scan
```

It reads Claude Code's session logs on your machine and lists every skill, MCP server,
startup hook and instruction file in your context, what each one costs, and how often
your skills and servers were called. Add `--json` for the full list. The output has no
file paths or config values, but it does name your skills and servers, and it shows the
first line of some startup hooks. Read it before you share it.

Limits: sizes are estimates (characters / 4). Skill bodies and MCP tool definitions
cost more once they load, which is not counted. "0 calls" can mean new or rarely needed,
not useless. Some calls are logged without a server name and are matched by tool name, so
servers with a tool of the same name can both be credited.

Run the tests with `python3 -m unittest`.

## Safety and limits

Benchmark runs pass a `PreToolUse` hook through `--settings` in both arms. It allows file
tools inside the temporary task folder and sandboxed Bash, and blocks file access outside
that folder (including `..` and symlinks) as well as every MCP call. Blocked MCP servers
stay in the context, so their context cost is still measured without side effects. Between
runs, the runner can stop at a run count, dollar cost, or share of your five-hour limit.

**What can still get through:** your own hooks run for real in the full arm, and Bash is
only as contained as Claude Code's built-in sandbox. This is for testing a setup you
already trust; running strangers' skills or MCP servers needs containers ([#28](https://github.com/kayne-lee/pantheon/issues/28)).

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

1. **Scan** (works for Claude Code). What the setup costs, with no model calls.
2. **Setup on and off.** The same tasks with everything loaded and with nothing. First on
   Claude Code with coding tasks.
3. **Narrow down.** If the setup hurts, switch groups of items off to find which ones.
4. **Check again.** Compare models, and flag a result as out of date when the skill, model
   or agent version changes.

The [full roadmap](ROADMAP.md) has the build order, the issues, and why it is built this way.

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
