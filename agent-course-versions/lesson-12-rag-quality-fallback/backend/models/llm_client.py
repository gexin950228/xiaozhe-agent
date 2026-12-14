"""第12课聊天模型调用封装"""

from __future__ import annotations
from course_runtime.course_logging import log_model_input, log_model_output

import os
import httpx
from config.settings import api_key_is_missing, load_course_env

def call_chat_model(
    messages: list[dict[str, str]],
    *,
    http_client: httpx.Client | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None

) -> str:
    """调用聊天模型，缺少key时返回课程可读提示"""
    load_course_env()
    resolved_api_key = api_key or os.getenv("AGENT_OPENAI_API_KEY")
    if api_key_is_missing(resolved_api_key):
        return "缺少OpenAI API Key，无法调用模型"
    resolved_base_url = base_url or os.getenv("AGENT_OPENAI_BASE_URL")
    resolved_model = model or os.getenv("AGENT_OPENAI_MODEL")
    request_kwargs =  {
        "headers": {"Authorization": f"Bearer {resolved_api_key}", "Content-Type": "application/json"},
        "json": {"model": resolved_model, "messages": messages}
    }
    log_model_input(model=resolved_model, messages=request_kwargs["json"], prompt_source="__file__")
    if http_client is None:
        response = httpx.post(f"{resolved_base_url}/chat/completions", **request_kwargs, timeout=30)
    else:
        response = http_client.post(f"{resolved_base_url}/chat/completions", **request_kwargs, timeout=30)
    payload = response.json()
    answer = payload["choices"][0]["message"]["content"]
    log_model_output(model=resolved_model, content=answer)
    return answer