"""Hybrid RAG 检索链路"""

from __future__ import annotations
import math
from typing import Any

from api.schemas import KnowledgeChunk, KnowledgeHit, RetrievalPlan
from config.settings import FINAL_TOP_K, KEYWORD_TOP_K, LOW_CONFIDENCE_THRESHOLD, VECTOR_TOP_K
from embeddings.client import DEFAULT_EMBEDDING_CLIENT, EmbeddingClient, embed_text, embed_texts
from rag.knowledge_base import load_knowledge_chunks
from rag.planning import normalize_query, topic_allowed

_VECTOR_STORE_CACHE: dict[int, list[tuple[KnowledgeChunk, list[float]]]] = {}

def cosine_similarity(a: list[float], b: list[float]) -> float:
    """计算向量 a 和 b 之间的余弦相似度。"""
    if not a or not b:
        raise ValueError("向量不能为空")
    if len(a) != len(b):
        raise ValueError("向量维度不匹配")
    dot_product = sum(a[i] * b[i] for i in range(len(a)))
    a_norm = math.sqrt(sum(a[i] ** 2 for i in range(len(a))))
    b_norm = math.sqrt(sum(b[i] ** 2 for i in range(len(b))))
    return dot_product / (a_norm * b_norm)

def chunk_embedding_text(chunk: KnowledgeChunk) -> str:
    return f"{chunk.title} \n {chunk.section}\n关键词:{" ".join(chunk.keywords)} \n {chunk.text}"


def get_vector_store(embedding_client: EmbeddingClient | None = None) -> list[tuple[KnowledgeChunk, list[float]]]:
    """按 embedding 客户端缓存知识向量，避免每轮重复向量化。"""

    client = embedding_client or DEFAULT_EMBEDDING_CLIENT
    cache_key = id(client)
    if cache_key not in _VECTOR_STORE_CACHE:
        chunks = load_knowledge_chunks()
        embeddings = embed_texts([chunk_embedding_text(chunk) for chunk in chunks], client)
        _VECTOR_STORE_CACHE[cache_key] = list(zip(chunks, embeddings))
    return _VECTOR_STORE_CACHE[cache_key]

def vector_retrieve(plan: RetrievalPlan, embedding_client: EmbeddingClient | None = None) -> list[KnowledgeHit]:
    """根据向量检索知识片段。"""
    print("  · [向量召回] 逐条计算余弦相似度（仅保留允许主题）:")
    query_embedding = embed_text(normalize_query(plan.rewritten_query), embedding_client)
    hits: list[KnowledgeHit] = []
    for chunk, chunk_embedding in get_vector_store(embedding_client):
        if not topic_allowed(chunk, plan):
            print(f"    - {chunk.chunk_id}: 主题 {chunk.topic} 不在允许范围 {plan.allowed_topics}，跳过")
            continue
        vector_score = cosine_similarity(query_embedding, chunk_embedding)
        score = round(max(0.0, min(1.0, vector_score)), 3)
        matched = [keyword for keyword in chunk.keywords if keyword.lower() in normalize_query(plan.rewritten_query).lower()]
        print(f"    - {chunk.chunk_id}: 相似度={score} 命中关键词={matched or '无'}")
        hits.append(
            KnowledgeHit(
                chunk=chunk,
                score=score,
                vector_score=score,
                sources=["vector"],
                matched_keywords=matched,
            )
        )
    top = sorted(hits, key=lambda hit: hit.vector_score, reverse=True)[:VECTOR_TOP_K]
    print(f"  · [向量召回] 取前 {VECTOR_TOP_K} 条: {[h.chunk.chunk_id for h in top]}")
    return top

def keyword_retrieve(plan: RetrievalPlan) -> list[KnowledgeHit]:
    """根据关键词检索知识片段。"""
    print("  · [关键词召回] 逐条匹配知识片段关键词:")
    chunks = load_knowledge_chunks()
    hits: list[KnowledgeHit] = []
    for chunk in chunks:
        if not topic_allowed(chunk, plan):
            continue
        matched = [keyword for keyword in chunk.keywords if keyword.lower() in normalize_query(plan.rewritten_query).lower()]
        if matched:
            keyword_score = round(len(matched) / len(chunk.keywords), 3)
            print(f"    - {chunk.chunk_id}: 命中 {matched}，关键词分={keyword_score}（{len(matched)}/{len(chunk.keywords)}）")
            hits.append(
                KnowledgeHit(
                    chunk=chunk,
                    score=keyword_score,
                    vector_score=0.0,
                    keyword_score=keyword_score,
                    sources=["keyword"],
                    matched_keywords=matched,
                )
            )
    top = sorted(hits, key=lambda hit: hit.score, reverse=True)[:KEYWORD_TOP_K]
    print(f"  · [关键词召回] 取前 {KEYWORD_TOP_K} 条: {[h.chunk.chunk_id for h in top]}")
    return top

def merge_hybrid_hits(plan: RetrievalPlan, vector_hits: list[KnowledgeHit], keyword_hits: list[KnowledgeHit]) -> list[KnowledgeHit]:
    """合并向量和关键词检索结果。"""
    merged: dict[str, KnowledgeHit] = {}
    for hit in [*vector_hits, *keyword_hits]:
        chunk_id = hit.chunk.chunk_id 
        current = merged.get(chunk_id)
        if current is None:
            merged[chunk_id] = hit
            continue
        sources = list(dict.fromkeys([*current.sources, *hit.sources]))
        matched = list(dict.fromkeys([*current.matched_keywords, *hit.matched_keywords]))
        merged[chunk_id] = current.model_copy(
            update={
                "vector_score": max(current.vector_score, hit.vector_score),
                "keyword_score": max(current.keyword_score, hit.keyword_score),
                "sources": sources,
                "matched_keywords": matched,
            }
        )
    final_hits: list[KnowledgeHit] = []
    print("  · [混合合并] 逐条计算最终得分（base + 路由加权 + 新鲜度）:")
    for hit in merged.values():
        if hit.chunk.status == "expired" and "当前" in plan.rewritten_query:
            print(f"    - {hit.chunk.chunk_id}: 已过期且问题涉及“当前”，直接丢弃")
            continue
        route_boost = 0.08 if hit.chunk.topic in plan.allowed_topics else 0.0
        freshness_boost = 0.60 if hit.chunk.status == "current" else -0.1
        # 先取向量分数与关键词分数的最大值作为基础得分
        base_score = max(hit.vector_score, hit.keyword_score)
        # 叠加路由权重提升分与内容新鲜度提升分
        boosted_score = base_score + route_boost + freshness_boost
        # 将总分限制在[0.0, 1.0]区间内避免越界
        clamped_score = max(0.0, min(1.0, boosted_score))
        # 最终得分保留3位小数
        score = round(clamped_score, 3)
        print(f"    - {hit.chunk.chunk_id}: base={base_score}（向量={hit.vector_score}, 关键词={hit.keyword_score}）"
              f" 路由+{route_boost} 新鲜度{freshness_boost:+.2f} → 最终={score}")
        reasons = [f"{source}召回" for source in hit.sources]
        if route_boost:
            reasons.append(f"{plan.scene}场景过滤命中")
        if freshness_boost:
            reasons.append(f"{hit.chunk.status}新鲜度提升")
        final_hits.append(hit.model_copy(update={"score": score, "rerank_reasons": reasons}))
    return sorted(final_hits, key=lambda hit: hit.score, reverse=True)[:FINAL_TOP_K]

def retrieve_knowledge(plan: RetrievalPlan) -> tuple[list[KnowledgeHit], dict[str, Any]]:
    """执行 Hybrid RAG，并返回命中结果和调试信息。"""

    vector_hits = vector_retrieve(plan)
    keyword_hits = keyword_retrieve(plan)
    final_hits = merge_hybrid_hits(plan, vector_hits, keyword_hits)
    debug = {
        "vector_chunk_ids": [hit.chunk.chunk_id for hit in vector_hits],
        "keyword_chunk_ids": [hit.chunk.chunk_id for hit in keyword_hits],
        "source_scores": {
            hit.chunk.chunk_id: {"vector": hit.vector_score, "keyword": hit.keyword_score, "final": hit.score, "sources": hit.sources}
            for hit in final_hits
        },
    }
    return final_hits, debug


def is_low_confidence(hits: list[KnowledgeHit]) -> bool:
    """根据最高分判断本轮是否低置信。"""

    if not hits:
        return True
    return hits[0].score < LOW_CONFIDENCE_THRESHOLD
