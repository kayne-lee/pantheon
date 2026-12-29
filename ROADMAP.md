# Roadmap

**Goal:** tell you whether the skills and MCP servers you have loaded help on the model you
use now, or only use up context.

Each step works on its own and answers one question. Each issue is meant to be one small pull
request, except where it says otherwise.

| Step | Command | Question | Cost to run |
|---|---|---|---|
| 1 | `pantheon scan` | What does my setup cost? | Free |
| 2 | `pantheon setup` | Does the agent take more steps with my setup, or fewer? | 24 runs |
| 3 | `pantheon narrow` | Which items are responsible? | About 60 runs, including step 2 |
| 4 | Check again | Is that still true on this model? | Only what changed |

## How `setup` will work

1. Check for free that the clean session is clean and the full one really loaded everything.
2. Show the number of runs and an estimated cost, and ask.
3. Run 12 tasks, each once with the full setup and once clean, in throwaway folders.
4. Grade each with a hidden test, and count steps, tokens and cost.
5. Say **more steps**, **fewer steps** or **can't tell**, next to how many tasks passed. List
   whatever was not tested.

## Step 1: Scan

Works for Claude Code.

- [#23](https://github.com/kayne-lee/pantheon/issues/23) Count skill bodies and tool definitions once they load
- [#12](https://github.com/kayne-lee/pantheon/issues/12) Find duplicate skills and broken links

## Step 2: Setup on and off

Claude Code and coding tasks only. In build order:

1. [#24](https://github.com/kayne-lee/pantheon/issues/24) Run one task once and record the result
2. [#10](https://github.com/kayne-lee/pantheon/issues/10) Start clean and full sessions, and check them for free
3. [#9](https://github.com/kayne-lee/pantheon/issues/9) Keep runs inside their folder and stop at a limit
4. [#7](https://github.com/kayne-lee/pantheon/issues/7) Task format and the first two tasks
5. [#25](https://github.com/kayne-lee/pantheon/issues/25) Ten more tasks (several pull requests)
6. [#8](https://github.com/kayne-lee/pantheon/issues/8) Turn the runs into an honest verdict
7. [#6](https://github.com/kayne-lee/pantheon/issues/6) Measure the noise (paid)
8. [#17](https://github.com/kayne-lee/pantheon/issues/17) The `setup` command
9. [#26](https://github.com/kayne-lee/pantheon/issues/26) Let tasks call MCP servers the user has approved

[#24](https://github.com/kayne-lee/pantheon/issues/24), [#7](https://github.com/kayne-lee/pantheon/issues/7) and [#8](https://github.com/kayne-lee/pantheon/issues/8) do not depend on each other and can be built at the same time.

Until [#26](https://github.com/kayne-lee/pantheon/issues/26) is done, `setup` blocks MCP calls for safety. It shows what your servers cost, not
whether they help.

**Go or no-go:** [#6](https://github.com/kayne-lee/pantheon/issues/6) runs the same setup against itself. If results vary so much that 24 runs
cannot tell anything, raise the number or stop before releasing `setup`.

## Step 3: Narrow down

1. [#20](https://github.com/kayne-lee/pantheon/issues/20) Test with your own tasks
2. [#27](https://github.com/kayne-lee/pantheon/issues/27) The `narrow` command
3. [#11](https://github.com/kayne-lee/pantheon/issues/11) A closer look at MCP servers, compared with a plain shell

## Step 4: Check again

1. [#18](https://github.com/kayne-lee/pantheon/issues/18) The same skill on an older and a newer model (paid)
2. [#13](https://github.com/kayne-lee/pantheon/issues/13) A format for saved results
3. [#19](https://github.com/kayne-lee/pantheon/issues/19) Flag out-of-date results and run them again

## Later

- [#21](https://github.com/kayne-lee/pantheon/issues/21) Codex, Antigravity, OpenCode and Grok
- [#22](https://github.com/kayne-lee/pantheon/issues/22) Documents and data, then writing and email
- [#28](https://github.com/kayne-lee/pantheon/issues/28) Containers, needed before testing strangers' skills
- [#5](https://github.com/kayne-lee/pantheon/issues/5) Shapley values for bundles

## Decisions

Four ways of building this were tried on 28 and 29 December 2026: two as small working
prototypes, one on real session logs, and one as a [simulation](research/setup-design/README.md).

| Option | Decision | Why |
|---|---|---|
| Our own small runner around `claude -p` | **Use** | It loads the user's own setup, and can switch off single plugins, personal skills and servers without touching the real config |
| Wrap `claude plugin eval` | Not for `setup` | It never loads account connectors, so part of the setup would go untested. It does suit testing one plugin |
| Learn from everyday sessions | Only for `scan` | One user's sessions varied so much that a 20% cost change would take about 19 weeks to see. Logs also make skills look bad, because long sessions use more of them |
| Test items one at a time from the start | No | In the simulation, testing the whole setup first gave better verdicts for the same number of runs |

- **Steps, not tokens, decide the verdict.** A bigger context always costs more tokens, so tokens
  mostly repeat what `scan` shows. Steps are not the whole story either: a setup can take more
  steps and pass more tasks. Both are always shown.
- **Pantheon suggests and never removes.** Your real config is not changed.
- **Provider terms are still open.** Whether a tool may start a user's own `claude` command on
  their subscription needs a clear answer before release. Until then, users start runs
  themselves on their own machine, and published results use an API key.

## What it will not be able to tell you

- **Small effects.** In the simulation, 24 runs caught a setup adding 50% or more steps 95% of
  the time, but one adding 10-22% only 21% of the time.
- **Anything about items the tasks never use.** These are listed as not tested.
- **That "can't tell" means your setup is fine.**

The simulated figures depend on assumptions, some of which [#6](https://github.com/kayne-lee/pantheon/issues/6) will replace with measurements.
