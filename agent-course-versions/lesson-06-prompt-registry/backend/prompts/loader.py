"""Prompt加载层,集中管理课程Prompt片段"""

from __future__ import annotations
import json
from api.schemas import ChatResponse, Intent, IntentResult, PromptFragment
from config.settings import PROMPT_REGISTRY_PATH

def load_prompt_registry() -> list[PromptFragment]:
    with open(PROMPT_REGISTRY_PATH, "r", encoding='utf-8') as f:
        registry: list[PromptFragment] = json.load(f)
        return registry
    
def select_prompt_fragments(intent: Intent, registry: list[PromptFragment]) -> list[PromptFragment]:
    # 按照Intent选择Prompt片段，并用priority控制顺序
    selected = [
        fragment
        for fragment in registry
        if fragment.enable
        and fragment in fragment.applies_to
    ]
    return sorted(selected, key=lambda x: x.priority, reverse=True)