"""第 15 课稳定知识 RAG 回答模型适配器"""

from __future__ import annotations

from course_runtime.course_logging import log_model_input, log_model_output

from dataclasses import dataclass
import httpx
import os
from config.settings import CHAT_MODEL_TIMEOUT_SECONDS, api_key_is_missing, load_course_env

DEFAULT_CHAT_BASE_UTL = "https://api.siliconflow.cn/v1"
DEFAULT_CHAT_MODEL = "Qwen/Qwen3-Chat-8B"

MODEL_CONFIG_MISSING_ANSWER = (
    "统一运行配置缺失。当前版本已完成Hybrid RAG检索链路。"
    "但不能把配置缺失伪装成模型回答"
)

STABLE_RAG_MODEL_UNAVAILABLE_ANSWER = (
    "模型服务暂不可用，我先不编写没有模型的规则结论。你可以查看本轮的引用材料。"
    "当前版本不支持稳定知识 RAG 回答模型。"
)

@dataclass(frozen=True)
class ChatModelConfig:
    """课程统一模型配置，不把环境变量读取散落到调用逻辑里"""
    base_url: str
    model: str
    api_key: str
    
@dataclass(frozen=False)
class StableRagAnswerResult:
    """稳定知识RAg的模型回答结果，共调试后台展示真实来源"""
    answer: str
    used_model: bool
    model_name: str | None = None
    fallback_reason: str | None = None
    source: str = "stable_rag_chat_model"
    
    def model_dump(self) -> dict[str, object]:
        return {
            "used_model": self.used_model,
            "model_name": self.model_name,
            "fallback_reason": self.fallback_reason,
            "source": self.source,
        }
        
def load_chat_model_config() -> ChatModelConfig | None:
    """从环境变量加载课程统一模型配置。"""
    load_course_env()
    api_key = os.getenv("AGENT_OPENAI_API_KEY")
    if api_key_is_missing(api_key):
        return None
    assert api_key is not None
    return ChatModelConfig(
        base_url=os.getenv("AGENT_OPENAI_BASE_URL", DEFAULT_CHAT_BASE_UTL).strip("/"),
        model=os.getenv("AGENT_OPENAI_MODEL", DEFAULT_CHAT_MODEL),
        api_key=api_key
    )
    
def generate_stable_rag_answer(messages: list[dict[str, str]]) -> StableRagAnswerResult:
    """生成稳定知识RAg的模型回答。""" 
    config = load_chat_model_config()
    if config is None:
        return StableRagAnswerResult(
            answer = MODEL_CONFIG_MISSING_ANSWER,
            used_model = False,
            fallback_reason = "model_config_missing",
            source = "stable_rag_model_boundary",
        )
    log_model_input(model=config.model, messages=messages, prompt_source="__file__")
    print("-" * 70)
    print(f"【发送给大模型】POST {config.base_url}/chat/completions，model={config.model}")
    for message in messages:
        print(f"  [{message['role']}]")
        print(f"    {message['content']}")
    try:
        response = httpx.post(
            f"{config.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {config.api_key}", "Content-Type": "application/json"},
            json={"model": config.model, "messages": messages},
            timeout=CHAT_MODEL_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        payload = response.json()
        answer=str(payload["choices"][0]["message"]["content"]).strip()
        print(f"【模型返回】{answer}")
        log_model_output(model=config.model, content=answer)
        if not answer: 
            return StableRagAnswerResult(
                answer = STABLE_RAG_MODEL_UNAVAILABLE_ANSWER,
                used_model = False,
                fallback_reason = "model_unavailable",
                model_name = config.model,
                source = "stable_rag_model_boundary",
            )
        return StableRagAnswerResult(answer=answer, used_model=True, model_name=config.model)
    except (httpx.HTTPError, httpx.ConnectTimeout, httpx.ReadTimeout, IndexError, TypeError, httpx.WriteTimeout) as e:
        return StableRagAnswerResult(
            answer = STABLE_RAG_MODEL_UNAVAILABLE_ANSWER,
            used_model = False,
            fallback_reason = e.__class__.__name__,
            model_name = config.model,
            source = "stable_rag_model_boundary",
        )
