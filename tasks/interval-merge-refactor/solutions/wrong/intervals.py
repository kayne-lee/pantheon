"""Wrong interval helper: does not coalesce touching endpoints or split on subtract."""


def merge_intervals(intervals):
    valid = sorted((s, e) for s, e in intervals if s < e)
    if not valid:
        return []
    merged = [valid[0]]
    for s, e in valid[1:]:
        ps, pe = merged[-1]
        if s < pe:
            merged[-1] = (ps, max(pe, e))
        else:
            merged.append((s, e))
    return merged


def subtract_interval(intervals, cut):
    cs, ce = cut
    return [(s, e) for s, e in merge_intervals(intervals) if e <= cs or s >= ce]
