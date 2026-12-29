import unittest

from limiter import TokenBucket


class FakeClock:
    def __init__(self, now=0.0):
        self.now = now

    def __call__(self):
        return self.now


class TokenBucketTest(unittest.TestCase):
    def test_burst_capped_at_capacity_after_long_idle(self):
        clock = FakeClock(0.0)
        b = TokenBucket(capacity=3, rate_per_sec=1, clock=clock)
        clock.now = 100.0
        self.assertTrue(b.allow(3))
        self.assertFalse(b.allow(1))

    def test_reject_does_not_consume_existing_tokens(self):
        clock = FakeClock(0.0)
        b = TokenBucket(capacity=3, rate_per_sec=1, clock=clock)
        self.assertTrue(b.allow(2))
        self.assertFalse(b.allow(2))  # only 1 left; must not drain it
        self.assertTrue(b.allow(1))

    def test_refills_over_time(self):
        clock = FakeClock(0.0)
        b = TokenBucket(capacity=2, rate_per_sec=2, clock=clock)
        self.assertTrue(b.allow(2))
        self.assertFalse(b.allow(1))
        clock.now = 0.5
        self.assertTrue(b.allow(1))

    def test_rejects_non_positive_inputs(self):
        with self.assertRaises(ValueError):
            TokenBucket(0, 1)
        b = TokenBucket(2, 1, clock=lambda: 0.0)
        with self.assertRaises(ValueError):
            b.allow(0)
        with self.assertRaises(ValueError):
            b.allow(-1)


if __name__ == "__main__":
    unittest.main()
