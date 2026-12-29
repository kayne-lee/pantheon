"""Semantic version 2.0 sorting."""
import re

_SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)"
    r"(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)


def _sort_key(version):
    if not isinstance(version, str):
        raise ValueError(f"Invalid version: {version!r}")
    match = _SEMVER_RE.match(version)
    if not match:
        raise ValueError(f"Invalid semver: {version!r}")
    major, minor, patch = int(match.group(1)), int(match.group(2)), int(match.group(3))
    pre = match.group(4)
    if pre is None:
        return (major, minor, patch, 1, ())
    parts = tuple(
        (0, int(ident)) if ident.isdigit() else (1, ident)
        for ident in pre.split(".")
    )
    return (major, minor, patch, 0, parts)


def sort_versions(versions):
    """Return a new list of SemVer 2.0 strings sorted in ascending precedence."""
    return sorted(versions, key=_sort_key)
