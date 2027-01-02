"""Half-open interval merge and subtraction."""


def merge_intervals(intervals):
    valid = sorted((s, e) for s, e in intervals if s < e)
    if not valid:
        return []
    merged = [valid[0]]
    for s, e in valid[1:]:
        ps, pe = merged[-1]
        if s <= pe:
            merged[-1] = (ps, max(pe, e))
        else:
            merged.append((s, e))
    return merged


def subtract_interval(intervals, cut):
    merged = merge_intervals(intervals)
    cs, ce = cut
    if cs >= ce:
        return merged
    out = []
    for s, e in merged:
        if ce <= s or cs >= e:
            out.append((s, e))
        else:
            if s < cs:
                out.append((s, cs))
            if ce < e:
                out.append((ce, e))
    return out
