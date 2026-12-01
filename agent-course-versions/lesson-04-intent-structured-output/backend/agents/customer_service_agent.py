"""Agent编排层，承接请求并决定本课要调用哪些模型、Prompt或观察能力"""

from __future__ import annotations
from typing import Any
from course_runtime.course_logging import log_course_event, observe_chat

import re
import httpx
from api.schemas import ChatRequest, ChatResponse, Intent, IntentOutput
from models.answer_client import compose_grouped_answer
from models.classifier_client import classify_indent_with_model

def first_matched_keywords(message: str, keywords: list[str]) -> list[str]:
    """返回名字的关键词，方便调试后台解释这一版分拣器为什么这么判断"""
    return [keyword for keyword in keywords if keyword in message]

INTENT_RULES: list[tuple[Intent, list[str], str]] = [
    ("complaint", ["举报", "投诉", "赔偿", "曝光", "315", "别踢皮球"], "用户表达了投诉、赔偿或强烈不满，配置高置信标记为投诉类消息"),
    ("refund_request", ["退款", "退货", "取消订单", "坏了", "无法开机", "质量问题"], "用户在咨询退款、退货或质量问题，规则高置信标记为售后退款类消息"),
    ("order_query", ["优惠", "活动", "会员价", "券", "满减", "折扣"], "用户在咨询优惠、活动、会员价、券、满减或折扣，规则高置信标记为商品咨询类消息")
    ("product_consult", ["耳机", "充电器", "音响", "推荐", "哪个好"], "用户在询问商品或推荐，规则高置信标记为商品咨询类消息")
    ("general_chat", ["你好", "您好", "在吗", "谢谢"], "用户在咨询一般问题，规则高置信标记为普通聊天消息")
]
# 实体词只说明用户谈到了什么，不足以单独证明用户要走哪条业务路径
CONTRXT_KEYWORDS: dict[Intent , set[str]] = {
    "order_query": {"订单"},
    "product_consult": {"耳机", "充电器", "音响"},
}

NEGATTION_PREFIX_PATTERN = re.compile(
    r"(?:直接|马上|立刻|赶紧|帮我|给我|我要|我想|申请|办理|能否|能不能|可以|是否|还能)"
    r"[^，。！？]{0,8}(?:退款|退货|取消订单|退钱)|(?:退款|退货|取消订单|退钱)(?:吗|么|吧|！|。|$)"
)