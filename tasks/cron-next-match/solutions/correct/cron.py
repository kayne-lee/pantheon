"""5-field cron next-run calculator."""
from datetime import datetime, timedelta


def _parse_field(field, lo, hi, allow_seven_as_zero=False):
    values = set()
    for part in field.split(","):
        if not part:
            raise ValueError(f"Empty cron item in {field!r}")
        step = 1
        if "/" in part:
            base, step_s = part.split("/", 1)
            if not step_s.isdigit() or int(step_s) <= 0:
                raise ValueError(f"Invalid step in {part!r}")
            step = int(step_s)
        else:
            base = part

        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            a, b = base.split("-", 1)
            if not (a.isdigit() and b.isdigit()):
                raise ValueError(f"Invalid range {base!r}")
            start, end = int(a), int(b)
            if start > end:
                raise ValueError(f"Descending range {base!r}")
        elif base.isdigit():
            start = end = int(base)
        else:
            raise ValueError(f"Invalid cron token {base!r}")

        max_ok = 7 if allow_seven_as_zero else hi
        if start < lo or end > max_ok:
            raise ValueError(f"Value out of bounds in {part!r}")
        for v in range(start, end + 1, step):
            values.add(0 if (allow_seven_as_zero and v == 7) else v)
    return values


def next_run(expr, after):
    """Return earliest datetime strictly after `after` matching 5-field cron `expr`."""
    fields = expr.split()
    if len(fields) != 5:
        raise ValueError(f"Expected 5 cron fields, got {len(fields)}")
    minutes = _parse_field(fields[0], 0, 59)
    hours = _parse_field(fields[1], 0, 23)
    days = _parse_field(fields[2], 1, 31)
    months = _parse_field(fields[3], 1, 12)
    weekdays = _parse_field(fields[4], 0, 6, allow_seven_as_zero=True)

    cur = (after + timedelta(minutes=1)).replace(second=0, microsecond=0)
    limit = cur + timedelta(days=366 * 4)
    while cur <= limit:
        if cur.month not in months:
            if cur.month == 12:
                cur = cur.replace(year=cur.year + 1, month=1, day=1, hour=0, minute=0)
            else:
                cur = cur.replace(month=cur.month + 1, day=1, hour=0, minute=0)
            continue
        cron_dow = (cur.weekday() + 1) % 7  # Python Monday=0 -> Cron Sunday=0
        if cur.day not in days or cron_dow not in weekdays:
            cur = (cur + timedelta(days=1)).replace(hour=0, minute=0)
            continue
        if cur.hour not in hours:
            cur = (cur + timedelta(hours=1)).replace(minute=0)
            continue
        if cur.minute not in minutes:
            cur += timedelta(minutes=1)
            continue
        return cur
    raise ValueError(f"No matching time found for {expr!r}")
