"""聊天模型调用封装
Agent编排层只关心把"messages"发送给模型并拿到文本回答，不直接散落http细节
"""

from __future__ import annotations
from pydoc import resolve

from course_runtime.course_logging import log_model_input, log_model_output
import os, httpx
from config.settings import api_key_is_missing, load_course_env

def call_chat_model(
    messages: list[dict[str, str]],
    *,
    http_client: httpx.Client | None = None,
    chat_model_name: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    
    ) -> str:
    # 调用模型，缺少key时返回
    load_course_env()
    resolve_api_key = api_key or os.getenv("AGENT_OPENAI_API_KEY")
    if api_key_is_missing(resolve_api_key):
        return "未配置有效的AGENT_OPENAI_API_KEY"
    resolved_url = (base_url or os.getenv("AGENT_OPENAI_BASE_URL", "https://api.siliconflow.cn/v1")).rstrip("/")
    resolved_model = (chat_model_name or os.getenv("AGENT_OPENAI_MODEL", "Qwen/Qwen3-8B"))
    request_kwargs = {
        "headers": {"Authorization": f"Bearer {resolve_api_key}", "Content-Type": "application/json"},
        "json": {"model": resolved_model, "messages": messages}
    }
    log_model_input(model=resolved_model, messages=request_kwargs["json"]["messages"], prompt_source=__file__)
    if http_client is not None:
        response = http_client.post(f"{resolved_url}/chat/completions", **request_kwargs)
    else:
        response = httpx.post(f"{resolved_url}/chat/completions", **request_kwargs, timeout=30)
    response.raise_for_status()
    payload = response.json()
    log_model_output(model=resolved_model, content=payload["choices"][0]["message"]["content"])
    return payload["choices"][0]["message"]["content"]