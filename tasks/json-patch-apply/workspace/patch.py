"""Minimal JSON Patch helper."""
import copy


def apply_patch(doc, ops):
    """Apply a list of RFC 6902 patch ops and return the patched document."""
    out = copy.deepcopy(doc)
    for op in ops:
        if op["op"] == "add":
            key = op["path"].lstrip("/")
            out[key] = op["value"]
    return out
