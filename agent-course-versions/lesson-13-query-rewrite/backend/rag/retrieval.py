"""第 13 课向量检索和低置信判断。"""

from __future__ import annotations
import math

from api.schemas import KnowledgeChunk, KnowledgeHit, VectorRecord

from config.settings import LOW_CONFIDENCE_THRESHOLD, RETRIEVAL_SCORE_THRESHOLD, TOP_K, CANDIDATE_K, RERANK_MODEL
from embeddings.client import DEFAULT_EMBEDDING_CLIENT, EmbeddingsClient, embed_text, embed_texts

from rag.knowledge_base import load_knowledge_chunks

_VECTOR_STORE_CACHE: dict[int, list[VectorRecord]] = {}

def cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        raise ValueError("left and right must have the same length")
    left_norm = math.sqrt(sum(x**2 for x in left))
    right_norm = math.sqrt(sum(x**2 for x in right))
    return sum(x * y for x, y in zip(left, right)) / (left_norm * right_norm)

def chunk_embedding_text(chunk: KnowledgeChunk) -> str:
    """拼出embedding的chunk文本"""
    return " ".join([chunk.title, chunk.section, " ".join(chunk.keywords), chunk.text])

def build_chunk_store(
    chunks: list[KnowledgeChunk] | None = None,
    embedding_client: EmbeddingsClient | None = None,
) -> list[VectorRecord]:
    """构建chunk向量存储"""
    source_chunks = chunks if chunks is not None else load_knowledge_chunks()
    embeddings = embed_texts([chunk_embedding_text(chunk) for chunk in source_chunks], embedding_client=embedding_client)
    return [
        VectorRecord(
            chunk=chunk,
            embedding=embedding,
        )
        for chunk, embedding in zip(source_chunks, embeddings)
    ]

def get_vector_store(embedding_client: EmbeddingsClient | None = None) -> list[VectorRecord]:
    client = embedding_client or DEFAULT_EMBEDDING_CLIENT
    cache_key = id(client)
    if cache_key not in _VECTOR_STORE_CACHE:
        _VECTOR_STORE_CACHE[cache_key] = build_chunk_store(embedding_client=client)
    return _VECTOR_STORE_CACHE[cache_key]

def retrieve_knowledge(
    query: str,
    top_k: int = TOP_K,
    threshold: float = RETRIEVAL_SCORE_THRESHOLD,
    embedding_client: EmbeddingsClient | None = None,
) -> list[KnowledgeHit]:
    """向量化查询文本，并按照相似度召回top_k知识片段"""
    query_embedding = embed_text(query, embedding_client)
    hits: list[KnowledgeHit] = []
    for record in get_vector_store(embedding_client=embedding_client):
        score = cosine_similarity(query_embedding, record.embedding)
        if score >= threshold:
            hits.append(KnowledgeHit(
                chunk=record.chunk,
                score=score,
            ))
    return sorted(hits, key=lambda x: x.score, reverse=True)[:top_k]

def is_low_confidence(hits: list[KnowledgeHit]) -> bool:
    """判断是否低置信"""
    return all(hit.score < LOW_CONFIDENCE_THRESHOLD for hit in hits)

def merge_candidates(*candidate_groups: list[KnowledgeHit]) -> list[KnowledgeHit]:
    """合并原始查询和改写查询召回的候选片段。"""

    merged: dict[str, KnowledgeHit] = {}
    for group in candidate_groups:
        for hit in group:
            current = merged.get(hit.chunk.chunk_id)
            if current is None or hit.vector_score > current.vector_score:
                merged[hit.chunk.chunk_id] = hit
    return sorted(merged.values(), key=lambda hit: hit.vector_score, reverse=True)[:CANDIDATE_K]