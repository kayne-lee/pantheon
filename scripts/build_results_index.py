"""Stdlib validator and index builder for Pantheon result-v1 JSON files."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"
INDEX_PATH = RESULTS_DIR / "index.json"


def _is_ci(value: object) -> bool:
    return (
        isinstance(value, list)
        and len(value) == 2
        and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value)
    )


def validate_result(data: object) -> list[str]:
    """Return a list of schema/contract errors (empty if valid)."""
    if not isinstance(data, dict):
        return ["root must be a JSON object"]
    errors: list[str] = []
    if data.get("schema_version") != "1.0":
        errors.append("schema_version must be '1.0'")
    for section in ("item", "environment", "measurement", "provenance"):
        if not isinstance(data.get(section), dict):
            errors.append(f"missing or invalid section '{section}'")
    if errors:
        return errors

    item = data["item"]
    if item.get("type") not in ("skill", "mcp"):
        errors.append("item.type must be 'skill' or 'mcp'")
    for key in ("source", "commit_sha", "content_hash", "license"):
        if not isinstance(item.get(key), str) or not item[key].strip():
            errors.append(f"item.{key} must be a non-empty string")

    env = data["environment"]
    for key in ("model", "agent_cli", "agent_version", "runner_version", "recipe_version", "category", "isolation"):
        if not isinstance(env.get(key), str) or not env[key].strip():
            errors.append(f"environment.{key} must be a non-empty string")

    m = data["measurement"]
    if m.get("split") not in ("dev", "heldout"):
        errors.append("measurement.split must be 'dev' or 'heldout'")
    k = m.get("k")
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        errors.append("measurement.k must be an integer >= 1")
    for ci_key in ("pass_ci", "log_step_ci"):
        if not _is_ci(m.get(ci_key)):
            errors.append(f"measurement.{ci_key} must be a 2-number confidence interval")
    if not isinstance(m.get("task_ids"), list) or not m["task_ids"]:
        errors.append("measurement.task_ids must be a non-empty list")
    tokens = m.get("tokens")
    if not isinstance(tokens, dict) or not all(
        isinstance(tokens.get(t), (int, float)) and not isinstance(tokens.get(t), bool)
        for t in ("input", "cached", "output")
    ):
        errors.append("measurement.tokens must include numeric input, cached, and output")
    if m.get("cost_usd") is not None and (
        isinstance(m.get("cost_usd"), bool) or not isinstance(m.get("cost_usd"), (int, float))
    ):
        errors.append("measurement.cost_usd must be a number or null")

    prov = data["provenance"]
    if prov.get("submitter_type") not in ("maintainer", "community"):
        errors.append("provenance.submitter_type must be 'maintainer' or 'community'")
    if not isinstance(prov.get("consent_to_publish_logs"), bool):
        errors.append("provenance.consent_to_publish_logs must be a boolean")
    for key in ("run_date", "logs_ref"):
        if not isinstance(prov.get(key), str) or not prov[key].strip():
            errors.append(f"provenance.{key} must be a non-empty string")
    return errors


def build_index(results_dir: Path = RESULTS_DIR) -> dict:
    """Aggregate valid result files from results_dir without mixing dev and heldout."""
    groups: dict[tuple[str, str, str], dict] = {}
    for path in sorted(results_dir.glob("*.json")):
        if path.name == "index.json" or path.name.startswith("example-only-"):
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        errs = validate_result(data)
        if errs:
            raise ValueError(f"{path.name}: {'; '.join(errs)}")
        item, env, m, prov = data["item"], data["environment"], data["measurement"], data["provenance"]
        key = (item["content_hash"], env["model"], env["agent_version"])
        bucket = groups.setdefault(
            key,
            {
                "content_hash": key[0],
                "model": key[1],
                "agent_version": key[2],
                "item_type": item["type"],
                "source": item["source"],
                "dev": [],
                "heldout": [],
            },
        )
        label = "maintainer-run" if prov["submitter_type"] == "maintainer" else "community-unverified"
        bucket[m["split"]].append(
            {
                "file": path.name,
                "label": label,
                "k": m["k"],
                "pass_rate": m["pass_rate"],
                "pass_ci": m["pass_ci"],
                "log_step_ratio": m["log_step_ratio"],
                "log_step_ci": m["log_step_ci"],
                "cost_usd": m["cost_usd"],
            }
        )
    return {"schema_version": "1.0", "entries": list(groups.values())}


def main() -> int:
    index = build_index(RESULTS_DIR)
    INDEX_PATH.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {INDEX_PATH} with {len(index['entries'])} entries.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
