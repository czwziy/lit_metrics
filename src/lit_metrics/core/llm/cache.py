"""
LLM call caching module.

Provides disk-based caching to avoid duplicate LLM API calls, saving costs and improving response speed.
"""

import os
import json
import hashlib
import time
from typing import Any, Dict, Optional, Callable
from functools import wraps

try:
    import diskcache
    DISKCACHE_AVAILABLE = True
except ImportError:
    DISKCACHE_AVAILABLE = False
    print("[Warning] diskcache not installed. LLM caching disabled.")


class LLMCache:
    """
    LLM call cache manager.

    Features:
    - Intelligent cache key generation based on request content
    - Disk-persistent caching
    - Cache expiration policy (default 7 days)
    - Hit rate statistics
    - Cost savings estimation
    """

    DEFAULT_CACHE_DIR = ".cache/llm"
    DEFAULT_EXPIRE_SECONDS = 7 * 24 * 3600  # 7 days

    def __init__(self, cache_dir: Optional[str] = None,
                 expire_seconds: int = DEFAULT_EXPIRE_SECONDS,
                 enabled: bool = True):
        """
        Initialize cache manager.

        Args:
            cache_dir: Cache directory path (default: .cache/llm in project root)
            expire_seconds: Cache expiration time in seconds (default 7 days)
            enabled: Whether to enable caching
        """
        self.enabled = enabled and DISKCACHE_AVAILABLE
        self.expire_seconds = expire_seconds
        self._cache = None
        self._stats = {
            "hits": 0,
            "misses": 0,
            "saved_calls": 0
        }

        if not self.enabled:
            print("[LLMCache] Cache disabled.")
            return

        # Determine cache directory
        if cache_dir is None:
            # Try to find project root
            current_dir = os.getcwd()
            cache_dir = os.path.join(current_dir, self.DEFAULT_CACHE_DIR)

        self.cache_dir = cache_dir

        try:
            self._cache = diskcache.Cache(cache_dir)
            print(f"[LLMCache] Initialized at {cache_dir}")
        except Exception as e:
            print(f"[LLMCache] Failed to initialize cache: {e}")
            self.enabled = False

    def _generate_key(self, messages: list, model: str,
                     temperature: float = 0.0,
                     response_format: Optional[Dict] = None) -> str:
        """
        Generate cache key.

        Generates unique identifier based on all request parameters.
        """
        # Build cache key content
        key_content = {
            "model": model,
            "temperature": temperature,
            "messages": messages,
            "response_format": response_format
        }

        # Use SHA256 to generate fixed-length key
        content_str = json.dumps(key_content, sort_keys=True, ensure_ascii=False)
        key_hash = hashlib.sha256(content_str.encode()).hexdigest()[:32]

        return f"llm:{model}:{key_hash}"

    def get(self, messages: list, model: str,
            temperature: float = 0.0,
            response_format: Optional[Dict] = None) -> Optional[Dict]:
        """
        Get cached result.

        Returns:
            Cached result or None (miss)
        """
        if not self.enabled or self._cache is None:
            return None

        key = self._generate_key(messages, model, temperature, response_format)

        try:
            result = self._cache.get(key)
            if result is not None:
                self._stats["hits"] += 1
                self._stats["saved_calls"] += 1
                print(f"[LLMCache] Hit: {key[:16]}...")
                return result
            else:
                self._stats["misses"] += 1
                return None
        except Exception as e:
            print(f"[LLMCache] Error reading cache: {e}")
            return None

    def set(self, messages: list, model: str, result: Dict,
            temperature: float = 0.0,
            response_format: Optional[Dict] = None) -> bool:
        """
        Save result to cache.

        Returns:
            Whether save was successful
        """
        if not self.enabled or self._cache is None:
            return False

        key = self._generate_key(messages, model, temperature, response_format)

        try:
            # Add cache metadata
            cached_result = {
                "data": result,
                "cached_at": time.time(),
                "model": model,
                "temperature": temperature
            }

            self._cache.set(key, cached_result, expire=self.expire_seconds)
            print(f"[LLMCache] Saved: {key[:16]}...")
            return True
        except Exception as e:
            print(f"[LLMCache] Error writing cache: {e}")
            return False

    def cached_call(self, func: Callable) -> Callable:
        """
        Decorator: Cache LLM call results.

        Example:
            @cache.cached_call
            def call_llm(messages, model, temperature=0.0):
                ...
        """
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not self.enabled:
                return func(*args, **kwargs)

            # Try to extract key info from parameters
            messages = kwargs.get('messages', args[0] if args else None)
            model = kwargs.get('model', args[1] if len(args) > 1 else 'unknown')
            temperature = kwargs.get('temperature', 0.0)
            response_format = kwargs.get('response_format')

            if messages is None:
                return func(*args, **kwargs)

            # Try to get cache
            cached = self.get(messages, model, temperature, response_format)
            if cached is not None:
                return cached["data"]

            # Execute actual call
            result = func(*args, **kwargs)

            # Save to cache
            self.set(messages, model, result, temperature, response_format)

            return result

        return wrapper

    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Dictionary with hit rate, saved calls, etc.
        """
        total = self._stats["hits"] + self._stats["misses"]
        hit_rate = (self._stats["hits"] / total * 100) if total > 0 else 0

        # Estimate saved cost (assuming average cost of 0.005 CNY per call)
        avg_cost_per_call = 0.005
        saved_cost = self._stats["saved_calls"] * avg_cost_per_call

        return {
            "hits": self._stats["hits"],
            "misses": self._stats["misses"],
            "total": total,
            "hit_rate": f"{hit_rate:.1f}%",
            "saved_calls": self._stats["saved_calls"],
            "estimated_saved_cost": f"¥{saved_cost:.3f}"
        }

    def print_stats(self):
        """Print cache statistics."""
        stats = self.get_stats()
        print("\n" + "="*50)
        print("LLM Cache Statistics")
        print("="*50)
        print(f"Cache hits: {stats['hits']}")
        print(f"Cache misses: {stats['misses']}")
        print(f"Total requests: {stats['total']}")
        print(f"Hit rate: {stats['hit_rate']}")
        print(f"Saved calls: {stats['saved_calls']}")
        print(f"Estimated saved cost: {stats['estimated_saved_cost']}")
        print("="*50)

    def clear(self):
        """Clear all cache."""
        if self._cache is not None:
            self._cache.clear()
            self._stats = {"hits": 0, "misses": 0, "saved_calls": 0}
            print("[LLMCache] Cache cleared.")

    def close(self):
        """Close cache connection."""
        if self._cache is not None:
            self._cache.close()
            print("[LLMCache] Cache closed.")


# Global cache instance (lazy loading)
_cache_instance: Optional[LLMCache] = None


def get_cache() -> LLMCache:
    """Get global cache instance."""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = LLMCache()
    return _cache_instance


def configure_cache(cache_dir: Optional[str] = None,
                   expire_days: int = 7,
                   enabled: bool = True):
    """
    Configure global cache.

    Args:
        cache_dir: Cache directory
        expire_days: Expiration days
        enabled: Whether to enable
    """
    global _cache_instance
    _cache_instance = LLMCache(
        cache_dir=cache_dir,
        expire_seconds=expire_days * 24 * 3600,
        enabled=enabled
    )
