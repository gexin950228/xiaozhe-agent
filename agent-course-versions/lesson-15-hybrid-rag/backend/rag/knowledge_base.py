"""第15课知识库片段读取。"""

from __future__ import annotations
import json
from typing import Any

from api.schemas import KnowledgeChunk

from config.settings import KNOWLEDGE_PATH

def load_knowledge_chunks() -> list[KnowledgeChunk]:
    """从 knowledge_chunks.json 读取可检索知识片段。"""
    with KNOWLEDGE_PATH.open("r", encoding="utf-8") as f:
        data: Any = json.load(f)
    # 兼容两种格式：顶层 list，或 {"knowledge_chunks": [...]}
    raw_chunks = data["knowledge_chunks"] if isinstance(data, dict) else data
    chunks = [KnowledgeChunk(**chunk) for chunk in raw_chunks]
    print(f"  · [知识库] 加载 {len(chunks)} 条知识片段: {[c.chunk_id for c in chunks]}")
    return chunks
