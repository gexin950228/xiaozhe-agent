"""Pydantic 请求响应模型。早期课程从这里建立文档的API契约"""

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
    session_id: str = Field(...,description="当前会话会话ID")
    runtime_user_id: str = Field(..., description="调试后台选择的可信用户ID")
    runtime_nickname: str | None = Field(default=None, description="调试后台选择的可信用户昵称")
    runtime_member_level: str | None = Field(default=None, description="调试后台选择的可信用户会员等级")    
    runtime_risk_level: str | None = Field(default=None, description="调试后台选择的可信用户会员风险等级")
    user_message:str = Field(default="", description="用户输入的问题")
    reasoning_view: ReasoningView = Field(default="default", description="模型推理摘要视图")
    runtime_context: dict[str, Any] | None = None
    
class IntentResult(BaseModel):
    intent: Intent = Field(..., description="模型识别的意图")
    matched_keywords: list[str] = Field(default_factory=list)
    explanation: str | None = Field(default=None, description="模型对意图的解释")
    
class PromptFragment(BaseModel):
    fragment_id: str
    title: str
    priority: int
    enabled: bool = True
    applies_to: list[str]
    tags: list[str] = Field(default_factory=list)
    content: str

class CostSummary(BaseModel):
    # 第七课新增的token观察结果
    prompt_tokens: int
    answer_tokens: int
    total_tokens: int
    token_source: Literal["model_usage", "local_estimate"] 
    usage_details: dict[str, Any] = Field(default_factory=dict, description="模型token使用详情")
    estimated_input_cost_cny: float
    estimated_output_cost_cny: float
    estimated_total_cost_cny: float
    context_chars: int
    pricing_note: str 
    
class TokenUsage(BaseModel):
    """模型平台返回的usage标准化结果。"""
    prompt_tokens: int
    answer_tokens: int
    total_tokens: int
    details: dict[str, Any] = Field(default_factory=dict, description="模型token使用详情")
    
class ChatModelResult(BaseModel):
    answer: str
    usage: TokenUsage | None = None
    
class ChatResponse(BaseModel):
    session_id: str
    answer: str
    intent: Intent
    intent_result: IntentResult | None = None
    cost_summary:  CostSummary | None = None
    reasoning_summary: list[str]
    session_state: dict[str, Any]