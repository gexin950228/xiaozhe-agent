"""第14课，只是片段读取"""

from __future__ import annotations

import json
from api.schemas import KnowledgeChunk
from config.settings import KNOWLEDGE_PATH

def load_knowledge_chunks() -> list[KnowledgeChunk]:
    with KNOWLEDGE_PATH.open(encoding="utf-8") as file:
        return [KnowledgeChunk.model_validate(line) for line in json.load(file)]

