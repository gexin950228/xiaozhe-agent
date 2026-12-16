# 第14课RAG Prompt和citation改造

from __future__ import annotations

from api.schemas import ChatRequest, Citation, KnowledgeHit, QueryRewrite

def build_citations(hits: list[KnowledgeHit]) -> list[Citation]:
    return [
        Citation(
            citation_id=f"C{index}",
            source_title=hit.chunk.title,
            source_path=hit.chunk.source_path,
            chunk_id=hit.chunk.chunk_id,
            score=hit.score,
            snippet=hit.chunk.text,
        )
        for index, hit in enumerate(hits, start=1)
    ]

def render_rag_messages(request: ChatRequest, rewrite: QueryRewrite, hits: list[KnowledgeHit]) -> list[dict]:
    # 把reranker重排后的知识渲染成模型输入
    evidence_lines = [
        f"{index}: {hit.chunk.title} score={hit.score} {hit.chunk.text}"
        for index, hit in enumerate(hits, start=1)
    ]
    evidence = "\n".join(evidence_lines)
    system_content = (
        "你是小哲电商公司的客服 Agent。只能依据 reranker 最终排序后的知识回答；"
        "涉及实时价格、库存、订单、物流或退款进度时，要说明需要业务系统核验。"
    )
    user_content = (
        f"用户原话：{request.user_message}\n"
        f"检索改写：{rewrite.rewritten_query}\n"
        f"重排后的知识：\n{evidence}"
    )
    print("\n" + "-" * 70)
    print("【第 8 步】拼接提示词（reranker 排序后的知识 → system + user）")
    print("  · 逐条添加重排后的知识片段：")
    for line in evidence_lines:
        print(f"    + {line}")
    print("  · 加上 system 角色约束 →")
    print(f"  [system]\n  {system_content}")
    print(f"  [user]\n{user_content}")
    return [
        {
            "role": "system",
            "content": system_content,
        },
        {
            "role": "user",
            "content": user_content,
        },
    ]
