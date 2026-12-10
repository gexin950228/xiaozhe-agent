from __future__ import annotations
from ast import Call
from typing import Literal, Any, Callable

from fastapi import APIRouter
from agents.customer_service_agent import Lesson09Agent
from api.schemas import ChatRequest, ChatResponse
from config.settings import load_agent_capabilities

def create_router(agent_provider: Callable[[], Lesson09Agent]) -> APIRouter:
    """创建Lesson09课路由，并延迟取得当前的Agent实例"""
    router = APIRouter()
    
    @router.get("health")
    def health() -> dict[str, str]:
        """检查服务是否健康"""
        return {"status": "ok", "lesson": "09"}
    
    @router.get("/capabilities")
    def capabilities() -> dict[str, Any]:
        """获取Agent的能力"""
        return load_agent_capabilities()
    
    @router.post("/chat", response_model=ChatResponse)
    def chat(request: ChatRequest) -> ChatResponse:
        """把会话交给Agent编排层"""
        return agent_provider().chat(request)
    
    return router
    
    
    