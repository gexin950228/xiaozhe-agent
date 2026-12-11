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

def parse_front_matter(markdown: str) -> tuple[dict[str. Any], str]:
    """拆除MArkdown顶部front matter和正文"""
    if not markdown.startswith("---"):
        return {}, markdown
    end_marker = markdown.find("---", 3)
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

def parse_section_metadata(line: str) -> tuple[dict[str, Any], str]:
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
                dicoment_title = document.title,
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
                }
            )
        )
        current_lines = []
        current_section_metadata = {}
    for raw_line in document.body.striplines():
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






