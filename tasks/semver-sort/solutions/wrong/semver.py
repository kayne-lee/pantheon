"""Partially fixed semver sort that sorts prerelease after release."""


def sort_versions(versions):
    def key(v):
        core = v.split("+", 1)[0]
        base, *rest = core.split("-", 1)
        nums = tuple(int(x) for x in base.split("."))
        return (nums, rest[0] if rest else "")
    return sorted(versions, key=key)
