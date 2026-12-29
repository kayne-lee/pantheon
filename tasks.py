"""Task folder format, loader, and offline hidden-test verifier.

Each task is a directory with:
  task.json          id, prompt, grade_cmd, skill_kinds, split ("dev" | "held_out")
  workspace/         starting files copied for the agent
  hidden_tests/      copied in only after the agent finishes
  solutions/correct/ overlay on workspace that must pass hidden_tests
  solutions/wrong/   overlay on workspace that must fail hidden_tests
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TASKS_DIR = Path(__file__).resolve().parent / "tasks"
VALID_SPLITS = ("dev", "held_out")


def load_task(task_dir):
    """Load and validate one task folder."""
    root = Path(task_dir)
    meta_path = root / "task.json"
    if not meta_path.is_file():
        raise ValueError(f"Missing task.json in {root}")
    meta = json.loads(meta_path.read_text())

    for field in ("id", "prompt", "grade_cmd", "skill_kinds", "split"):
        if field not in meta:
            raise ValueError(f"Missing required field {field!r} in {meta_path}")
    if meta["split"] not in VALID_SPLITS:
        raise ValueError(f"Invalid split {meta['split']!r} in {meta_path}; expected one of {VALID_SPLITS}")
    if not isinstance(meta["skill_kinds"], list) or not meta["skill_kinds"]:
        raise ValueError(f"skill_kinds must be a non-empty list in {meta_path}")
    if not isinstance(meta["grade_cmd"], list) or not meta["grade_cmd"]:
        raise ValueError(f"grade_cmd must be a non-empty list in {meta_path}")

    workspace_dir = root / "workspace"
    test_dir = root / "hidden_tests"
    correct_dir = root / "solutions" / "correct"
    wrong_dir = root / "solutions" / "wrong"
    for name, path in (
        ("workspace", workspace_dir),
        ("hidden_tests", test_dir),
        ("solutions/correct", correct_dir),
        ("solutions/wrong", wrong_dir),
    ):
        if not path.is_dir():
            raise ValueError(f"Missing required directory {name!r} in {root}")

    return {
        "id": meta["id"],
        "prompt": meta["prompt"],
        "grade_cmd": meta["grade_cmd"],
        "skill_kinds": meta["skill_kinds"],
        "split": meta["split"],
        "root": root,
        "workspace_dir": workspace_dir,
        "test_dir": test_dir,
        "correct_dir": correct_dir,
        "wrong_dir": wrong_dir,
    }


def discover_tasks(root=TASKS_DIR, *, split=None):
    """Return all validated tasks under `root`, optionally filtered by split."""
    base = Path(root)
    if not base.is_dir():
        return []
    found = []
    for child in sorted(base.iterdir()):
        if child.is_dir() and (child / "task.json").is_file():
            task = load_task(child)
            if split is None or task["split"] == split:
                found.append(task)
    return found


def _run_grade(workspace_dir, test_dir, grade_cmd, overlay_dir=None, timeout=30.0):
    cmd = [sys.executable if part == "python3" else part for part in grade_cmd]
    with tempfile.TemporaryDirectory(prefix="pantheon-verify-") as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(workspace_dir, work, symlinks=True)
        if overlay_dir is not None:
            shutil.copytree(overlay_dir, work, dirs_exist_ok=True, symlinks=True)
        shutil.copytree(test_dir, work, dirs_exist_ok=True, symlinks=True)
        proc = subprocess.run(
            cmd,
            cwd=str(work),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return proc.returncode, proc.stdout + proc.stderr


def verify_task(task, timeout=30.0):
    """Verify hidden tests fail on untouched and wrong code, and pass on correct code."""
    errors = []

    rc_base, _ = _run_grade(task["workspace_dir"], task["test_dir"], task["grade_cmd"], timeout=timeout)
    if rc_base == 0:
        errors.append("hidden tests unexpectedly passed on untouched workspace")

    rc_wrong, _ = _run_grade(
        task["workspace_dir"], task["test_dir"], task["grade_cmd"],
        overlay_dir=task["wrong_dir"], timeout=timeout,
    )
    if rc_wrong == 0:
        errors.append("hidden tests unexpectedly passed on wrong solution")

    rc_ok, out_ok = _run_grade(
        task["workspace_dir"], task["test_dir"], task["grade_cmd"],
        overlay_dir=task["correct_dir"], timeout=timeout,
    )
    if rc_ok != 0:
        errors.append(f"hidden tests failed on correct solution (exit {rc_ok}): {out_ok.strip()}")

    return {"id": task["id"], "ok": not errors, "errors": errors}


def verify_all(root=TASKS_DIR):
    """Verify every task under `root` without any model calls."""
    return [verify_task(t) for t in discover_tasks(root)]
