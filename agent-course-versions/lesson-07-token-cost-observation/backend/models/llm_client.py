"""模型客户端层"""
from __future__ import annotations
from course_runtime.course_logging import log_model_input, log_model_output

import os,json, httpx

from api.schemas import ChatModelResult
from config.settings import api_key_is_missing, load_course_env
from cost.observer import parse_model_usage

def call_chat_model(
    messages: list[dict[str, str]],
    *,
    http_client: httpx.Client | None = None,
    api_key: str | None= None,
    base_url: str | None= None,
    model: str | None= None,
    ) -> ChatModelResult:
    """调用聊天模型，供成本观察模块使用，并保留平台usage"""
    
    load_course_env()
    resolved_api_key = api_key or os.getenv("AGENT_OPENAI_API_KEY")
    if api_key_is_missing(resolved_api_key):
        raise ValueError("OpenAI API key is missing")
        return ChatModelResult(
            answer="统一运行配置未设置有效的AGENT_OPENAI_API_KEY。当前版本会用本地估算观察Prompt token趋势。",
        )
    resoled_base_url = (base_url or os.getenv("AGENT_OPENAI_API_BASE_URL", "https://api.siliconflow.cn/v1")).rstrip("/")
    resolved_model = model or os.getenv("AGENT_OPENAI_API_MODEL", "Qwen/Qwen3-8B")
    request_kwargs = {
        "headers": {"Authorization": f"Bearer {resolved_api_key}", "Content-Type": "application/json"},
        "json": {"model": resolved_model, "messages": messages},
    }
    log_model_input(model=resolved_model, messages=request_kwargs["json"]["messages"], prompt_source=__file__)
    if http_client is not None:
        response = http_client.post(f"{resoled_base_url}/chat/completions", **request_kwargs)
    else:
        response = httpx.post(f"{resoled_base_url}/chat/completions", **request_kwargs, timeout=30)
    response.raise_for_status()
    payload = response.json()
    log_model_output(model=resolved_model, content=payload["choices"][0]["message"]["content"])
    return ChatModelResult(
        answer=payload["choices"][0]["message"]["content"],
        usage=parse_model_usage(payload ),
    )