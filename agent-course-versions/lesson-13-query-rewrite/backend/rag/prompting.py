"""第 13 课 RAG Prompt 和 citation改造"""

from __future__ import annotations

from api.schemas import ChatRequest, Citation, KnowledgeHit, QueryRewrite

def build_citations(hits: list[KnowledgeHit]) -> list[Citation]:
    """根据可靠命中构建 citation 列表。"""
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

def render_rag_messages(request: ChatRequest, rewrite: QueryRewrite, hits: list[KnowledgeHit]) -> list[dict[str, str]]:
    """把改写查询和命中知识渲染成大模型输入"""
    evidence = "\n\n".join(
        f"[{index}] ({hit.chunk.chunk_id} | score={hit.score:.3f}) {hit.chunk.title}（{hit.chunk.effective_status}）\n{hit.chunk.text}"
        for index, hit in enumerate(hits, start=1)
    )
    if not evidence:
        evidence = "本轮检索没有可靠命中。回答时要承认没有找到可靠依据。"
    return [
        {
            "role": "system",
            "content": (
                "你是小哲电商公司的客服 Agent。当前回答只能依据本轮向量检索命中的知识片段；"
                "citations 由后端根据真实命中生成，不能由模型编造。"
                "涉及实时价格、库存、订单、物流或退款进度时，要说明需要业务系统核验。"
            ),
        },
        {
            "role": "user",
            "content": (
                f"用户原话：{rewrite.original_query}\n"
                f"检索改写问题：{rewrite.rewritten_query}\n"
                f"当前用户：{request.runtime_user_id}，会员等级：{request.runtime_member_level or '未提供'}\n"
                f"命中知识：\n{evidence}"
            ),
        },
    ]
