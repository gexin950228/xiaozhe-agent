"""Pydantic请求响应模型。早起课程"这这里建立稳定的API契约"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    """调试"后台发送给/chat的最小请求格式。"""
    session_id: str = Field(description="当前会话会话ID")
    runtime_user_id: str = Field(..., description="调试后台选择的可信用户ID")
    runtime_nickname: str | None = Field(default=None, description="调试后台当前选择的用户昵称")
    runtime_member_level: str | None = Field(default=None, description="调试后台当前选择的用户会员等级")
    runtime_risk_level: str | None = Field(default=None, description="调试后台当前选择的用户风险等级")
    # user_message才是真正交给模型的用户输入，不需和runtime_*分开放
    user_message: str = Field(..., description="用户输入的消息")
    runtime_context: dict[str, Any] | None = None
    
class ChatResponse(BaseModel):
    """调试"后台返回给/chat的最小响应格式。"""
    session_id: str
    answer: str
    session_state: dict[str, Any]
    
