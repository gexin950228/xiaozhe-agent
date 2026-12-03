"""Fastapi 路由层，负责http接入与调用Agent，不负责承载业务"""

from __future__ import annotations
from typing import Any
from fastapi import APIRouter
from api.schemas import ChatRequest, ChatResponse

from config.settings import load_agent_capabilities

def create_router(agent_provider: Any) -> APIRouter:
    router = APIRouter()
    @router.get("/health")
    def health() -> dict[str, str]:
        return {"status": "healthy", "lesson": "05-prompt-boundary"}

    @router.get("/capabilities")
    def capabilities() -> dict[str, Any]:
        return load_agent_capabilities()

    @router.post("/chat", response_model=ChatResponse)
    def chat(request: ChatRequest) -> ChatResponse:
        return agent_provider(request).chat(request)
    return router
