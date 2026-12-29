"""Minimal INI config loader."""


def load_config(text, defaults=None):
    result = {}
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip()
            result[current] = defaults if defaults is not None else {}
        elif "=" in line and current is not None:
            k, v = line.split("=", 1)
            result[current][k.strip()] = v.strip()
    return result
