"""In-memory LRU cache with per-entry TTL."""
import time
from collections import OrderedDict


class LruTtlCache:
    def __init__(self, capacity, clock=time.monotonic):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._clock = clock
        self._data = OrderedDict()

    def get(self, key):
        entry = self._data.get(key)
        if entry is None:
            return None
        value, expires_at = entry
        if expires_at is not None and self._clock() >= expires_at:
            del self._data[key]
            return None
        return value

    def set(self, key, value, ttl=None):
        expires_at = None if ttl is None else self._clock() + ttl
        if len(self._data) >= self.capacity:
            self._data.popitem(last=False)
        self._data[key] = (value, expires_at)

    def size(self):
        return len(self._data)
