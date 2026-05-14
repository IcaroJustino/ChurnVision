"""
Lightweight in-memory TTL cache for query results.
Avoids the operational overhead of a Redis instance for a single-service API
while providing the same performance benefits for repeated queries.

Uses an OrderedDict for O(1) LRU eviction and TTL-based expiration.
Thread-safe via asyncio (single-threaded event loop).
"""

import hashlib
import json
import logging
import time
from collections import OrderedDict
from typing import Any

from app.config import get_settings

logger = logging.getLogger(__name__)


class TTLCache:
    """
    In-memory cache with per-entry TTL and max-size LRU eviction.

    Why not Redis?
    For a single-container FastAPI service with read-heavy workloads,
    an in-process cache eliminates network round-trips entirely.
    If the system scales to multiple replicas, this can be swapped
    for Redis with minimal interface changes.
    """

    def __init__(self, max_size: int | None = None, default_ttl: int | None = None):
        settings = get_settings()
        self._max_size = max_size or settings.cache_max_size
        self._default_ttl = default_ttl or settings.cache_ttl_seconds
        self._store: OrderedDict[str, tuple[Any, float]] = OrderedDict()
        self._hits = 0
        self._misses = 0

    @staticmethod
    def _make_key(prefix: str, params: dict[str, Any]) -> str:
        """Generates a deterministic cache key from a prefix and query params."""
        serialized = json.dumps(params, sort_keys=True, default=str)
        param_hash = hashlib.sha256(serialized.encode()).hexdigest()[:16]
        return f"{prefix}:{param_hash}"

    def get(self, key: str) -> Any | None:
        """Retrieves a cached value if it exists and has not expired."""
        if key not in self._store:
            self._misses += 1
            return None

        value, expiry = self._store[key]
        if time.monotonic() > expiry:
            del self._store[key]
            self._misses += 1
            return None

        # Move to end for LRU ordering
        self._store.move_to_end(key)
        self._hits += 1
        return value

    def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        """Stores a value with a TTL. Evicts the oldest entry if at capacity."""
        effective_ttl = ttl or self._default_ttl
        expiry = time.monotonic() + effective_ttl

        if key in self._store:
            self._store.move_to_end(key)
        elif len(self._store) >= self._max_size:
            evicted_key, _ = self._store.popitem(last=False)
            logger.debug("Cache evicted key: %s", evicted_key)

        self._store[key] = (value, expiry)

    def invalidate(self, prefix: str | None = None) -> int:
        """
        Invalidates cache entries. If prefix is given, only entries
        matching that prefix are removed. Returns the count of removed entries.
        """
        if prefix is None:
            count = len(self._store)
            self._store.clear()
            return count

        keys_to_remove = [k for k in self._store if k.startswith(prefix)]
        for key in keys_to_remove:
            del self._store[key]
        return len(keys_to_remove)

    @property
    def stats(self) -> dict[str, int]:
        """Returns cache hit/miss statistics for monitoring."""
        return {
            "hits": self._hits,
            "misses": self._misses,
            "size": len(self._store),
            "max_size": self._max_size,
        }


# Singleton cache instance shared across the application
cache = TTLCache()
