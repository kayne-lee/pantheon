"""Wrong cron matcher: uses Python weekday (Monday=0) instead of cron weekday (Sunday=0)."""
from datetime import datetime, timedelta


def _parse_field(field, lo, hi):
    values = set()
    for part in field.split(","):
        step = 1
        if "/" in part:
            part, step_s = part.split("/", 1)
            step = int(step_s)
            if step <= 0:
                raise ValueError("bad step")
        if part == "*":
            s, e = lo, hi
        elif "-" in part:
            a, b = part.split("-", 1)
            s, e = int(a), int(b)
            if s > e:
                raise ValueError("bad range")
        else:
            s = e = int(part)
        if s < lo or e > hi:
            raise ValueError("out of bounds")
        values.update(range(s, e + 1, step))
    return values


def next_run(expr, after):
    fields = expr.split()
    if len(fields) != 5:
        raise ValueError("need 5 fields")
    mins = _parse_field(fields[0], 0, 59)
    hrs = _parse_field(fields[1], 0, 23)
    days = _parse_field(fields[2], 1, 31)
    mons = _parse_field(fields[3], 1, 12)
    dows = _parse_field(fields[4], 0, 7)
    cur = (after + timedelta(minutes=1)).replace(second=0, microsecond=0)
    for _ in range(60 * 24 * 400):
        if cur.month in mons and cur.day in days and cur.weekday() in dows and cur.hour in hrs and cur.minute in mins:
            return cur
        cur += timedelta(minutes=1)
    raise ValueError("no match")
