# Which way of finding harmful skills works best?

A simulation, not a test of real agents. It compares ways to tell a user which skills,
instruction files or MCP servers to switch off, and what each way costs in extra agent runs.

- `world.py`: the simulated users and scoring. `stress.py`: changed assumptions.
- `s_items.py`, `s_setup.py`, `s_hybrid.py`, `s_passive.py`: the competing methods.
- `tournament.py`: the final comparison. Takes several minutes.

## Result

Averages over six harsher scenarios (suite C), 200 users each, on seeds from 3,000,000 that no
method was tuned on. There, hard tasks trigger more skills, about 15% of the items that are not
always on are essential when used, and past logs carry no pass or fail. Two scenarios assume an
average setup adds about 20% to cost. "Gain" combines cost and pass rate; higher is better.

| Method | Extra runs | Gain | Users left worse off | Harmful items found |
|---|---|---|---|---|
| One item at a time, shared baseline, 120 runs | 110 | 0.218 | 10% | 92% |
| Public table, then 30 runs | 30 | 0.200 | 12% | 94% |
| One item at a time, 60 runs | 57 | 0.186 | 14% | 87% |
| **Whole setup, then groups, 60 runs** | **49** | **0.162** | **4%** | **58%** |
| One item at a time, 30 runs | 29 | 0.157 | 17% | 82% |
| **Whole setup, then groups, 30 runs** | **25** | **0.137** | **7%** | **52%** |
| Public table only | 0 | 0.130 | 19% | 68% |
| Switching items off during normal work, 100 sessions | 0 | 0.107 | 28% | 70% |
| Current PLAN.md, 12 runs per item | 300 | 0.091 | 23% | 41% |
| Logs and static scan only | 0 | 0.067 | 38% | 97% |
| Whole setup, then plain halving | 32 | 0.030 | 1% | 7% |
| Remove everything | 0 | -0.004 | 49% | 100% |

**Whole setup, then groups** compares the full setup with a clean one and stops if there is no
clear harm. Otherwise it runs each task with two complementary random halves of the items and
estimates every item from all runs together. It has the lowest risk of the useful methods.

## What held up

- The current plan loses to several methods that use a tenth of its runs.
- Plain halving is safe but finds almost nothing, because setups have several culprits.
- Removing everything helps bloated setups and hurts good ones.
- Logs and a static scan cannot decide alone.
- Never cutting items seen fewer than twice in the logs was tested on seeds from 4,000,000. It
  halved wrongly cut items but did not clearly change the share of users left worse off.

## Limits

- The ranking holds only under these assumptions. Many are guesses, marked ASSUMED in `world.py`,
  including the public table's coverage and how well it transfers to a user.
- The table is free to users, not to the project: 100 pairs for 30 items is 6,000 runs.
- It cannot show that any real skill helps or harms, or that a model release changed anything.
- `setup_30` and `setup_60` may use up to 34 and 68 runs.
- The table was not combined with the whole-setup method.
