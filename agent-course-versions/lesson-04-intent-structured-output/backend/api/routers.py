"""FastAPI路由层，只负责HTTP接入和调用Ahent，不成在业务判断"""

from __future__ import annotations
from typing import Any

from fastapi import APIRouter
from api.schemas import ChatRequest, ChatResponse
from config.settings import load_agent_capabilities

router = APIRouter()
def create_router(agent_provider: Any) -> APIRouter:
    """创建04课路由，让结构化意图停留在Agent编排层"""

    router = APIRouter()
    @router.get("/health")
    def health() -> dict[str, str]:
        """返回健康状态"""
        return {"status": "healthy", "lesson": "04"}

    @router.get("/capabilities")
    def capabilities(request: ChatRequest) -> dict[str, Any]:
        """返回能力声明"""
        return load_agent_capabilities()

    @router.post("/chat", response_model=ChatResponse)
    def chat(request: ChatRequest) -> ChatResponse:
        """处理聊天请求"""
        return agent_provider().chat(request)
    return router