"""Agent编排层，承接请求并决定本可需要调用哪些模型，Prompt或观察能力"""

from __future__ import annotations
from typing import Any
from course_runtime.course_logging import log_course_event, observe_chat
from fastapi import APIRouter, HTTPException
import httpx
from api.schemas import ChatRequest, ChatResponse
from config.settings import load_agent_capabilities

from models.llm_client import call_chat_model


class Lesson02Agent:
    """当前最小版本Agent"""

    def __init__(
        self,
        *,
        chat_http_client: httpx.Client | None = None,
        chat_api_key: str | None = None,
        chat_base_url: str | None = None,
        chat_model_name: str | None = None,
    ) -> None:
        """初始化第二课Agent，测试注入模型http客户端"""
        # 最小化xi会话状态，用来证明同一个session_id下的请求会被归到同一段对话。
        self._message_count_by_session: dict[str, int] = {}
        self._chat_http_client = chat_http_client
        self._chat_api_key = chat_api_key
        self._chat_base_url = chat_base_url
        self._chat_model_name = chat_model_name

    @observe_chat
    def chat(self, request: ChatRequest) -> ChatResponse:
        """处理最小聊天请求，证明/chat能承接用户消息和系统事实"""
        #  先更新会话技术，让session_state能展示当前会话的最小运行状态
        self._message_count_by_session[request.session_id] = (
            self._message_count_by_session.get(request.session_id, 0) + 1
        )
        message_count = self._message_count_by_session[request.session_id]
        log_course_event(
            "SESSION_MESSAGE_COUNTED",
            "会话消息计数完成",
            teaching=True,
            message_count=message_count,
        )
        #  当前版本只把用户的原话交给大模型，runtime_*先作为系统状态保留
        answer = call_chat_model(
            request.user_message,
            http_client=self._chat_http_client,
            api_key=self._chat_api_key,
            base_url=self._chat_base_url,
            model=self._chat_model_name,
        )
        log_course_event(
            "CHAT_MODEL_CALLED",
            "调用大模型完成",
            teaching=True,
            answer=answer,
        )
        session_state = {
            "agent_version": "lesson-02-chat-service",
            "message_count": message_count,
            "runtime_context": {
                "user_id": request.runtime_user_id,
                "nickname": request.runtime_nickname,
                "member_level": request.runtime_member_level,
                "risk_level": request.runtime_risk_level,
                "page_context": request.runtime_context or {},
            },
            "next_gap": "能聊天不代表可以接客服，真实业务很快会暴露第一版的客服缺口",
        }
        return ChatResponse(
            session_state=session_state,
            answer=answer,
            session_id=request.session_id,
        )
