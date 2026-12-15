"""第13课知识片段读取"""

from __future__ import annotations

import json

from api.schemas import KnowledgeChunk
from config.settings import KNOWLEDGE_PATH

def load_knowledge_chunks() -> list[KnowledgeChunk]:
    """从 JSON 文件加载知识片段。"""
    with KNOWLEDGE_PATH.open("r", encoding="utf-8") as f:
        return [KnowledgeChunk.model_validate(item) for item in json.load(f)]

