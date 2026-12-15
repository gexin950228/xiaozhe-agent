"""第10课的数据结构。
这一课新增`Vector`用于表示一个指示chunk机器embedding
"""

from __future__ import annotations
from typing import Any, Literal
from pydantic import BaseModel, Field

Reasoning_view = Literal["default", "off", "summary", "teaching"]
Intent = Literal[
    "general_chat",
    "promotion_consult",
    "product_consult",
    "order_query",
    "refund_request",
    "complaint",
    "unknown",
]

class ChatRequest(BaseModel):
    """聊天请求"""
    session_id: str = Field(...,description="会话ID")
    runtime_user_id: str = Field(...,description="调试后台当前选择的可信用户ID")
    runtime_nickname: str | None = Field(default=None, description="调试后台当前选择的可信用户昵称")
    user_message: str = Field(...,description="用户原始问题")
    runtime_member_level: str | None = Field(default=None, description="调试后台当前选择的可信用户会员等级")
    runtime_risk_level: str | None = Field(default=None, description="调试后台当前选择的可信用户风险等级")
    reasoning_view: Reasoning_view = "default"
    debug: bool = True
    runtime_context: dict[str, Any] | None = None

class IntentResult(BaseModel):
    """粗意图识别，用于调试和Prompt说明"""
    intent: Intent
    matched_keywords: list[str] = Field(default_factory=list)
    explanation: str

class SourceDocument(BaseModel):
    """知识库中的一篇Markdown源文档"""
    source_path: str
    title: str
    metadata: dict[str, Any]
    body: str

class KnowledgeSection(BaseModel):
    """按MArkdown标题解析出来的业务章节"""
    source_path: str
    document_title: str
    section_index: int
    section: str
    chunk_id: str | None = None
    keywords: list[str] = Field(default_factory=list)
    effective_status: str = "active"
    text: str
    metadata: dict[str, Any]

class KnowledgeChunk(BaseModel):
    """用于embedding和向量召回的知识片段"""
    chunk_id: str
    title: str
    source_path: str
    section: str
    keywords: list[str]
    effective_status: str = "active"
    text: str

class VectorRecord(BaseModel):
    """向量库中的一条记录：知识库偏对增加对应的embedding"""
    chunk: KnowledgeChunk
    embedding: list[float]

class KnowledgeHit(BaseModel):
    """向量检索命中的知识片段和相似分数"""
    chunk: KnowledgeChunk
    score: float = Field(...,ge=0,le=1)
    
class CostSummary(BaseModel):
    """一次回答的成本趋势摘要。"""

    prompt_tokens: int
    answer_tokens: int
    total_tokens: int
    estimated_input_cost_cny: float
    estimated_output_cost_cny: float
    estimated_total_cost_cny: float
    context_chars: int
    pricing_note: str

class Citation(BaseModel):
    """调试后台、评测和排错使用的引用依据"""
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
    intent_result: IntentResult
    cost_summary: CostSummary
    citations: list[Citation]
    reasoning_summary: list[str]
    session_state: dict[str, Any]

class QueryRewrite(BaseModel): 
    """检索改写结果，保留原话和改写后的查询"""
    origin_query: str
    rewritten_query: str
    applied: bool
    added_terms: list[str]
    reason: str