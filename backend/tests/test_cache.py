"""
Unit tests for the TTLCache component.
Validates expiration, eviction, key generation, and invalidation logic.
"""

import time
from unittest.mock import patch

import pytest

from app.cache import TTLCache


@pytest.fixture
def small_cache():
    """Creates a cache with a small size and short TTL for testing."""
    with patch("app.cache.get_settings") as mock_settings:
        mock_settings.return_value.cache_max_size = 3
        mock_settings.return_value.cache_ttl_seconds = 2
        yield TTLCache(max_size=3, default_ttl=2)


class TestTTLCache:
    """Tests for the TTLCache class."""

    def test_set_and_get_returns_cached_value(self, small_cache: TTLCache):
        small_cache.set("key1", {"data": "value1"})
        result = small_cache.get("key1")
        assert result == {"data": "value1"}

    def test_get_returns_none_for_missing_key(self, small_cache: TTLCache):
        result = small_cache.get("nonexistent")
        assert result is None

    def test_expired_entry_returns_none(self, small_cache: TTLCache):
        small_cache.set("key1", "value1", ttl=0)
        # Wait a tiny amount to ensure expiration
        time.sleep(0.01)
        result = small_cache.get("key1")
        assert result is None

    def test_lru_eviction_removes_oldest_entry(self, small_cache: TTLCache):
        small_cache.set("k1", "v1")
        small_cache.set("k2", "v2")
        small_cache.set("k3", "v3")
        # This should evict k1 (oldest)
        small_cache.set("k4", "v4")

        assert small_cache.get("k1") is None
        assert small_cache.get("k2") == "v2"
        assert small_cache.get("k4") == "v4"

    def test_invalidate_all_clears_entire_cache(self, small_cache: TTLCache):
        small_cache.set("a", 1)
        small_cache.set("b", 2)
        count = small_cache.invalidate()
        assert count == 2
        assert small_cache.get("a") is None

    def test_invalidate_by_prefix(self, small_cache: TTLCache):
        small_cache.set("customers:abc", 1)
        small_cache.set("customers:def", 2)
        small_cache.set("analytics:xyz", 3)

        count = small_cache.invalidate(prefix="customers")
        assert count == 2
        assert small_cache.get("analytics:xyz") == 3

    def test_make_key_is_deterministic(self):
        key1 = TTLCache._make_key("prefix", {"a": 1, "b": "two"})
        key2 = TTLCache._make_key("prefix", {"b": "two", "a": 1})
        assert key1 == key2

    def test_make_key_differs_for_different_params(self):
        key1 = TTLCache._make_key("prefix", {"a": 1})
        key2 = TTLCache._make_key("prefix", {"a": 2})
        assert key1 != key2

    def test_stats_tracks_hits_and_misses(self, small_cache: TTLCache):
        small_cache.set("hit_key", "value")
        small_cache.get("hit_key")  # hit
        small_cache.get("miss_key")  # miss

        stats = small_cache.stats
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["size"] == 1
