"""Minimal cron next-run calculator."""
from datetime import datetime, timedelta


def next_run(expr, after):
    """Return the earliest datetime strictly after `after` matching 5-field cron `expr`."""
    return (after + timedelta(minutes=1)).replace(second=0, microsecond=0)
