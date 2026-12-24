"""第 17 课：小哲电商后端只读客户端。实时订单、物流和商品事实必须从业务系统读取。"""

from __future__ import annotations
import os
from typing import Any
import httpx
from config.settings import DEFAULT_ECOMMERCE_BASE_URL

def ecommerce_base_url() -> str:
    """返回小哲电商后端的默认基础 URL。"""
    return os.getenv("EMCOMMERCE_BASE_URL", os.getenv("AGENT_ECOMMERCE_BASE_URL", DEFAULT_ECOMMERCE_BASE_URL)).rstrip("/")

def delegated_service_headers(current_user_id: str | None) -> dict[str, str]:
    """课程 Agent 只用可信 Runtime Context 用户构造服务身份头。"""
    user_id = str(current_user_id or "").strip()
    token = os.getenv(
        "AGENT_ECOMMERCE_SERVICE_TOKEN",
        os.getenv("AGENT_SERVICE_AUTH_TOKEN", "course-debug-agent-service"),
    ).strip()
    if not user_id or not token:
        return {}
    return {"X-Agent-Service-Token": token, "X-Agent-User-ID": user_id}


