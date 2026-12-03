"""模型客户端层，封装OpenAI_compatible模型的调用和错误边界"""

from __future__ import annotations
from course_runtime.course_logging import log_model_input, log_model_output

import os, httpx

from config.settings import api_key_is_missing, load_course_env

def call_chat_model(
        messages: list[dict[str]],
        *,
        http_client: httpx.Client | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
) -> str:
    """调用OpenAI_compatible模型，返回模型回复"""
    load_course_env()
    resolved_api_key = api_key or os.getenv("AGENT_OPENAI_API_KEY")
    if api_key_is_missing(resolved_api_key):
        return "停止运行配置未设置有效的AGENT_OPENAI_API_KEY环境变量。当前版本已构造Prompt边界和全量规则上下文，但还不能调用真实模型生成回复。"
    resolved_base_url = (base_url or os.getenv("AGENT_OPENAI_API_BASE", "https://api.siliconflow.cn/v1")).rstrip("/")
    resolved_model = model or os.getenv("AGENT_OPENAI_API_MODEL", "QWEN/Qwen3-8B")
    request_kwargs = {
        "headers": {"Authorization": f"Bearer {resolved_api_key}", "Content-Type": "application/json"},
        "json": {"model": resolved_model, "messages": messages},
    }
    log_model_input(model=resolved_model, messages=request_kwargs["json"]["messages"], prompt_source=__file__)
    if http_client is None:
        response = httpx.post(f"{resolved_base_url}/chat/completions", **request_kwargs, timeout=30)
    else:
        response = http_client.post(f"{resolved_base_url}/chat/completions", **request_kwargs, timeout=30)
    response.raise_for_status()
    payload = response.json()
    log_model_output(model=resolved_model, content=payload["choices"][0]["message"]["content"])
    return payload["choices"][0]["message"]["content"]