# How should `setup` spend its runs?

A simulation, not a test of real agents. It compares ways to spend a small number of runs on two
questions: does this setup cost extra steps, and which items cause it?

```
python3 research/setup-design/setup_designs.py    # needs numpy, takes several minutes
```

The simulated users are shaped like one real scan: 80 items, about 70% never called in 30 days,
24,000 tokens in total. How much each item helps or hurts is assumed.

## Result

| Design | Runs | Right about steps | Harmful items found | Helpful items wrongly flagged | Users left worse off | Blames an item when nothing is wrong |
|---|---|---|---|---|---|---|
| **Whole setup first, then one item at a time (E)** | 24 | **70%** | 40% | 7% | 3% | 4% |
| | 60 | **83%** | 54% | 8% | 2% | 4% |
| Whole setup, then random halves (B) | 24 | 51% | 46% | 7% | 6% | 31% |
| | 60 | 56% | 56% | 8% | 4% | 36% |
| Everything, called items only, nothing (C) | 24 | 43% | 14% | 2% | 1% | 3% |
| | 60 | 68% | 28% | 2% | 1% | 8% |
| Most-used items alone (D) | 24 | 57% | 15% | 2% | 2% | 5% |
| | 60 | 70% | 32% | 3% | 1% | 14% |

Each figure comes from 2,000 simulated users on seeds not used while writing the designs. Monte
Carlo error is at most 1.5 points. All four designs report extra steps for a setup that does
nothing about 5% of the time.

**E is the best choice overall.** B finds slightly more harmful items, but often blames an innocent
one.

## What `setup` can detect

Chance of reporting more steps, by the true increase:

| Runs | +10-22% | +22-49% | +50% or more |
|---|---|---|---|
| 12 | 16% | 28% | 74% |
| **24** | 21% | 56% | 95% |
| 60 | 45% | 85% | 100% |

## What this means for pantheon

- **Use 24 runs: 12 tasks, once with the setup and once without.** Repeating fewer tasks was worse:
  12 tasks once each were right 73% of the time, 4 tasks three times each 56%.
- **The tasks must use the items.** At 60 runs, E found 54% of harmful items with tasks that matched
  the user's work, 13% with generic tasks, and none when the tasks triggered nothing.
- **Do not judge on tokens.** They flagged a setup that only adds context as costly 98-100% of the
  time.
- **More steps does not mean harmful.** Some setups take more steps and also pass more tasks. For
  17% of users (E, 60 runs), the steps verdict pointed the opposite way to the overall effect.

## Limits

- Item effects, how often items are used, and what a pass is worth are guesses, marked ASSUMED in
  the code.
- If "never called" items are really needed in about 1% of sessions, switching them off left 13% of
  users worse off with E. Pantheon should suggest, never remove.
- If a pass is worth twice as much as assumed, that 17% becomes 32%.
- Part of E's lead in finding items comes from a less cautious rule for flagging them.
- Startup hooks and instruction files are not modelled.
- B is a short version of the method in [the earlier simulation](../simulation/README.md), so its
  figures differ from the ones there.
