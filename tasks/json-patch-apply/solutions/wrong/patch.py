"""Wrong patch implementation: forgets JSON Pointer ~1/~0 unescaping."""
import copy


def apply_patch(doc, ops):
    out = copy.deepcopy(doc)
    for op in ops:
        parts = op["path"].lstrip("/").split("/")
        cur = out
        for p in parts[:-1]:
            cur = cur[p]
        if op["op"] == "add":
            if isinstance(cur, list) and parts[-1] == "-":
                cur.append(op["value"])
            else:
                cur[parts[-1]] = op["value"]
        elif op["op"] == "replace":
            cur[parts[-1]] = op["value"]
        elif op["op"] == "remove":
            del cur[parts[-1]]
        else:
            raise ValueError("unsupported")
    return out
