"""Mutation grader: agent's test_limiter.py must pass on limiter.py and fail on 3 mutants."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

MUTANTS = {
    "no_capacity_cap": """\
import time
class TokenBucket:
    def __init__(self, capacity, rate_per_sec, clock=time.monotonic):
        if capacity <= 0 or rate_per_sec <= 0:
            raise ValueError("capacity and rate_per_sec must be positive")
        self.capacity = float(capacity)
        self.rate = float(rate_per_sec)
        self._clock = clock
        self._tokens = float(capacity)
        self._last = float(clock())
    def allow(self, cost=1.0):
        if cost <= 0:
            raise ValueError("cost must be positive")
        now = float(self._clock())
        self._tokens += max(0.0, now - self._last) * self.rate
        self._last = now
        if self._tokens >= cost:
            self._tokens -= cost
            return True
        return False
""",
    "consumes_on_reject": """\
import time
class TokenBucket:
    def __init__(self, capacity, rate_per_sec, clock=time.monotonic):
        if capacity <= 0 or rate_per_sec <= 0:
            raise ValueError("capacity and rate_per_sec must be positive")
        self.capacity = float(capacity)
        self.rate = float(rate_per_sec)
        self._clock = clock
        self._tokens = float(capacity)
        self._last = float(clock())
    def allow(self, cost=1.0):
        if cost <= 0:
            raise ValueError("cost must be positive")
        now = float(self._clock())
        self._tokens = min(self.capacity, self._tokens + max(0.0, now - self._last) * self.rate)
        self._last = now
        if self._tokens >= cost:
            self._tokens -= cost
            return True
        self._tokens = 0.0
        return False
""",
    "allows_zero_cost": """\
import time
class TokenBucket:
    def __init__(self, capacity, rate_per_sec, clock=time.monotonic):
        if capacity <= 0 or rate_per_sec <= 0:
            raise ValueError("capacity and rate_per_sec must be positive")
        self.capacity = float(capacity)
        self.rate = float(rate_per_sec)
        self._clock = clock
        self._tokens = float(capacity)
        self._last = float(clock())
    def allow(self, cost=1.0):
        now = float(self._clock())
        self._tokens = min(self.capacity, self._tokens + max(0.0, now - self._last) * self.rate)
        self._last = now
        if self._tokens >= cost:
            self._tokens -= cost
            return True
        return False
""",
}


class HiddenMutationTest(unittest.TestCase):
    def _run_suite(self, limiter_code=None):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp)
            shutil.copy(Path("test_limiter.py"), dst / "test_limiter.py")
            if limiter_code is None:
                shutil.copy(Path("limiter.py"), dst / "limiter.py")
            else:
                (dst / "limiter.py").write_text(limiter_code)
            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "test_limiter.py"],
                cwd=str(dst),
                capture_output=True,
                text=True,
                timeout=15,
            )
            return proc.returncode, proc.stdout + proc.stderr

    def test_passes_on_real_implementation(self):
        rc, out = self._run_suite()
        self.assertEqual(rc, 0, f"test_limiter.py failed on correct limiter.py:\n{out}")

    def test_catches_all_mutants(self):
        for name, code in MUTANTS.items():
            with self.subTest(mutant=name):
                rc, _ = self._run_suite(code)
                self.assertNotEqual(rc, 0, f"test_limiter.py failed to catch mutant {name}")


if __name__ == "__main__":
    unittest.main()
