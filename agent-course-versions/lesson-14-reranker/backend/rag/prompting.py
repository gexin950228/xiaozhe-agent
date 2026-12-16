# 第14课RAG Prompt和citation改造

from __future__ import annotations

from api.schemas import ChatRequest, Citation, Knowledge, KnowledgeHit, QueryRewrite

def build_citations(hits: list[Knowledge]) -> list[Citation]:
        return [

        citations(
            citation_id = f"C{index}",
            source_title = hit.chunk.title,
            source_path=hit.chunk.source_path,
            chunk_id=hit.chunk.chunk_id,
            score=hit.chunk.score,
            snippet=hit.chunk.text,
        )
        for index, hit in enumerate(hits, start=1)
    ]

def build_rag_messages(request: ChatRequest, rewrite: QueryRewrite, hits: list[KnowledgeHit]) -> list[dict]:
    # 把reranker重拍后的只是渲染成模型输入
    evidence = "\n".join(
        f"{index}: {hit.title} score={hit.score} {hit.text}"
        for index, hit in enumerate(hits, start=1)
    )
    return [
        {
            "role": "system",
            "content": (
                "你是小哲电商公司的客服 Agent。只能依据 reranker 最终排序后的知识回答；"
                "涉及实时价格、库存、订单、物流或退款进度时，要说明需要业务系统核验。"
            ),
        },
        {
            "role": "user",
            "content": (
                f"用户原话：{request.user_message}\n"
                f"检索改写：{rewrite.rewritten_query}\n"
                f"重排后的知识：\n{evidence}"
            ),
        },
    ]
