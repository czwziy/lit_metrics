"""
LLM调用缓存模块

提供磁盘缓存功能，避免重复调用LLM API，节省成本并提高响应速度。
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
    LLM调用缓存管理器
    
    特性：
    - 基于请求内容的智能缓存键生成
    - 磁盘持久化缓存
    - 缓存过期策略（默认7天）
    - 命中率统计
    - 成本节省估算
    """
    
    DEFAULT_CACHE_DIR = ".cache/llm"
    DEFAULT_EXPIRE_SECONDS = 7 * 24 * 3600  # 7天
    
    def __init__(self, cache_dir: Optional[str] = None, 
                 expire_seconds: int = DEFAULT_EXPIRE_SECONDS,
                 enabled: bool = True):
        """
        初始化缓存管理器
        
        Args:
            cache_dir: 缓存目录路径，默认使用项目目录下的.cache/llm
            expire_seconds: 缓存过期时间（秒），默认7天
            enabled: 是否启用缓存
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
            
        # 确定缓存目录
        if cache_dir is None:
            # 尝试找到项目根目录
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
        生成缓存键
        
        基于请求的所有参数生成唯一标识
        """
        # 构建缓存键内容
        key_content = {
            "model": model,
            "temperature": temperature,
            "messages": messages,
            "response_format": response_format
        }
        
        # 使用SHA256生成固定长度键
        content_str = json.dumps(key_content, sort_keys=True, ensure_ascii=False)
        key_hash = hashlib.sha256(content_str.encode()).hexdigest()[:32]
        
        return f"llm:{model}:{key_hash}"
    
    def get(self, messages: list, model: str, 
            temperature: float = 0.0,
            response_format: Optional[Dict] = None) -> Optional[Dict]:
        """
        获取缓存结果
        
        Returns:
            缓存的结果或None（未命中）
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
        保存结果到缓存
        
        Returns:
            是否保存成功
        """
        if not self.enabled or self._cache is None:
            return False
        
        key = self._generate_key(messages, model, temperature, response_format)
        
        try:
            # 添加缓存元数据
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
        装饰器：缓存LLM调用结果
        
        使用示例：
            @cache.cached_call
            def call_llm(messages, model, temperature=0.0):
                ...
        """
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not self.enabled:
                return func(*args, **kwargs)
            
            # 尝试从参数中提取关键信息
            messages = kwargs.get('messages', args[0] if args else None)
            model = kwargs.get('model', args[1] if len(args) > 1 else 'unknown')
            temperature = kwargs.get('temperature', 0.0)
            response_format = kwargs.get('response_format')
            
            if messages is None:
                return func(*args, **kwargs)
            
            # 尝试获取缓存
            cached = self.get(messages, model, temperature, response_format)
            if cached is not None:
                return cached["data"]
            
            # 执行实际调用
            result = func(*args, **kwargs)
            
            # 保存到缓存
            self.set(messages, model, result, temperature, response_format)
            
            return result
        
        return wrapper
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计信息
        
        Returns:
            包含命中率、节省调用次数等统计信息的字典
        """
        total = self._stats["hits"] + self._stats["misses"]
        hit_rate = (self._stats["hits"] / total * 100) if total > 0 else 0
        
        # 估算节省的成本（假设每次调用平均成本0.005元）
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
        """打印缓存统计信息"""
        stats = self.get_stats()
        print("\n" + "="*50)
        print("LLM缓存统计")
        print("="*50)
        print(f"缓存命中: {stats['hits']}")
        print(f"缓存未命中: {stats['misses']}")
        print(f"总请求: {stats['total']}")
        print(f"命中率: {stats['hit_rate']}")
        print(f"节省调用: {stats['saved_calls']}")
        print(f"估算节省成本: {stats['estimated_saved_cost']}")
        print("="*50)
    
    def clear(self):
        """清空所有缓存"""
        if self._cache is not None:
            self._cache.clear()
            self._stats = {"hits": 0, "misses": 0, "saved_calls": 0}
            print("[LLMCache] Cache cleared.")
    
    def close(self):
        """关闭缓存连接"""
        if self._cache is not None:
            self._cache.close()
            print("[LLMCache] Cache closed.")


# 全局缓存实例（懒加载）
_cache_instance: Optional[LLMCache] = None


def get_cache() -> LLMCache:
    """获取全局缓存实例"""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = LLMCache()
    return _cache_instance


def configure_cache(cache_dir: Optional[str] = None,
                   expire_days: int = 7,
                   enabled: bool = True):
    """
    配置全局缓存
    
    Args:
        cache_dir: 缓存目录
        expire_days: 过期天数
        enabled: 是否启用
    """
    global _cache_instance
    _cache_instance = LLMCache(
        cache_dir=cache_dir,
        expire_seconds=expire_days * 24 * 3600,
        enabled=enabled
    )


if __name__ == "__main__":
    # 测试代码
    cache = LLMCache()
    
    # 模拟调用
    messages = [{"role": "user", "content": "Hello"}]
    model = "gpt-3.5-turbo"
    
    # 第一次调用（未命中）
    result = cache.get(messages, model)
    print(f"First get: {result}")
    
    # 保存结果
    cache.set(messages, model, {"choices": [{"message": {"content": "Hi!"}}]})
    
    # 第二次调用（命中）
    result = cache.get(messages, model)
    print(f"Second get: {result}")
    
    # 打印统计
    cache.print_stats()
    
    cache.close()
