"""Prompt加载层,集中管理课程Prompt片段"""

from __future__ import annotations
import json
from api.schemas import ChatResponse, ChatRequest, Intent, IntentResult, PromptFragment
from config.settings import PROMPT_REGISTRY_PATH

def load_prompt_registry() -> list[PromptFragment]:
    """从`prompt_registry.json`加载本课可用的Prompt片段"""
    # 课程重点：Prompt片段为数据文件，规则改动不在散落在主流程代码里
    with open(PROMPT_REGISTRY_PATH, "r", encoding='utf-8') as f:
        registry: list[PromptFragment] = json.load(f)
        return [PromptFragment.model_validate(item) for item in json.load(f)]

def select_prompt_fragments(intent: Intent, registry: list[PromptFragment]) -> list[PromptFragment]:
    """按照Intent选择Prompt片段，并用priority控制顺序"""
    selected = [
        fragment
        for fragment in registry
        if fragment.enable and ("all" in fragment.applies_to or intent in fragment.applies_to)
    ]
    return sorted(selected, key=lambda fragment: fragment.priority, reverse=True)

def render_prompt_template(
        request: ChatRequest,
        intent_result: IntentResult,
        fragments: list[PromptFragment],
) -> list[dict[str, str]]:
    """渲染Prompt片段模板"""
    fragment_text = "\n\n".join(
        f"[{fragment.fragment_id} | priority={fragment.priority}] \n {fragment.content}" for fragment in fragments
    )
    system_message= (
        "你是小哲电商的客服Agent。当期版本使用Prompt Template和Prompt Registry管理规则片段。\n"
        "请严格按照下列片段顺序回答；高优先级片段覆盖低优先级片段。\n\n"
        f"{fragment_text}"
    )
    user_message = (
        "小哲电商系统确认的当前用户事实：\n"
        f"- user_id: {request.runtime_user_id}\n"
        f"- member_level: {request.runtime_member_level or '未提供'}\n"
        f"- risk_level: {request.runtime_risk_level or '未提供'}\n"
        "\n"
        f"粗意图：{intent_result.intent}\n"
        f"粗意图说明：{intent_result.explanation}\n"
        "\n"
        "用户原话：\n"
        f"{request.user_message}"
    )
    return [{"role": "system", "content": system_message}, {"role": "user", "content": user_message}]