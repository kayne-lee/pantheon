# Build plan

> **Partly replaced.** The [reviews](research/plan-review/) and the
> [simulation](research/simulation/README.md) argued against building this as written. The
> order of work is now the [README roadmap](README.md#roadmap): scan, whole setup on and off,
> narrow down, then check again on new models. Claude Code comes first. The milestones below
> are kept for their detail, not their order.

**Goal:** tell people whether each skill and MCP server in their setup helps or
hurts **on the model they use now**, for a small part of their plan.

Agents: Claude Code (`claude`), Antigravity (`agy`), Codex (`codex`), OpenCode
(`opencode`) and Grok (`grok`). Skills and MCP servers are both in the first
version. Memory follows later.

## Why

A setup tuned for one model can hold back the next. Instructions that made up for an
older model's weaknesses become extra work for a newer one.

- Anthropic says it was [overconstraining Claude Code](https://claude.com/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models)
  through its system prompt, CLAUDE.md files and skills. It removed over 80% of
  that system prompt for models such as Opus 5 with no measurable loss on its
  coding tests.
- [A study of 1,251 skills on four models](https://arxiv.org/html/2610.32322) judged
  whether each model still needed each skill. 37% of skills got contradictory
  answers between models, so a verdict has to be made per model.
- [A study of harmful skills](https://arxiv.org/html/2608.11888) looked at 182 cases
  where a skill made the agent much slower or costlier. 114 came from too much
  procedure, mostly excessive checking, and not from the length of the text.
- Skills still help in the right place:
  [+16.6 points on average](https://arxiv.org/html/2602.12670v4) in one benchmark
  and [about zero](https://arxiv.org/html/2603.15401) in another.

No controlled test was found of skills hurting Opus 5.6 in particular. Users report
it; pantheon should measure it.

So the main result is a grid, not one score:

| | Older model | Newer model |
|---|---|---|
| Skill A | helps | helps |
| Skill B | helps | no effect: consider removing |
| Skill C | no effect | hurts: remove or shorten |

(An illustration, not results.)

## How someone uses it

```
pantheon scan                        what my setup costs me, no model calls
pantheon setup                       my whole setup against a clean one
pantheon check ./my-skill            quick check on the agent I use
pantheon check --mcp ./server.json   the same for an MCP server
pantheon check ./my-skill --more     add tasks to the same result
pantheon check ./my-skill --agent codex
pantheon check ./my-skill --models old,new   is it still worth it after an upgrade?
```

`setup` is the place to start: skills, servers and instruction files such as
CLAUDE.md, all on against all off. If the full setup does no harm, there may be
nothing to fix. If it does, `check` finds which part is responsible.

Before spending anything, `check` prints the number of runs and an estimate, then
asks. An illustration of the layout, not a result:

```
my-skill on codex, category: writing
  With the skill      5 of 6 tasks passed
  Without             4 of 6 tasks passed
  Tokens per task     +18%
  Steps per task      9, up from 6
  Verdict             can't tell yet. Run --more to add 6 tasks.
```

## Keeping it cheap

One trivial prompt ("reply ok") was sent to each agent on 28 December 2026, on one
machine. The clean Codex and Grok figures come from a similarly short prompt:

| Agent | Input tokens, normal setup | Clean session |
|---|---|---|
| Claude Code | 38,300 | 31,900 |
| Grok | 20,000 | 12,900 |
| Antigravity | 17,600 | not tested |
| Codex | 15,600 | 11,700 |
| OpenCode | about 14,900 (refused: the local model's window was too small) | not tested |

Much of this can be cached and billed at less, but every run pays it. So the
number of runs and turns matters more than the length of the task.

| Level | Runs | What it can tell you |
|---|---|---|
| **Scan** | 0 | Estimated tokens each skill or server's tool list adds, duplicates, descriptions that are too long |
| **Quick check** | 12: 6 tasks, with and without | A large help or a large harm. Often "can't tell" |
| **More** | 12 at a time, up to a limit the user sets | Narrows the answer, stops once it is clear |
| **Published result** | Hundreds, paid for by the project | Effects of roughly 10 points |

- **Look up before running.** If a published result exists for that skill, agent
  and model, show it for free.
- **Short tasks.** Each should finish within about 10 turns.
- **Hard limits.** A token cap per run and per check, enforced by pantheon, since
  not every agent has its own limit.
- **The user's own model by default.** A cheaper model would answer a different
  question. The result names the model and applies only to it.
- **Two models cost twice as much,** and showing that a skill's effect changed
  between them needs about twice the tasks again. Published results should carry
  most of that load.
- **Target:** a quick check uses under 5% of a five-hour allowance on a basic paid
  plan. This is a goal, not a measurement. Milestone 1 tests whether it is
  realistic.

The trade-off cannot be removed: 6 tasks cannot detect a 10-point effect. The
quick check must say "can't tell" rather than guess.

## Categories

Separate benchmarks per category, because one average hides the answer. A writing
skill should not be scored on fixing bugs. Three to start:

| Category | Example tasks | Graded by |
|---|---|---|
| **Development** | Fix a bug, add a feature, write a test | Hidden tests |
| **Documents and data** | Fill a spreadsheet, extract from a PDF, build a report | Checks on the output file |
| **Writing and email** | Draft a reply, rewrite for a reader, summarize a thread | Checklist (facts kept, length, nothing invented), then a blind comparison by a model |

- **Email starts inside writing**, because drafting is graded the same way. It
  becomes its own category when tasks involve acting on a mailbox (sorting,
  scheduling), which need a mock inbox.
- **Development goes first.** Tests give a clear pass or fail. Writing goes last,
  because grading taste is the least reliable part and costs extra model calls.
- **Later:** research, design, and operations.
- **Process skills** (planning, debugging, review) are scored on the category they
  are used in. They have no category of their own.
- **Every check includes one task from another category**, to catch a skill that
  gets in the way of unrelated work.
- **Scores are compared only within a category.** There is no overall score.
- The skill's author can suggest a category. The user can override it.

MCP servers use the same three categories, but a server needs tasks that call for
what it connects to. The first ones cover servers that run locally without an
account: files and a database.

Generic tasks cannot test a skill about one company's rules or one person's voice.
Those need the user's own tasks, which is milestone 7.

## Supporting five agents

Each agent gets a small adapter: install the skill, run a prompt, read back the
result and tokens. All five have a scripted mode with JSON output.

| Agent | Command | Project skill folder |
|---|---|---|
| Claude Code | `claude -p --output-format json` | `.claude/skills` |
| Codex | `codex exec --json` | `.agents/skills` |
| Antigravity | `agy -p --output-format json` | `.agents/skills` |
| OpenCode | `opencode run --format json` | `.opencode/skills`, also reads the two above |
| Grok | `grok -p --output-format json` | `.agents/skills`, but only in a trusted folder, so the throwaway home folder is used instead |

### What is measured

Passing the task is not enough, because much of the harm shows up as wasted work:

1. Task passed or failed
2. Tokens, steps and time
3. Extra checking: repeated test runs and re-reading, counted from the log
4. Whether the skill or server was used at all

A skill that keeps the same pass rate but doubles the steps counts as harmful.
Each result ends in one of: **keep**, **shorten**, **remove**, or **can't tell**.
"Shorten" is a suggestion to test, by running the shorter version the same way.

### With and without

Every check runs the same tasks in two fresh sessions:

| | Skill | MCP server |
|---|---|---|
| **Without** | No personal skills or servers | Built-in tools only |
| **With** | The same, plus this one skill | The same, plus this one server |

The full study adds a third arm for servers, server only, as the
[benchmark proposal](research/README.md) explains. A quick check leaves it out to
save runs.

Agents normally load the user's personal skills into both sides. On the test
machine Grok listed 79. A test on 28 December 2026 checked whether they can be
switched off while staying logged in, by adding one made-up skill and listing what
the agent could see:

| Agent | Without | With | How |
|---|---|---|---|
| Claude Code | Built-in skills only | Built-in plus the test skill | `--setting-sources project --strict-mcp-config` |
| Codex | Five skills from bundled plugins | Those five plus the test skill | Empty home folder, original `CODEX_HOME`, `--ignore-user-config`, `skills.bundled.enabled=false` |
| Grok | Built-in skills only | Built-in plus the test skill (seen in `grok inspect`, not yet in a live run) | Empty home folder holding only the test skill, original `GROK_HOME` |
| Antigravity, OpenCode | Not tested | Not tested | |

Skills built into an agent stay on in both sides, so they cancel out. The report
lists them. The same method still has to be tested with an MCP server.

A second mode, **my setup**, leaves everything on except the item under test. It
answers "does it help me?" and is never published.

Pantheon reports the effect within each agent. It does not rank agents against each
other.

### SDK or command line

**Use the command line tools.** The SDKs were checked and do not fit:

- **Login.** Anthropic does not allow other developers' products to
  [offer claude.ai login or its rate limits](https://code.claude.com/docs/en/agent-sdk/overview)
  through its Agent SDK without approval, and asks for an API key. The
  [Antigravity SDK](https://antigravity.google/docs/sdk/authentication) defaults to
  an API key too. Users would pay separately instead of using their plan.
- **Coverage.** No Grok SDK was found, so one adapter would use the command line
  anyway.
- **No cleaner.** Claude's SDK also
  [loads personal skills by default](https://code.claude.com/docs/en/agent-sdk/skills)
  and needs the same setting to stop it.

An API key option can be added later for automated checks and published results.

## What already exists

`claude plugin eval` compares a plugin with and without, on Claude only, using
cases its author wrote. A plugin can bundle skills and servers; pantheon tests a
single skill or server directly. SkillsBench and SWE-Skills-Bench publish results at a size
no ordinary user would run. Pantheon's place is between them: any of five agents,
shared tasks per category, at a cost a user will accept.

## Milestones

### 1. Prove it on two models

Claude Code only, on Opus 5.5 and Opus 5.6, with clean sessions, token caps, 6 development tasks for
skills and 6 file or database tasks for servers. Run by script, with no polished
interface.

**Done when:** a deliberately helpful, a useless and a harmful test item are told
apart, for skills and for servers, a deliberately over-detailed skill has been
compared on both models, and the real cost of a quick check is known. If they cannot
be told apart at an acceptable cost, stop and rethink here.

### 2. The command

`scan`, `setup` and `check`, the estimate and confirmation, `--more`, and a plain report
that lists tasks made worse.

**Done when:** someone who has not seen the project gets a result from one command.

### 3. All five agents

Codex first, then Grok, Antigravity and OpenCode.

**Done when:** the same test items give a valid result on all five, and clean sessions
are confirmed on each by checking that no personal skill or server is visible.

### 4. Documents and data

12 or more tasks, so `--more` has tasks to add. Development grows to the same size.

**Done when:** every task passes with a known correct answer, fails with an empty
one, and passes neither always nor never without a skill.

### 5. Writing and email

Checklist grading plus the blind comparison.

**Done when:** the model judge agrees with human choices on a labelled set at a
rate fixed beforehand. If it does not, ship the checklist alone.

### 6. Published results

Run popular skills and servers at full size on several models, and again when a
major model ships, following the
[benchmark proposal](research/README.md), including the length-matched placebo.

**Done when:** a SkillsBench result is reproduced or the difference explained, and
`check` shows published results before spending anything.

### 7. Your own tasks

A user turns something they really do into a private task.

**Done when:** a skill specific to one user can be checked without sharing
anything.

### 8. Bundles, then memory

"Which of my skills and servers should I remove?", then memory.

**Done when:** each has its own plan. Not detailed until single checks work.

## Safety

- Skills and servers are untrusted and the agent runs without asking. Each run gets a throwaway
  folder and the agent's own sandbox, with a container as an option.
- Logins stay with each agent. Pantheon never reads or copies credentials.
- Nothing is uploaded. Sharing results is a separate, later decision.

## Risks

1. **Quick checks may answer "can't tell" too often** to be useful. Milestone 1
   tests this first.
2. **Clean sessions may not be possible** on Antigravity and OpenCode while keeping
   the user's login. An agent's update could also break it on the others.
3. **Agents update often** and can break an adapter or shift results. Every result
   records the agent version.
4. **Provider terms** on scripted use of a subscription need checking for all five
   before release. The Claude rule above is about its SDK; whether it also covers a
   tool that starts the user's own `claude` command needs a clear answer.
