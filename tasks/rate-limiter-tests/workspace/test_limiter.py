import unittest

from limiter import TokenBucket


class TokenBucketTest(unittest.TestCase):
    def test_placeholder(self):
        b = TokenBucket(5, 1, clock=lambda: 0.0)
        self.assertTrue(b.allow())


if __name__ == "__main__":
    unittest.main()
