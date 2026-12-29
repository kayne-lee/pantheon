import unittest

from cache import LruTtlCache


class FakeClock:
    def __init__(self, now=0.0):
        self.now = now

    def __call__(self):
        return self.now


class HiddenCacheTest(unittest.TestCase):
    def test_get_refreshes_lru_order(self):
        clock = FakeClock()
        c = LruTtlCache(2, clock=clock)
        c.set("a", 1)
        c.set("b", 2)
        self.assertEqual(c.get("a"), 1)  # 'a' is now most recently used
        c.set("c", 3)  # should evict 'b', not 'a'
        self.assertEqual(c.get("a"), 1)
        self.assertIsNone(c.get("b"))
        self.assertEqual(c.get("c"), 3)

    def test_expired_entries_purged_before_capacity_eviction(self):
        clock = FakeClock(0.0)
        c = LruTtlCache(2, clock=clock)
        c.set("short", 1, ttl=5.0)
        c.set("long", 2, ttl=50.0)
        clock.now = 6.0  # 'short' is expired
        self.assertEqual(c.size(), 1)
        c.set("fresh", 3, ttl=50.0)  # should purge 'short', keep 'long'
        self.assertEqual(c.get("long"), 2)
        self.assertEqual(c.get("fresh"), 3)
        self.assertEqual(c.size(), 2)

    def test_updating_existing_key_does_not_evict_other_key(self):
        clock = FakeClock(0.0)
        c = LruTtlCache(2, clock=clock)
        c.set("a", 1, ttl=10.0)
        c.set("b", 2, ttl=10.0)
        c.set("a", 10, ttl=20.0)
        self.assertEqual(c.get("a"), 10)
        self.assertEqual(c.get("b"), 2)
        self.assertEqual(c.size(), 2)


if __name__ == "__main__":
    unittest.main()
