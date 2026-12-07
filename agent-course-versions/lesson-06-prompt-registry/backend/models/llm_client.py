"""模型客户端层，封装OPENAI-compatible 聊天模型调用和错误边界"""

from __future__ import annotations

from course_runtime.course_logging import log_model_input, log_model_output

import os, httpx
from config.settings import load_course_env, api_key_is_missing

def call_chat_model(
        messages: list[dict[str, str]],
        *,
        http_client: httpx.Client | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
) -> str:
    load_course_env()
    resolved_api_key = api_key or os.getenv("OPENAI_API_KEY")
    resolved_base_url = base_url or os.getenv("OPENAI_API_BASE")
    resolved_model = model or os.getenv("OPENAI_API_MODEL")
    if api_key_is_missing(resolved_api_key):
        raise ValueError("OPENAI_API_KEY is not set")
    if not resolved_base_url:
        raise ValueError("OPENAI_API_BASE is not set")
    if not resolved_model:
        raise ValueError("OPENAI_API_MODEL is not set")
    
    request_kwargs= {
        "headers": {"Authorization": f"Bearer {resolved_api_key}", "Content-Type": "application/json"},
        "json": {"model": resolved_model, "messages": messages},
    }
    log_model_input(model=resolved_model, messages=request_kwargs["json"]["messages"], prompt_source=__file__)
    if not http_client:
            response = http_client.post(f"{resolved_base_url}/v1/chat/completions", **request_kwargs)
    else:
         response = httpx.post(f"{resolved_base_url}/chat/completions", **request_kwargs, timeout=30)
    response.raise_for_status()
    payload = response.json()
    log_model_output(model=resolved_model,content=payload["choices"][0]["message"]["content"])
    return payload["choices"][0]["message"]["content"]
