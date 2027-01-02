"""RFC 6902 JSON Patch subset implementation."""
import copy


def _decode(token):
    return token.replace("~1", "/").replace("~0", "~")


def _split_pointer(path):
    if not isinstance(path, str) or not path.startswith("/"):
        raise ValueError(f"Invalid JSON pointer: {path!r}")
    return [_decode(part) for part in path[1:].split("/")]


def _resolve_parent(root, parts):
    cur = root
    for token in parts[:-1]:
        if isinstance(cur, dict):
            if token not in cur:
                raise ValueError(f"Missing key {token!r}")
            cur = cur[token]
        elif isinstance(cur, list):
            if not token.isdigit():
                raise ValueError(f"Invalid list index {token!r}")
            idx = int(token)
            if idx < 0 or idx >= len(cur):
                raise ValueError(f"Index out of range: {idx}")
            cur = cur[idx]
        else:
            raise ValueError(f"Cannot traverse into {type(cur).__name__}")
    return cur, parts[-1]


def _add(root, path, value):
    parent, key = _resolve_parent(root, _split_pointer(path))
    if isinstance(parent, dict):
        parent[key] = copy.deepcopy(value)
    elif isinstance(parent, list):
        if key == "-":
            parent.append(copy.deepcopy(value))
        elif key.isdigit():
            idx = int(key)
            if idx < 0 or idx > len(parent):
                raise ValueError(f"Index out of range: {idx}")
            parent.insert(idx, copy.deepcopy(value))
        else:
            raise ValueError(f"Invalid list index {key!r}")
    else:
        raise ValueError("Parent is not a container")


def _remove(root, path):
    parent, key = _resolve_parent(root, _split_pointer(path))
    if isinstance(parent, dict):
        if key not in parent:
            raise ValueError(f"Missing key {key!r}")
        return parent.pop(key)
    if isinstance(parent, list):
        if not key.isdigit():
            raise ValueError(f"Invalid list index {key!r}")
        idx = int(key)
        if idx < 0 or idx >= len(parent):
            raise ValueError(f"Index out of range: {idx}")
        return parent.pop(idx)
    raise ValueError("Parent is not a container")


def _replace(root, path, value):
    parent, key = _resolve_parent(root, _split_pointer(path))
    if isinstance(parent, dict):
        if key not in parent:
            raise ValueError(f"Missing key {key!r}")
        parent[key] = copy.deepcopy(value)
    elif isinstance(parent, list):
        if not key.isdigit():
            raise ValueError(f"Invalid list index {key!r}")
        idx = int(key)
        if idx < 0 or idx >= len(parent):
            raise ValueError(f"Index out of range: {idx}")
        parent[idx] = copy.deepcopy(value)
    else:
        raise ValueError("Parent is not a container")


def apply_patch(doc, ops):
    """Apply RFC 6902 patch ops without mutating `doc`."""
    out = copy.deepcopy(doc)
    for op in ops:
        kind = op.get("op")
        if kind == "add":
            _add(out, op["path"], op["value"])
        elif kind == "remove":
            _remove(out, op["path"])
        elif kind == "replace":
            _replace(out, op["path"], op["value"])
        elif kind == "move":
            val = _remove(out, op["from"])
            _add(out, op["path"], val)
        else:
            raise ValueError(f"Unsupported op: {kind!r}")
    return out
