"""Wrong config loader that strips inline comments inside quotes."""


def load_config(text, defaults=None):
    result = {}
    current = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].split(";", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip()
            result[current] = dict(defaults) if defaults else {}
        elif "=" in line:
            if current is None:
                raise ValueError("Key outside section")
            k, v = line.split("=", 1)
            result[current][k.strip()] = v.strip().strip('"')
    return result
