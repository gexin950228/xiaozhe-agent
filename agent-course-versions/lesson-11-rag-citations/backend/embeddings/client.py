"""OpenAI 兼容 embedding 客户端
在这一层只负责'文本转向量', 不关心RAG怎么排序或怎么组织Prompt
"""

from __future__ import annotations

import api
import hashlib
import os
from typing import Any
from course_runtime.course_logging import log_embedding_summary
from config.settings import DEFAULT_EMBEDDING_MODEL, DEFAULT_EMBEDDING_BASE_URL, api_key_is_missing, load_course_env

import httpx
import json

class EmbeddingsClient:
    """调用硅基流动IpenAI兼容Embedding接口，把文本脚本上用大模型完成向量化"""
    def __init__(
        self,
        *, 
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        http_client: httpx.Client | None = None,        
        ) -> None:    
        """保存 embedding 服务配置，并初始化进程内文本缓存 """
        self.api_key = api_key
        self.base_url  = base_url
        self.model = model
        self.http_client = http_client
        self._cache: dict[str, list[float]] = {}
        
    def _cache_key(self, base_url: str, model: str, text:str) -> str:
        """用服务、模型和文本生成固定长度缓存key"""
        raw_key = json.dumps([base_url, model, text], ensure_ascii=False, separators=(",",  ":"))
        

        return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
    
    def _settings(self) -> tuple[str, str, str]:
        """解析embedding调用所需的key, base_url和模型名"""
        load_course_env()
        api_key = self.api_key or os.getenv("AGENT_OPENAI_API_KEY")
        if api_key is None or api_key_is_missing(api_key):
            raise RuntimeError("AGENT_OPENAI_API_KEY is not set")
        base_url = (self.base_url or os.getenv("AGENT_OPENAI_BASE_URL") or DEFAULT_EMBEDDING_BASE_URL).rstrip("/")
        model = self.model or os.getenv("AGENT_EMBEDDING_MODEL") or DEFAULT_EMBEDDING_MODEL
        return api_key, base_url, model
    
    def embed(self, text: str) -> list[float]:
        """把单条文本转换成embeddings。"""
        api_key, base_url, model = self._settings()
        cache_key = self._cache_key(base_url, model, text)
        if cache_key in self._cache:
            return self._cache[cache_key]
        response = self._post(
            f"{base_url}/embeddings",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "input": text},
        )
        response.raise_for_status()
        payload = response.json()
        embedding = payload["data"][0]["embedding"]
        vector = [float(value) for value in embedding]
        self._cache[cache_key] = vector
        return vector

    def embed_many(self, texts: list[str]) -> list[list[float]]:
            """把多条文本转换成embeddings。"""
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
                data = sorted(
                    payload["data"],
                    key=lambda item: int(item.get("index", 0))
                )
                log_embedding_summary(
                    model=model, input_count=len(missing_texts), dimensions=len(data[0]["embedding"]) if data else 0
                )
                for cache_key, item in zip(missing_keys, data):
                    self._cache[cache_key] = [float(value) for value in item["embedding"]]
            return [self._cache[self._cache_key(base_url, model, text)] for text in texts]

    def _post(self, url: str, headers: dict[str, str], json: dict[str, Any]) -> httpx.Response:
        """发送embedding HTTP请求，测试时可替换为mock client"""
        if self.http_client is not None:
            return self.http_client.post(url, headers=headers, json=json)
        return httpx.post(url, headers=headers, json=json, timeout=60)
    
DEFAULT_EMBEDDING_CLIENT = EmbeddingClient()
def read_embedding_model_name() -> str:
    """读取当前 embedding 模型名，用于调试输出。"""

    load_course_env()
    return os.getenv("AGENT_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)


def embed_text(text: str, embedding_client: EmbeddingClient | None = None) -> list[float]:
    """用指定或默认 embedding 客户端向量化单条文本。"""

    client = embedding_client or DEFAULT_EMBEDDING_CLIENT
    return client.embed(text)


def embed_texts(texts: list[str], embedding_client: EmbeddingClient | None = None) -> list[list[float]]:
    """用指定或默认 embedding 客户端批量向量化文本。"""

    client = embedding_client or DEFAULT_EMBEDDING_CLIENT
    return client.embed_many(texts)
