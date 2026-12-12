""" 第10课Markdown到知识chunk的处理"""

from __future__ import annotations
from pathlib import Path
from typing import Any

from api.schemas import KnowledgeChunk, KnowledgeSection, SourceDocument
from config.settings import CHUNK_OVERLAP, CHUNK_SIZE, KNOWLEDGE_PATH


def parse_metadata_value(value: str) -> Any: 
    """解析Markdown元数据里的简单值"""
    parsed_value = value.strip()
    if parsed_value.startswith("[") and parsed_value.endswith("]"):
        return [
            item.strip().strip("\"'")
            for item in parsed_value[1:-1].split(",")
            if item.strip()
        ]
    if ","  in parsed_value:
        return [
            item.strip().strip("\"'")
            for item in parsed_value.split(",")
            if item.strip()
        ]
    return parsed_value

def parse_front_matter(markdown: str) -> tuple[dict[str, Any], str]:
    """拆除MArkdown顶部front matter和正文"""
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
        if not line or ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = parse_metadata_value(value)  
    return metadata, body

def parse_section_metadata(line: str) -> dict[str, Any]:
    """解析章节前HTML元数据"""
    stripped = line.strip()
    if not stripped.startswith("<!---") or not stripped.endswith("-->"):
        return {}
    raw_metadata = stripped.removeprefix("<!---").removeprefix("-->").strip()
    metadata: dict[str, Any] = {}
    for part in raw_metadata.split(";"):
        if ":" not in part:
            continue
        key, value = part.split(":", 1)
        metadata[key.strip()] = parse_metadata_value(value)
    return metadata

def load_source_document() -> list[SourceDocument]:
    """去读knowledge目录里所有的Markdown原文"""
    documents: list[SourceDocument] = []
    for path in sorted(KNOWLEDGE_PATH.glob("*.md")):
        metadata, body = parse_front_matter(path.read_text(encoding="utf-8"))
        title = str(metadata.get("title") or path.stem)
        documents.append(SourceDocument(source_path=path.name, title=title, metadata=metadata, body=body))
    return documents

def parse_section(document: SourceDocument) -> list[KnowledgeSection]:
    """把Markdown文档按照二级标题解析成业务章节"""
    sections: list[KnowledgeSection] = []
    current_title = document.title
    current_lines: list[str] = []
    current_section_metadata: dict[str, Any] = {}
    section_index = 0

    def flush_section() -> None:
        """把当前累计章节写入sections"""
        nonlocal section_index, current_lines, current_title, current_section_metadata
        text= "\n".join(line for line in current_lines if line.strip())
        if not text:
            current_lines = []
            current_section_metadata = {}
            return
        section_index += 1
        raw_keywords = current_section_metadata.get("keywords") or document.metadata.get("tags") or []
        keywords = [str(item).strip() for item in raw_keywords if item.strip()]
        chunk_id = current_section_metadata.get("chunk_id")
        effective_statuus = str(
            current_section_metadata.get("effective_status")
            or document.metadata.get("effective_status")
            or "active"
        )
        sections.append(
            KnowledgeSection(
                source_path = document.source_path,
                document_title = document.title,
                section_index=section_index,
                section=current_title,
                chunk_id=str(chunk_id) if chunk_id else None,
                keywords=keywords,
                effective_status=effective_statuus,
                text=text,
                metadata={
                    **document.metadata,
                    **current_section_metadata,
                    "source_path": document.source_path,
                    "document_title": document.title,
                    "section": current_title,
                    "section_index": section_index,
                },
            )
        )
        current_lines = []
        current_section_metadata = {}
    for raw_line in document.body.splitlines():
        line = raw_line.strip()
        if line.startswith("#"):
            continue
        if line.startswith("##"):
            flush_section()
            current_line = line.removeprefix("##").strip()
            continue
        parsed_metadata = parse_section_metadata(line)
        if parsed_metadata:
            current_section_metadata.update(parsed_metadata)
            continue
        current_lines.append(line)

    flush_section()
    return sections

def split_into_chunk(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """把文本按chunk_size和overlap切分成多个chunk"""
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end])
        start += overlap
    return chunks

def build_knowlwdge_chunks(
    chunk_size: int= CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
    ) -> list[KnowledgeChunk]:
    """默认Knoiwledge目录构建可向量化的知识chunk"""
    chunks: list[KnowledgeChunk] = []
    for document in load_source_document():
        for section in parse_section(document):
            section_chunks = split_into_chunk(section.text, chunk_size, overlap)
            for chunk_index, chunk_text in enumerate(section_chunks, start=1):
                base_chunk_id = section.chunk_id or f"{Path(section.source_path).stem}-{section.section_index}"
                chunk_id = base_chunk_id if len(section_chunks) == 1 else f"{base_chunk_id}-{chunk_index}"
                chunks.append(
                    KnowledgeChunk(
                        chunk_id=chunk_id,
                        title=section.section,
                        source_path=section.source_path,
                        section=section.section,
                        keywords=section.keywords,
                        effective_status=section.effective_status,
                        text=chunk_text,
                    )
                )
    return chunks
def load_knowledge_chunks() -> list[KnowledgeChunk]:
    """加载当前默认知识chunk"""
    return build_knowlwdge_chunks()

def query_asks_for_history(query:str) -> bool:
    """判断用户是否明确询问历史活动或复盘活动"""
    lowered_query = query.lower()
    return any(term in lowered_query for term in ["历史", "历史活动", "复盘", "复盘活动", "双11", "2024", "2025", "双十一"])

def should_include_chunk_for_query(chunk: KnowledgeChunk, asks_for_history: bool) -> bool:
    """根据有效状态和用户意图决定chunk是否进入候选集"""
    if chunk.effective_status == "active":
        return True
    """用户明确询问历史活动或复盘时，允许historical片段参与检索；默认只查当前有效规则"""
    return asks_for_history



