"""FastAPI路由层，只负责HTTP接入和调用Agent,不承载业务判断"""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, HTTPException

from pydantic import BaseModel, Field
from api.schemas import ChatRequest, ChatResponse
from config.settings import load_agent_capabilities
def create_router(agent_provider: Any) -> APIRouter:
    """创建FastAPI路由层，并把当前请求转给Agent实例"""
    router = APIRouter()
    @router.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "lesson": "customer_service_agent"}
    
    @router.get("/capabilities")
    def capabilities() -> dict[str, Any]:
        return load_agent_capabilities()
    
    @router.post("/chat", response_model=ChatResponse)
    def chat(request: ChatRequest) -> ChatResponse:
        """处理用户消息，返回模型回复"""
        try:
            return agent_provider().chat(request)
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
    return router
