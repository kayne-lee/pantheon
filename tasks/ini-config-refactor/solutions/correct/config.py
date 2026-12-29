"""Clean INI config loader."""


def _parse_value(raw):
    val = raw.strip()
    if len(val) >= 2 and val[0] == '"':
        end = val.find('"', 1)
        if end != -1:
            return val[1:end]
    for marker in ("#", ";"):
        idx = val.find(marker)
        if idx != -1:
            val = val[:idx]
    return val.strip()


def load_config(text, defaults=None):
    base = dict(defaults) if defaults else {}
    result = {}
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line[0] in ("#", ";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip()
            result.setdefault(current, dict(base))
        elif "=" in line:
            if current is None:
                raise ValueError(f"Key outside section: {line!r}")
            k, v = line.split("=", 1)
            result[current][k.strip()] = _parse_value(v)
    return result
