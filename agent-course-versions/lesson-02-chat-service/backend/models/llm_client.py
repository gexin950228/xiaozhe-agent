"""模型客户端层，封装OpenAI-compabilities聊天模型的调用与错误边界"""

from __future__ import annotations
from course_runtime.course_logging import log_model_input, log_model_output

import os, httpx
from config.settings import api_key_is_missing, load_course_env

def call_chat_model(
    user_message: str,
    *,
    http_client: httpx.Client | None = None,
    base_url: str | None = None,
    api_key: str | None = None,
    model: str | None = None,
    ) -> str :
    """调用OpenAI-compabilities聊天模型，返回模型回复"""
    load_course_env()
    resolved_api_key = api_key if api_key is not None else os.getenv("AGENT_OPENAI_API_KEY")
    # 配置问题必须明确报错，不能伪装成客服业务回答。
    if api_key_is_missing(resolved_api_key):
        raise RuntimeError(
            "缺少有效的AGENT_OPENAI_API_KEY，请在agent-course-versions/course.env中配置。"
        )
    resolved_base_url = (base_url or os.getenv("AGENT_OPENAI_BASE_URL", "https://api.siliconflow.cn/v1")).rstrip("/")
    resolved_model = model or os.getenv("AGENT_OPENAI_MODEL", "Qwen/Qwen3-8B")
    requests_kwargs = {
        "headers": {"Authorization": f"Bearer {resolved_api_key}", "Content-Type": "application/json"},
        "json": {
            "model": resolved_model,
            "messages": [
                {
                    "role": "system",
                    "content": "你是小哲电商的客服Agent。当前版本只负责普通聊天，不负责订单相关操作，不能承诺任何优惠、退款和售后处理结果。",
                },
                {"role": "user", "content": user_message},
            ],
        },
        "timeout": 30,
    }
    log_model_input(model=resolved_model, messages=requests_kwargs["json"]["messages"], prompt_source=__file__)
    try:
        if http_client is not None:
            response = http_client.post(f"{resolved_base_url}/chat/completions", **requests_kwargs)
        else:
            response = httpx.post(f"{resolved_base_url}/chat/completions", **requests_kwargs)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise RuntimeError("大模型调用失败，请检查模型配置和网络连接。") from exc
    try:
        content = response.json()["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("大模型响应缺少有效的choices.message.content。") from exc
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("大模型返回了空消息。")
    log_model_output(model=resolved_model, content=content)
    return content
