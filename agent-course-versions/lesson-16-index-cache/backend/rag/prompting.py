"""第16节课 Prompt和Citation构造"""

from __future__ import annotations
from api.schemas import ChatRequest, Citation, KnowledgeHit, KnowledgeIndex, RetrievalPlan 

def build_citation(hits: list[KnowledgeHit]) -> list[Citation]:
    """根据检索结果构建Citation列表"""
    return [
        Citation(
            citation_id=f"{index}",
            source_title=hit.chunk.title,
            source_path=hit.chunk.source_path,
            chunk_id=hit.chunk.chunk_id,
            score=hit.score,
            snippet=hit.chunk.text,  
        )
        for index, hit in enumerate(hits, start=1)
    ]
    
def render_rag_messages(request: ChatRequest, plan: RetrievalPlan, hits: list[KnowledgeHit], index: KnowledgeIndex) -> list[dict[str, str]]:
    """根据检索结果渲染RAG消息"""
    evidence = "\n".join(
        f"[{index}] {hit.chunk.title} sources={','.join(hit.sources)} score={hit.score} \n {hit.chunk.text}"
        for index, hit in enumerate(hits, start=1)
    )
    return [
        {
            "role": "system",
            "content": (
                "你是小折电商公司的客服Agent。只能依据当前索引版本里的稳定知识回答;"
                "事实订单、物流、库存和退款进度需要工作工具核验。"
            )
        },
        {
            "role": "user",
            "content": (
                f"缩印版本: {index.version}\n"
                f"用户原话: {request.user_message}\n"
                f"pre-retrieval场景: {plan.scene}\n"
                f"检索问题: {plan.rewritten_query}\n"
                f"Hybrid RAG命中: \n{evidence}"
            ),
        },
    ]