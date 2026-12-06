"""第08课的请求、响应和RAG数据结构
这些Pydantic模型是模块之间的契约：API, Agent, RAG和成本观察都通过明确的结构传递数据，
而不是临时把dict一路传到底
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
    "unknown"
]

class ChatRequest(BaseModel):
    """调试后台发给Agent的一次聊天请求"""
    session_id: str = Field(..., description="当前对话会话id")
    runtime_user_id: str = Field(..., description="调试后台选择的可信用户ID")
    runtime_nickname: str | None = Field(default=None, description="调试后台选择的可信用户昵称")
    runtime_member_level: str | None = Field(default=None, description="调试后台选择的可信用户会员等级")
    runtime_risk_level: str | None = Field(default=None, description="调试后台选择的可信用户会员风险等级")
    user_message:str = Field(default="", description="用户输入的问题")
    reasoning_view: ReasoningView = Field(default="default", description="模型推理摘要视图")
    runtime_context: dict[str, Any] | None = None

class IntentResult(BaseModel):
    """raw intent recognize, give rag a lite search direction"""
    intent: Intent
    matched_keywords: list[str] = Field(default_factory=list)
    explanation: str

class SourceDocument(BaseModel):
    """知识库Markdown原文"""
    source_path: str
    title: str
    metadata: dict[str, Any]
    body: str

class KnowledgeSection(BaseModel):
    """从markdown文档中粗读出来的业务章节"""
    source_path: str
    document_title: str
    section_index: int
    section: str
    snippet_id: str  |None = None
    keywords: list[str] = Field(default_factory=list)
    effective_status: str = "active"
    text: str

class KnowledgeSnippet(BaseModel):
    """第08最小知识片段：chunk和引用来源都会在RAG链路里继续补齐"""
    snippet_id: str
    title: str
    topic: str
    keywords: list[str]
    effective_status: str = "active"
    text: str

class KnowledgeHit(BaseModel):
    """一次性检索命中的知识片段及其调试信息"""
    snippet: KnowledgeSnippet
    score: float = Field(ge=0, le=1)
    matched_keywords: list[str]

class CostSummary(BaseModel):
   prompt_tokens: int
   answer_tokens: int
   total_tokens: int
   estimated_input_cost_cny: float
   estimated_output_cost_cny: float
   estimated_total_cost_cny: float
   context_chars: int
   pricing_note: str    

class ChatResponse(BaseModel):
    session_id: str
    answer: str
    intent: Intent
    intent_result: IntentResult
    cost_summary: CostSummary
    reasoning_summary: list[str]
    session_state: dict[str, Any]