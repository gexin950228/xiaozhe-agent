"""Data Structure Of Lesson13
This class add QueryRewrite to separate origin question of user and final prompt
"""

from __future__ import annotations
from typing import Any, Literal
from pydantic import BaseModel, Field

ReasoningView = Literal["default", "off", "summary", "teaching"]
Intent = Literal[
    "general_chat",
    "promotion_consult",
    "product_consult",
    "order_query",
    "refund_request",
    "complaint",
    "unknown",
]

KnowledgeTopic = Literal["promotion", "product", "after_sale", "shipping"]
KnowledgeStatus = Literal["current", "expired", "reference"]

class ChatRequest(BaseModel):
    # chat request
    session_id: str = Field(...,description="会话ID")
    runtime_user_id: str = Field(...,description="调试后台当前选择的可信用户ID")
    runtime_nickname: str | None = Field(default=None, description="调试后台当前选择的可信用户昵称")
    user_message: str = Field(...,description="用户原始问题")
    runtime_member_level: str | None = Field(default=None, description="调试后台当前选择的可信用户会员等级")
    runtime_risk_level: str | None = Field(default=None, description="调试后台当前选择的可信用户风险等级")
    reasoning_view: ReasoningView = "default"
    debug: bool = True
    runtime_context: dict[str, Any] | None = None

class KnowledgeChunk(BaseModel):
    """用于embedding和向量召回的知识片段"""
    chunk_id: str
    title: str
    source_path: str
    section: str
    keywords: list[str]
    effective_status: str = "active"
    text: str

class KnowledgeHit(BaseModel):
    """向量检索命中的知识片段和相似分数"""
    chunk: KnowledgeChunk
    score: float

class QueryRewrite(BaseModel):
    original_query: str
    rewritten_query: str
    applied: bool
    added_terms: list[str]
    reason: str

class VectorRecord(BaseModel):
    chunk: KnowledgeChunk
    embedding: list[float]

class Citation(BaseModel):
    """返回给调试后台的引用证据。"""
    citation_id: str
    source_title: str
    source_path: str
    chunk_id: str
    score: float
    snippet: str

class ChatResponse(BaseModel):
    """Agent 返回给调试后台的完整响应。"""

    session_id: str
    answer: str
    intent: Intent
    citations: list[Citation]
    reasoning_summary: list[str]
    session_state: dict[str, Any]




