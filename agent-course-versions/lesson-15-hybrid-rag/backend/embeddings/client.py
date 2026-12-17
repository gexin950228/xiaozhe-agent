"""调用OpenAI 兼容embedding 客户端"""

from __future__ import annotations

from course_runtime.course_logging import log_embedding_summary

import json
import os
from typing import Any
import httpx
from config.settings import CHAT_MODEL_TIMEOUT_SECONDS, DEFAULT_EMBEDDING_BASE_URL, DEFAULT_EMBEDDING_MODEL, api_key_is_missing, load_course_env
import hashlib

class EmbeddingClient:
    """OpenAI 兼容embedding 客户端"""
    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url
        self.model = model
        self.http_client = http_client
        self.api_key = api_key
        self._cache: dict[str, list[float]] = {}
            
    def _cache_key(self, base_url: str, model: str, text: str) -> str:
        """根据文本生成缓存键"""
        raw_key = json.dumps([base_url, model, text], ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
    
    def _settings(self) -> tuple[str, str, str]:
        """解析embedding调用所需的key, base_url和model_name"""
        load_course_env()
        api_key = self.api_key or os.getenv("AGENT_OPENAI_API_KEY")
        if api_key_is_missing(api_key):
            raise ValueError("OpenAI API Key is not set in environment or config file.")
        base_url = (self.base_url or os.getenv("AGENT_EMBEDDING_BASE_URL", DEFAULT_EMBEDDING_BASE_URL))
        model = self.model or os.getenv("AGENT_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)
        return api_key, base_url, model
        
    def embed(self, text: str) -> list[float]:
        """调用embedding模型，返回文本的向量表示"""
        api_key, base_url, model = self._settings()
        cache_key = self._cache_key(base_url, model, text)
        if cache_key in self._cache:
            return self._cache[cache_key]
        response = self._post(
            f"{base_url}/embeddings",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"input": text, "model": model},
        )
        
        response.raise_for_status()
        payload = response.json()
        vector = [float(value) for value in payload["data"][0]["embedding"]]
        log_embedding_summary(model=model, input_count=1, dimensions=len(vector))
        self._cache[cache_key] = vector
        return vector
        
    def embed_many(self, texts: list[str]) -> list[list[float]]:
        """调用embedding模型，返回文本列表的向量表示"""
        api_key, base_url, model = self._settings()
        missing_texts: list[str] = []
        missing_keys: list[str] = []
        seen_missing_keys: set[str] = set()

        for text in texts:
            cache_key = self._cache_key(base_url, model, text)
            if cache_key in self._cache or cache_key in seen_missing_keys:
                continue
            seen_missing_keys.add(cache_key)
            missing_texts.append(text)
            missing_keys.append(cache_key)

        if missing_texts:
            response = self._post(
                f"{base_url}/embeddings",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={"model": model, "input": missing_texts},
            )
            response.raise_for_status()
            payload = response.json()
            data = sorted(payload["data"], key=lambda item: int(item.get("index", 0)))
            log_embedding_summary(
                model=model, input_count=len(missing_texts), dimensions=len(data[0]["embedding"]) if data else 0
            )
            for cache_key, item in zip(missing_keys, data):
                self._cache[cache_key] = [float(value) for value in item["embedding"]]

        return [self._cache[self._cache_key(base_url, model, text)] for text in texts]
    def _post(self, url: str, headers: dict[str, str], json: dict[str, Any]) -> httpx.Response:
        """封装httpx.post，添加超时设置"""
        if self.http_client is not None:
            return self.http_client.post(url, headers=headers, json=json, timeout=CHAT_MODEL_TIMEOUT_SECONDS)

        return httpx.post(url, headers=headers, json=json, timeout=CHAT_MODEL_TIMEOUT_SECONDS)
        
DEFAULT_EMBEDDING_CLIENT = EmbeddingClient()

def read_embedding_model_name() -> str:
    load_course_env()
    return os.getenv("AGENT_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)
    
def embed_text(text: str, embedding_client: EmbeddingClient | None = None) -> list[float]:
    """调用embedding模型，返回文本的向量表示"""
    client = embedding_client or DEFAULT_EMBEDDING_CLIENT
    return client.embed(text)
    
    
def embed_texts(texts: list[str], embedding_client: EmbeddingClient | None = None) -> list[list[float]]:
    """调用embedding模型，返回文本列表的向量表示"""
    client = embedding_client or DEFAULT_EMBEDDING_CLIENT
    return client.embed_many(texts)