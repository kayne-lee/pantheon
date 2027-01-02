"""Interval helpers."""


def merge_intervals(intervals):
    if not intervals:
        return []
    merged = [intervals[0]]
    for s, e in intervals[1:]:
        ps, pe = merged[-1]
        if s < pe:
            merged[-1] = (ps, max(pe, e))
        else:
            merged.append((s, e))
    return merged


def subtract_interval(intervals, cut):
    return merge_intervals(intervals)
