"""第04课：基于结构化意图的真实模型回答层"""

from __future__ import annotations

from sympy import content

from course_runtime.course_logging import log_model_input, log_model_output

import json,os
from typing import Any

import httpx
from pydantic import BaseModel, Field

from config.settings import api_key_is_missing, load_course_env

class GroundAnswerResult(BaseModel):
    """记录最终回答是否由真实模型生成"""
    
    answer: str
    user_model: bool = False
    model_name: str | None = None
    fallback_reason: str | None = None
    
def compose_ground_answer(*, user_message: str, deterministic_answer: str, intent_result: Any) -> GroundAnswerResult:
    """让模型基于结构化意图生成可知客服回复；失败时回退到课程边界话术"""
    load_course_env()
    if os.getenv("AGENT_COURSE_DISABLE_LLM") == "1":
        return GroundAnswerResult(answer=deterministic_answer, fallback_reason="test_model_disabled")
    api_key = os.getenv("AGENT_COURSE_API_KEY")
    if api_key_is_missing(api_key):
        return GroundAnswerResult(answer=deterministic_answer, fallback_reason="api_key_missing")
    base_url = os.getenv("AGENT_COURSE_API_BASE", "https://api.siliconflow.cn/v1/").rstrip("/")
    model = os.getenv("AGENT_COURSE_MODEL", "QWEN/Qwen3-8B")
    payload = {
        "user_message": user_message,
        "intent_result": intent_result.model_dump() if hasattr(intent_result, "model_dump") else intent_result,
        "fallback_answer": deterministic_answer,
        "lesson_boundary": "当前只完成粗意图识别，不能承诺订单、规则、退款、赔偿或人工流转结果"
    }
    messages = [
        {
            "role": "system",
            "content": (
                "你是小哲电商的客服Agent。智能根据结构化intent_result和课程边界回复;"
                "不得编造订单，物流，活动规则，退款资格或人工流转结果"
            ),
        },
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
    ]
    log_model_input(model=model, messages=messages, prompt_source=__file__)
    try:
        response = httpx.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": messages,
                "temperature": 0.2,
                },
            timeout=30,
        )
        response.raise_for_status()
        answer = response.json()["choices"][0]["message"]["content"].strip()
        log_model_output(model=model, content=answer)
        if not answer:
            return GroundAnswerResult(answer=deterministic_answer, fallback_reason="model_return_empty", model_name=model)
        return GroundAnswerResult(answer=answer, user_model=True, model_name=model)
    except (httpx.HTTPError, httpx.ConnectTimeout, httpx.ReadTimeout, httpx.WriteTimeout) as exc:
        return GroundAnswerResult(answer=deterministic_answer, fallback_reason="model_call_failed")
