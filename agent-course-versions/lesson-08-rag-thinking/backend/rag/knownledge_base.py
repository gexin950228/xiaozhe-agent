"""第08课基础RAG知识库"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from api.schemas import ChatRequest, Intent, IntentResult, KnowledgeHit, KnowledgeSnippet, KnowledgeSection, SourceDocument
from config.settings import KNOWLEDGE_DIR, RAG_TOP_K

def parse_metadata_value(value: str) -> Any:
    """解析md front matter 或章节注解里的简单元数据值"""
    parsed_value = value.strip()
    if parsed_value.startswith("[") and parsed_value.endswith("]"):
        return [
            item.strip().strip("\"'")
            for item in parsed_value[1:-1].split(",")
            if item.strip()
        ]
    if "," in parsed_value:
        return [
            item.strip().strip("\"'")
            for item in parsed_value.split(",")
            if item.strip()
        ]
    return parsed_value
    
def parse_front_matter(markdown: str) -> tuple[dict[str, Any], str]:
    """拆出Markdown文档顶部的元数据和征文"""
    if not markdown.startswith("---"):
        return {}, markdown
    end_marker = markdown.find("\n---", 3)
    if end_marker == -1:
        return {}, markdown
    raw_metadata = markdown[3:end_marker].strip()
    body = markdown[end_marker+4:].lstrip()
    metadata: dict[str, Any] = {}
    for raw_line in raw_metadata.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = parse_metadata_value(value)
        metadata[key] = value
    return metadata, body

def parse_section_metadata(line: str) -> dict[str, Any]:
    """解析章节前的HTML注释元数据"""
    stripped = line.strip()
    if not stripped.startswith("<!--") or not stripped.endswith("-->"):
        return {}
    
    raw_metadata = stripped.removeprefix("<!--").removesuffix("-->").strip()
    metadata: dict[str, Any] = {}
    for part in raw_metadata.split(";"):
        if ":" not in part:
            continue
        key, value = part.split(":", 1)
        metadata[key.strip()] = parse_metadata_value(value)
    return metadata

def load_source_documents() -> list[SourceDocument]:
    """读取知识库目录下的所有Markdown文件"""
    documents: list[SourceDocument] = []
    for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
        metadata, body = parse_front_matter(path.read_text(encoding="utf-8"))
        title = str(metadata.get("title", path.stem))
        documents.append(SourceDocument(
            source_path=path.name,
            title=title,
            metadata=metadata,
            body=body,
        ))
    return documents

def parse_sections(document: SourceDocument) -> list[KnowledgeSection]:
    """解析Markdown文档中的章节"""
    sections: list[KnowledgeSection] = []
    current_title = document.title
    current_lines: list[str] = []
    current_section_metadata: dict[str, Any] = {}
    section_index = 0
    def flush_section() -> None:
        """将当前累计的章节内容写入sections。"""
        nonlocal section_index, current_lines, current_title, current_section_metadata
        text = "\n".join(line for line in current_lines if line.strip()).strip()
        if not text:
            current_lines = []
            current_section_metadata = {}
            return
        section_index += 1
        raw_keywords = current_section_metadata.get("keywords") or document.metadata.get("tags") or []
        keywords = [str(keyword).strip() for keyword in raw_keywords if str(keyword).strip()]
        snippet_id = current_section_metadata.get("chunk_id")
        sections.append(
            KnowledgeSection(
                source_path=document.source_path,
                document_title=document.title,
                section_index=section_index,
                section=current_title,
                snippet_id=str(snippet_id) if snippet_id else None,
                keywords=keywords,
                effective_status = str(
                    current_section_metadata.get("effective_status")
                    or document.metadata.get("effective_status")
                    or "active"
                ),
                text=text,
            )
        )
        current_lines = []
        current_section_metadata = {}

    for raw_line in document.body.splitlines():
        line = raw_line.rstrip()
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            flush_section()
            current_title = line.removeprefix("## ").strip()
            continue
        parsed_medata = parse_section_metadata(line)
        if parsed_medata:
            current_section_metadata.update(parsed_medata)
            continue
        current_lines.append(line)
        
    flush_section()
    return sections

def topic_from_document(document: SourceDocument) -> Intent:
    """根据文档domain粗略映射到客服意图"""
    domain = str(document.metadata.get("domain") or "")
    domain_intent_map: dict[str, Intent] = {
        "promotion": "promotion_consult",
        "after_sale": "refund_request",
        "shipping": "order_query",
        "product": "product_consult",
    }
    return domain_intent_map.get(domain, "unknown")

def load_knowledge_snippets() -> list[KnowledgeSnippet]:
    """把所有MArkdown文档转为第08课使用的知识片段"""
    snippets: list[KnowledgeSnippet] = []
    for document in load_source_documents():
        topic = topic_from_document(document)
        for section in parse_sections(document):
            snippet_id = section.snippet_id or f"{Path(document.source_path).stem}-s{section.section_index}"
            snippets.append(
                KnowledgeSnippet(
                    snippet_id=snippet_id,
                    title=section.section,
                    topic=topic,
                    keywords=section.keywords,
                    effective_status=section.effective_status,
                    text=section.text,
                )
            )
    return snippets 

def first_macthed_keywords(message: str, keywords: list[str]) -> list[str]:
    # 返回一段文本命中的知识关键词
    return [keyword for keyword in keywords if keyword in message]

def retrieve_relevant_knowledge(user_message: str, intent: Intent) -> list[KnowledgeHit]:
    """返回一段文本命中的知识关键词"""
    message = user_message.lower()
    hits: list[KnowledgeHit] = []
    for snippet in load_knowledge_snippets():
        asks_for_history = any(word in message for word in ["历史", "2024", "双11", "复盘"])
        if snippet.effective_status != "active" and not asks_for_history:   
            continue
        matched = first_macthed_keywords(message, snippet.keywords)
        if not matched:
            continue
        
        # 第08课先用最小可理解的相关性：关键词命中+当前粗意图加权
        keyword_score = len(matched) / max(len(snippet.keywords), 1)
        topic_boost = 0.2 if snippet.topic == intent else 0
        score = min(1.0, keyword_score + topic_boost)
        hits.append(KnowledgeHit(snippet=snippet, score=round(score, 3), matched_keywords=matched))
    return sorted(hits, key=lambda hit: hit.score, reverse=True)[:RAG_TOP_K]

def render_rag_messages(
    request: ChatRequest,
    hits: list[KnowledgeHit],
    intent_result: IntentResult,
    ) -> list[dict[str, str]]:
    """渲染RAG消息"""
    retrieved_context = "\n\n".join(
        f"[{hit.snippet.snippet_id} |  score={hit.score}] {hit.snippet.title}\n{hit.snippet.text}" for hit in hits
    )
    if not retrieved_context:
        retrieved_context = "当前没有命中相关知识。回答是要说明没有可开依据，不能编规则。"
    system_message = (
        "你是小哲电商的客服Agent。当前版本开始使用RAG思路"
        "只把本轮检索到的相关知识交给模型，不再把所有知识都交给模型。"
        "如果检索结果不足，必须承认没有可开依据"
    )
    user_message = (
        "小哲电商系统确认的当前用户事实：\n"
        f"- user_id: {request.runtime_user_id}\n"
        f"- member_level: {request.runtime_member_level or '未提供'}\n"
        f"- risk_level: {request.runtime_risk_level or '未提供'}\n"
        "\n"
        f"粗意图：{intent_result.intent}\n"
        f"粗意图说明：{intent_result.explanation}\n"
        "\n"
        "本轮检索到的相关知识：\n"
        f"{retrieved_context}\n"
        "\n"
        "用户原话：\n"
        f"{request.user_message}"
    )
    return [{"role": "system", "content": system_message}, {"role": "user", "content": user_message}]

