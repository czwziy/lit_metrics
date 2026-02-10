import os
import json
import time
import random
import requests
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Optional, Dict, Any

try:
    from json_repair import repair_and_parse_json
except ImportError:
    # If not found relative, try absolute or just proceed (process_batch might fail if not found)
    # Ideally tools dir is in path.
    def repair_and_parse_json(content, source=""):
        # Fallback simplistic
        try:
            return json.loads(content)
        except:
            return None


# 导入缓存模块
try:
    from llm_cache import LLMCache, get_cache

    CACHE_AVAILABLE = True
except ImportError:
    CACHE_AVAILABLE = False
    print("[LLMManager] Cache module not available.")


class LLMProvider:
    def __init__(self, name, api_key, base_url, model):
        self.name = name
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.cooldown_until = 0
        self.failure_count = 0

    def is_available(self):
        return time.time() > self.cooldown_until

    def mark_rate_limited(self, duration=60):
        self.cooldown_until = time.time() + duration
        print(
            f"[LLMManager] Provider '{self.name}' rate limited. Cooling down for {duration}s."
        )

    def mark_failed(self):
        self.failure_count += 1
        # Exponential backoff for repeated failures
        duration = 10 * (2 ** min(self.failure_count, 4))
        self.cooldown_until = time.time() + duration
        print(
            f"[LLMManager] Provider '{self.name}' failed. Cooling down for {duration}s."
        )

    def reset_failure(self):
        self.failure_count = 0


class LLMManager:
    def __init__(self, config_path=None, enable_cache: bool = True):
        self.providers = []
        self.cache: Optional[LLMCache] = None
        self.load_config(config_path)

        # 初始化缓存
        if enable_cache and CACHE_AVAILABLE:
            try:
                self.cache = get_cache()
                print(f"[LLMManager] Cache enabled.")
            except Exception as e:
                print(f"[LLMManager] Failed to initialize cache: {e}")

    def load_config(self, config_path):
        if not config_path:
            # Try default locations
            candidates = [
                os.path.join(os.getcwd(), ".agent", "skills", "config.json"),
                os.path.join(os.getcwd(), ".agent", "config.json"),
                os.path.abspath(
                    os.path.join(os.path.dirname(__file__), "..", "config.json")
                ),
            ]
            for path in candidates:
                if os.path.exists(path):
                    config_path = path
                    break

        if not config_path or not os.path.exists(config_path):
            print("[LLMManager] Warning: No config file found.")
            return

        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)

            # Load providers list
            if "llm_providers" in config:
                for p_conf in config["llm_providers"]:
                    self.providers.append(
                        LLMProvider(
                            name=p_conf.get("name", "unnamed"),
                            api_key=p_conf.get("api_key"),
                            base_url=p_conf.get("base_url"),
                            model=p_conf.get("model"),
                        )
                    )

            # Fallback to legacy single key if no providers list
            if not self.providers and "llm_api_key" in config:
                self.providers.append(
                    LLMProvider(
                        name="default",
                        api_key=config.get("llm_api_key"),
                        base_url=config.get(
                            "llm_base_url", "https://api.openai.com/v1"
                        ),
                        model=config.get("llm_model", "gpt-3.5-turbo"),
                    )
                )

            print(f"[LLMManager] Loaded {len(self.providers)} providers.")

        except Exception as e:
            print(f"[LLMManager] Error loading config: {e}")

    def get_available_provider(self):
        # Filter available providers
        available = [p for p in self.providers if p.is_available()]
        if not available:
            return None
        # Randomly select to distribute load
        return random.choice(available)

    def call_llm(
        self,
        messages,
        response_format=None,
        temperature=0.0,
        max_tokens=4096,
        use_cache: bool = True,
    ):
        """
        Make a single LLM call with rotation and retry logic.
        每个provider最多尝试3次，失败后切换到下一个provider。

        Args:
            messages: 消息列表
            response_format: 响应格式
            temperature: 温度参数
            max_tokens: 最大生成token数
            use_cache: 是否使用缓存（默认True）
        """
        # 尝试从缓存获取
        if use_cache and self.cache and self.cache.enabled:
            try:
                # 获取第一个provider的model作为缓存键
                provider = self.get_available_provider()
                model = provider.model if provider else "unknown"

                cached_result = self.cache.get(
                    messages, model, temperature, response_format
                )
                if cached_result is not None:
                    # 构造与API返回格式一致的结果
                    return cached_result["data"], "cached", model
            except Exception as e:
                print(f"[LLMManager] Cache read error: {e}")

        max_retries_per_provider = 3  # 每个provider最多尝试3次
        base_delay = 2

        # 记录每个provider的尝试次数
        provider_attempts = {}

        while True:
            provider = self.get_available_provider()

            if not provider:
                # 所有provider都尝试过且都失败了
                if not provider_attempts:
                    raise Exception("No LLM providers available.")

                # 检查是否所有provider都已耗尽
                all_exhausted = all(
                    provider_attempts.get(p.name, 0) >= max_retries_per_provider
                    for p in self.providers
                )
                if all_exhausted:
                    raise Exception("All LLM providers exhausted after max retries.")

                wait_time = 10
                print(f"[LLMManager] No providers available. Waiting {wait_time}s...")
                time.sleep(wait_time)
                continue

            # 获取当前provider的尝试次数
            current_attempts = provider_attempts.get(provider.name, 0)
            if current_attempts >= max_retries_per_provider:
                # 该provider已尝试3次，标记为不可用并继续
                provider.mark_failed()
                continue

            headers = {
                "Authorization": f"Bearer {provider.api_key}",
                "Content-Type": "application/json",
            }

            # 自动补全 chat/completions 后缀
            url = provider.base_url
            if "/chat/completions" not in url:
                url = f"{url}/chat/completions"

            payload = {
                "model": provider.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if response_format:
                payload["response_format"] = response_format

            try:
                # 增加当前provider的尝试次数
                provider_attempts[provider.name] = (
                    provider_attempts.get(provider.name, 0) + 1
                )
                current_attempt = provider_attempts[provider.name]

                # print(f"[LLMManager] Calling {provider.name} (attempt {current_attempt}/{max_retries_per_provider})...")
                response = requests.post(
                    url, headers=headers, json=payload, timeout=300
                )

                if response.status_code == 429:
                    print(
                        f"[LLMManager] {provider.name} rate limited (attempt {current_attempt}/{max_retries_per_provider})"
                    )
                    provider.mark_rate_limited()
                    continue

                if response.status_code >= 500:
                    print(
                        f"[LLMManager] {provider.name} server error (attempt {current_attempt}/{max_retries_per_provider})"
                    )
                    provider.mark_failed()
                    time.sleep(base_delay)
                    continue

                response.raise_for_status()

                # Parse response
                resp_json = response.json()
                choices = resp_json.get("choices", [])

                # 检查响应是否有效
                is_valid_response = (
                    choices
                    and len(choices) > 0
                    and choices[0].get("message")
                    and choices[0]["message"].get("content")
                )

                if not is_valid_response:
                    print(
                        f"[LLMManager] Invalid response from {provider.name} (attempt {current_attempt}/{max_retries_per_provider})"
                    )
                    provider.mark_failed()
                    time.sleep(base_delay)
                    continue

                # 检查截断警告
                if choices[0].get("finish_reason") == "length":
                    print(
                        f"[LLMManager] Warning: Response truncated (length) from {provider.name}"
                    )

                # 保存到缓存（只在成功且有效时缓存）
                if use_cache and self.cache and self.cache.enabled:
                    try:
                        self.cache.set(
                            messages,
                            provider.model,
                            resp_json,
                            temperature,
                            response_format,
                        )
                    except Exception as e:
                        print(f"[LLMManager] Cache write error: {e}")

                return resp_json, provider.name, provider.model

            except Exception as e:
                provider_attempts[provider.name] = (
                    provider_attempts.get(provider.name, 0) + 1
                )
                current_attempt = provider_attempts[provider.name]
                print(
                    f"[LLMManager] Error calling {provider.name} (attempt {current_attempt}/{max_retries_per_provider}): {e}"
                )
                provider.mark_failed()
                time.sleep(base_delay)

        raise Exception("All LLM providers exhausted after max retries.")

    def process_batch(
        self, batch_entries, system_prompt, user_prompt_template, max_tokens=4096
    ):
        """
        Process a batch of entries.
        batch_entries: List of dicts (e.g., [{'id': '1', 'title': '...'}, ...])
        """
        # Construct batch prompt
        # We will send the whole batch as a JSON list in the user message

        user_content = json.dumps(batch_entries, ensure_ascii=False, indent=2)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ]

        try:
            response, provider_name, model_name = self.call_llm(
                messages, response_format={"type": "json_object"}, max_tokens=max_tokens
            )
            content = response["choices"][0]["message"]["content"]

            try:
                # Use robust repair tool
                results = repair_and_parse_json(
                    content, source_info=f"{provider_name}:{model_name}"
                )

                if results is None:
                    return []

                # Normalize to list of dicts
                final_results = []
                if isinstance(results, dict):
                    if "documents" in results and isinstance(
                        results["documents"], list
                    ):
                        final_results = results["documents"]
                    else:
                        # Try to find any list value
                        for v in results.values():
                            if isinstance(v, list):
                                final_results = v
                                break
                elif isinstance(results, list):
                    final_results = results

                # Attach provider info
                for item in final_results:
                    if isinstance(item, dict):
                        item["provider"] = provider_name
                        item["model"] = model_name

                return final_results

            except Exception as e:
                print(f"[LLMManager] Error processing JSON: {e}")
                return []

        except Exception as e:
            print(f"[LLMManager] Batch processing failed: {e}")
            return []

    def call_provider_api(
        self,
        provider_name: str,
        messages: list,
        model_name: str = None,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        max_retries: int = 3,
    ) -> dict:
        """
        Directly call a specific provider's API with retries.

        Args:
            provider_name: The name of the provider.
            model_name: Optional specific model to target (if multiple providers share a name).
            messages: OpenAI-style messages list.

        Returns:
            Dict containing 'content', 'model', 'provider', 'finish_reason'.
        """
        # Find provider matching name and optionally model
        params = [p for p in self.providers if p.name == provider_name]
        if model_name:
            params = [p for p in params if p.model == model_name]

        provider = params[0] if params else None

        if not provider:
            crietera = f"name='{provider_name}'"
            if model_name:
                crietera += f", model='{model_name}'"
            raise ValueError(
                f"Provider matching {crietera} not found in configuration."
            )

        base_delay = 2

        for attempt in range(max_retries):
            # Check cooldown
            if not provider.is_available():
                wait_remain = provider.cooldown_until - time.time()
                if wait_remain > 0:
                    print(
                        f"[LLMManager] Provider {provider_name} is cooling down, waiting {wait_remain:.1f}s..."
                    )
                    time.sleep(wait_remain + 0.1)

            headers = {
                "Authorization": f"Bearer {provider.api_key}",
                "Content-Type": "application/json",
            }
            # 自动补全 chat/completions 后缀
            url = provider.base_url
            if "/chat/completions" not in url:
                url = f"{url}/chat/completions"

            payload = {
                "model": provider.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }

            try:
                response = requests.post(
                    url, headers=headers, json=payload, timeout=300
                )

                if response.status_code == 429:
                    print(
                        f"[LLMManager] {provider.name} rate limited (attempt {attempt+1})"
                    )
                    provider.mark_rate_limited()
                    continue

                if response.status_code >= 500:
                    print(
                        f"[LLMManager] {provider.name} server error (attempt {attempt+1})"
                    )
                    provider.mark_failed()
                    time.sleep(base_delay * (2**attempt))
                    continue

                response.raise_for_status()

                resp_json = response.json()
                choices = resp_json.get("choices", [])

                if choices and choices[0].get("message"):
                    content = choices[0]["message"]["content"]
                    return {
                        "content": content,
                        "model": provider.model,
                        "provider": provider.name,
                        "finish_reason": choices[0].get("finish_reason"),
                    }
                else:
                    print(
                        f"[LLMManager] Invalid response structure from {provider.name}"
                    )
                    provider.mark_failed()

            except Exception as e:
                print(f"[LLMManager] Error calling {provider.name}: {e}")
                provider.mark_failed()
                time.sleep(base_delay * (2**attempt))

        raise Exception(f"Failed to call {provider_name} after {max_retries} retries.")
