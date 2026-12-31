"""第 18 课：请求、响应与课程状态模型。把类型集中放在这里，是从单文件脚本迈向接口契约的第一步。"""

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
    "refund_status_query",
    "complaint",
    "unknown",
]

ToolStatus = Literal["success", "error", "skipped"]
KnowledgeTopic = Literal["promotion", "product", "after_sale", "shipping", "faq"]
RetrievalScene = Literal["promotion", "after_sale", "shipping", "product", "unknown"]
KnowledgeStatus = Literal["current", "expired", "reference"]

class ChatRequest(BaseModel):
    """ChatRequest 课程对象，承载本课逐步长出的 Agent 能力。"""
    session_id: str = Field(..., description="当前对话会话 ID")
    runtime_user_id: str = Field(..., description="调试后台当前选择的可信用户 ID")
    runtime_nickname: str | None = Field(default=None, description="调试后台当前选择的用户昵称")
    runtime_member_level: str | None = Field(default=None, description="调试后台当前选择的会员等级")
    runtime_risk_level: str | None = Field(default=None, description="调试后台当前选择的风险等级")
    user_message: str = Field(..., description="用户输入的问题")
    reasoning_view: ReasoningView = "default"
    debug: bool = True
    runtime_context: dict[str, Any] | None = None

class ToolSpec(BaseModel):
    """ToolSpec 课程对象，承载本课逐步长出的 Agent 能力。"""
    name: str
    description: str
    required: list[str]
    parameters_schema: dict[str, str]

class ToolAction(BaseModel):
    """调试后台观察架构：展示Langchain本轮选择的工具名、参数和选择原因。
    课程重点：这不是Langchain Tool Calling的必须业务类型，而是本课为了让学习者
    在调试后台看清Action / Observation过程额外整理出的公开视图
    """
    tool_name: str
    arguments: dict[str, Any]
    reason: str

class ToolObservation(BaseModel):
    """调试后台观察结构： 展示后端受控工具返回给LangChain的观察结果
    生产项目可以用于审计日志、Trace或LangSmith等方式记录同类信息
    本课把它放响应体，是为了验证工具到底差了什么
    """
    