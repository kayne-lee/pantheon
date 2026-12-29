"""Token bucket rate limiter."""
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

    def _refill(self):
        now = float(self._clock())
        elapsed = max(0.0, now - self._last)
        self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)
        self._last = now

    def allow(self, cost=1.0):
        if cost <= 0:
            raise ValueError("cost must be positive")
        self._refill()
        if self._tokens >= cost:
            self._tokens -= cost
            return True
        return False
