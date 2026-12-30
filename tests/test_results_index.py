"""Offline tests for schema/result-v1.json validator and index builder."""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_results_index as idx  # noqa: E402


def _example() -> dict:
    return json.loads((ROOT / "schema" / "examples" / "example-only-skill.json").read_text(encoding="utf-8"))


class ResultIndexTests(unittest.TestCase):
    def test_example_fixture_is_valid(self) -> None:
        self.assertEqual(idx.validate_result(_example()), [])

    def test_rejects_missing_content_hash_k_and_ci(self) -> None:
        bad = _example()
        bad["item"]["content_hash"] = ""
        bad["measurement"]["k"] = 0
        bad["measurement"]["pass_ci"] = [0.1]
        errs = idx.validate_result(bad)
        self.assertTrue(any("content_hash" in e for e in errs))
        self.assertTrue(any("measurement.k" in e for e in errs))
        self.assertTrue(any("pass_ci" in e for e in errs))

    def test_keeps_dev_and_heldout_separate_and_ignores_examples(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            ex = _example()
            (folder / "example-only-skill.json").write_text(json.dumps(ex), encoding="utf-8")

            held = copy.deepcopy(ex)
            held["measurement"]["split"] = "heldout"
            held["provenance"]["submitter_type"] = "community"
            (folder / "real_heldout.json").write_text(json.dumps(held), encoding="utf-8")

            dev = copy.deepcopy(ex)
            dev["measurement"]["split"] = "dev"
            dev["provenance"]["submitter_type"] = "maintainer"
            (folder / "real_dev.json").write_text(json.dumps(dev), encoding="utf-8")

            out = idx.build_index(folder)
            self.assertEqual(len(out["entries"]), 1)
            entry = out["entries"][0]
            self.assertEqual(len(entry["heldout"]), 1)
            self.assertEqual(entry["heldout"][0]["label"], "community-unverified")
            self.assertEqual(len(entry["dev"]), 1)
            self.assertEqual(entry["dev"][0]["label"], "maintainer-run")

    def test_repo_results_dir_has_no_example_entries(self) -> None:
        out = idx.build_index(ROOT / "results")
        for entry in out["entries"]:
            for split in ("dev", "heldout"):
                for row in entry[split]:
                    self.assertFalse(row["file"].startswith("example-only-"))


if __name__ == "__main__":
    unittest.main()
