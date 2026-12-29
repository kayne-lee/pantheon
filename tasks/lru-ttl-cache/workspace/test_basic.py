import unittest

from cache import LruTtlCache


class BasicCacheTest(unittest.TestCase):
    def test_put_and_get(self):
        c = LruTtlCache(2, clock=lambda: 0.0)
        c.set("a", 1)
        self.assertEqual(c.get("a"), 1)
        self.assertIsNone(c.get("missing"))


if __name__ == "__main__":
    unittest.main()
