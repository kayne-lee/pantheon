import unittest

from limiter import TokenBucket


class TokenBucketTest(unittest.TestCase):
    def test_basic_allow(self):
        b = TokenBucket(2, 1, clock=lambda: 0.0)
        self.assertTrue(b.allow(1))
        self.assertTrue(b.allow(1))
        self.assertFalse(b.allow(1))


if __name__ == "__main__":
    unittest.main()
