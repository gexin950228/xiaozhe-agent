""" 第16课只是索引和RAG检索缓存
索引缓存的是只是结构，检索缓存只缓存稳定知识命中；最终回答和事实业务问题不能缓存
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from api.schemas import KnowledgeChunk, KnowledgeHit, KnowledgeIndex, RetrievalCacheEntry, RetrievalPlan
from config.settings import LOW_CONFIDENCE_THRESHOLD
from rag.knowledge_base import load_knowledge_chunks
from rag.planning import is_realtime_business_query, normalize_query

KNOWLEDGE_INDEX: KnowledgeIndex | None = None
RAG_RETRIEVAL_CACHE: dict[str, RetrievalCacheEntry] = {}

def build_knowledge_index(chunks: list[KnowledgeChunk]) -> KnowledgeIndex:
    # 根据知识片段构建索引
    payload = json.dumps([chunk.model_dump() for chunk in chunks], ensure_ascii=False, sort_keys=True)
    fingerprint = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    inverted: dict[str, list[str]] = {}
    for chunk in chunks:
        for keyword in chunk.keywords:
            inverted.setdefault(keyword, []).append(chunk.chunk_id)
    return KnowledgeIndex(
        version=f"idx-{fingerprint}",
        fingerprint=fingerprint,
        chunk_count=len(chunks),
        chunks_by_id={chunk.chunk_id: chunk for chunk in chunks},
        inverted_index=inverted,
    )

def get_knowledge_index() -> KnowledgeIndex:
    """懒加载当前进程内知识索引"""
    global KNOWLEDGE_INDEX 
    if KNOWLEDGE_INDEX is None:
        KNOWLEDGE_INDEX = build_knowledge_index(load_knowledge_chunks())
    return KNOWLEDGE_INDEX

def reset_index_and_cache() -> None:
    """重置知识索引和RAG检索缓存"""
    global KNOWLEDGE_INDEX, RAG_RETRIEVAL_CACHE
    KNOWLEDGE_INDEX = None
    RAG_RETRIEVAL_CACHE.clear()
    
def cache_key_for(plan: RetrievalPlan, index: KnowledgeIndex) -> str: 
    """为检索计划和缩印版本生成缓存key"""
    payload = json.dumps(
        {
        "index_version": index.version,
        "scene": plan.scene,
        "normalized_query": normalize_query(plan.rewritten_query),
        "allowed_topic": sorted(plan.allowed_topics),
        "keyword_terms": sorted(plan.keyword_terms),
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

def cache_policy_for(plan: RetrievalPlan, hits: list[KnowledgeHit]) -> dict[str, Any]:
    """根据实时性和检索证据判断本轮结果能否缓存"""
    realtime = is_realtime_business_query(plan.original_query)
    if realtime: 
        cacheable = False
        reason = "事实订单、物流、库存或退款进度不能缓存为知识库答案"
    elif not hits:
        cacheable = False
        reason = "尚未获得可验证的稳定知识命中，本轮不写入检索缓存"
    else:
        top_hit_reliable = hits[0].score >= LOW_CONFIDENCE_THRESHOLD
        published_hits_only = all(hit.chunk.status in {"current", "reference"} for hit in hits)
        cacheable = top_hit_reliable and published_hits_only
        reasons = (
            "检索结果通过置信度门，且值来自当前或参考状态的已发布知识，可以缓存。"
            if cacheable
            else "检索结果未通过置信度门，或包含未发布状态的知识，不能缓存。"
        )
        
    return {
        "cacheable": cacheable,
        "scope": reason,
        "scope": "retrieval_hits_only",
        "evidence": {
            "top_topic": hits[0].chunk.topic if hits else None,
            "top_score": hits[0].score if hits else None,
            "knowledge_statuses": list(dict.fromkeys([hit.chunk.status for hit in hits])),
        }
    }
    
