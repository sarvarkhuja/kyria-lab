"""
Cache Service - Caching layer for expensive operations like LLM calls
Uses simple in-memory caching with LRU eviction
For production, consider Redis or Memcached
"""
from typing import Optional, Any, Callable
from functools import lru_cache, wraps
from datetime import datetime, timedelta
import hashlib
import json
from collections import OrderedDict

from app.utils.logger import logger


class TTLCache:
    """
    Time-To-Live cache with LRU eviction
    Thread-safe for async operations
    """

    def __init__(self, maxsize: int = 1000, ttl_seconds: int = 3600):
        """
        Initialize cache

        Args:
            maxsize: Maximum number of items to cache
            ttl_seconds: Time-to-live for cache entries in seconds
        """
        self.maxsize = maxsize
        self.ttl_seconds = ttl_seconds
        self.cache: OrderedDict = OrderedDict()
        self.timestamps: dict = {}

    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache if not expired

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found/expired
        """
        if key not in self.cache:
            return None

        # Check if expired
        timestamp = self.timestamps.get(key)
        if timestamp and datetime.now() > timestamp + timedelta(seconds=self.ttl_seconds):
            logger.debug(f"Cache expired for key: {key}")
            del self.cache[key]
            del self.timestamps[key]
            return None

        # Move to end (mark as recently used)
        self.cache.move_to_end(key)
        logger.debug(f"Cache hit for key: {key}")
        return self.cache[key]

    def set(self, key: str, value: Any) -> None:
        """
        Set value in cache

        Args:
            key: Cache key
            value: Value to cache
        """
        # If key exists, update and move to end
        if key in self.cache:
            self.cache.move_to_end(key)

        self.cache[key] = value
        self.timestamps[key] = datetime.now()

        # Evict oldest if over capacity
        if len(self.cache) > self.maxsize:
            oldest_key = next(iter(self.cache))
            logger.debug(f"Cache full, evicting oldest key: {oldest_key}")
            del self.cache[oldest_key]
            del self.timestamps[oldest_key]

        logger.debug(f"Cache set for key: {key}")

    def clear(self) -> None:
        """Clear all cache entries"""
        self.cache.clear()
        self.timestamps.clear()
        logger.info("Cache cleared")

    def size(self) -> int:
        """Get current cache size"""
        return len(self.cache)


class CacheService:
    """Service for caching operations"""

    def __init__(self):
        """Initialize cache instances"""
        # Cache for LLM query classifications (1 hour TTL)
        self.classification_cache = TTLCache(maxsize=500, ttl_seconds=3600)

        # Cache for formatted LLM responses (30 minutes TTL)
        self.response_cache = TTLCache(maxsize=200, ttl_seconds=1800)

        # Cache for API execution results (5 minutes TTL - shorter for data freshness)
        self.api_cache = TTLCache(maxsize=100, ttl_seconds=300)

    @staticmethod
    def generate_key(*args, **kwargs) -> str:
        """
        Generate a cache key from arguments

        Args:
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Cache key string
        """
        # Create a string representation
        key_data = {
            "args": args,
            "kwargs": sorted(kwargs.items()) if kwargs else {},
        }

        # Hash it for consistent key generation
        key_str = json.dumps(key_data, sort_keys=True, default=str)
        return hashlib.sha256(key_str.encode()).hexdigest()

    def cache_classification(self, query: str, context: Optional[dict] = None):
        """
        Decorator to cache query classification results

        Args:
            query: Query string
            context: Optional context

        Returns:
            Decorator function
        """

        def decorator(func: Callable):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                # Generate cache key
                cache_key = self.generate_key(query, context)

                # Try to get from cache
                cached_result = self.classification_cache.get(cache_key)
                if cached_result:
                    logger.info(f"Using cached classification for query: {query[:50]}...")
                    return cached_result

                # Call the actual function
                result = await func(*args, **kwargs)

                # Cache the result
                self.classification_cache.set(cache_key, result)

                return result

            return wrapper

        return decorator

    def cache_response(self, query: str, data: Any):
        """
        Decorator to cache formatted responses

        Args:
            query: Query string
            data: Response data

        Returns:
            Decorator function
        """

        def decorator(func: Callable):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                # Generate cache key
                cache_key = self.generate_key(query, str(data)[:500])  # First 500 chars

                # Try to get from cache
                cached_result = self.response_cache.get(cache_key)
                if cached_result:
                    logger.info(f"Using cached response for query: {query[:50]}...")
                    return cached_result

                # Call the actual function
                result = await func(*args, **kwargs)

                # Cache the result
                self.response_cache.set(cache_key, result)

                return result

            return wrapper

        return decorator

    def get_cache_stats(self) -> dict:
        """
        Get cache statistics

        Returns:
            Dictionary with cache stats
        """
        return {
            "classification_cache": {
                "size": self.classification_cache.size(),
                "maxsize": self.classification_cache.maxsize,
                "ttl_seconds": self.classification_cache.ttl_seconds,
            },
            "response_cache": {
                "size": self.response_cache.size(),
                "maxsize": self.response_cache.maxsize,
                "ttl_seconds": self.response_cache.ttl_seconds,
            },
            "api_cache": {
                "size": self.api_cache.size(),
                "maxsize": self.api_cache.maxsize,
                "ttl_seconds": self.api_cache.ttl_seconds,
            },
        }

    def clear_all(self) -> None:
        """Clear all caches"""
        self.classification_cache.clear()
        self.response_cache.clear()
        self.api_cache.clear()
        logger.info("All caches cleared")


# Global cache service instance
cache_service = CacheService()
