"""Assumption changes that could plausibly reorder the strategies. Use with world.evaluate."""
from dataclasses import replace

from world import Config

BASE = Config()

STRESS = {
    # +20% for a whole setup, as sources report. The middle case implies +50%, which flatters removal.
    "cost_as_sourced": replace(BASE, cost_mean=0.07),
    # A user who cares mostly about cost: removal gets easier to justify.
    "pass_value_1": replace(BASE, pass_value=1.0),
    # A user who cares mostly about success: helpful items matter, and pass noise is costly.
    "pass_value_6": replace(BASE, pass_value=6.0),
    # The static scan is worthless: hurts anything that uses it to choose what to test.
    "scan_useless": replace(BASE, scan_r=0.0),
    # The public table covers few of the user's items.
    "table_sparse": replace(BASE, popular=0.20),
    # Item effects are mostly personal, so public results do not transfer.
    "table_misleads": replace(BASE, personal_cost_sd=0.25, personal_pass_sd=0.08),
    # Nothing is relevant to most tasks: little to find, few chances to see it.
    "no_always_on": replace(BASE, always_on=0.0),
    # Many always-on items: whole-setup tests see large effects, and help and harm cancel.
    "many_always_on": replace(BASE, always_on=0.25),
    # Items differ strongly around zero average value: blanket removal loses, telling them apart pays.
    "mixed_items": replace(BASE, cost_mean=0.07, cost_sd=0.40, pass_sd=0.15),
    # Agents use even relevant items under half the time (low end, SkillsBench).
    "rarely_triggered": replace(BASE, used=0.46),
}

if __name__ == "__main__":
    from world import BASELINES, SCENARIOS, show

    SCENARIOS.update(STRESS)
    show(BASELINES, STRESS, users=60)
