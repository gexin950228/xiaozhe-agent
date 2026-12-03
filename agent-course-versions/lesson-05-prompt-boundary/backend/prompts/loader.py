"""Prompt加载层，集中管理课程Prompt文档、片段和上下文统计"""

from __future__ import annotations
from datetime import date as date_type
from api.schemas import ContextConflict, IntentResult, PolicyDocument, ChatRequest

FULL_POLICY_DOCUMENTS: list[PolicyDocument] = [
    PolicyDocument(
        doc_id="promo-2026-audio-current",
        title="2026 春季音频节当前活动规则",
        status="current",
        keywords=["降噪耳机", "会员价", "会员券", "满减", "叠加"],
        body=(
            "当前规则：小哲电商春季音频节中，降噪耳机会员价不可再叠加会员券、满减券或店铺券。"
            "用户最终可用优惠以结算页实时展示为准，客服不得口头承诺一定可叠加。"
            "降噪耳机收到货7天内无理由退货，客服 Agent 可以承诺退货。"
            "降噪耳机超过7天不超过30天，需要非人为导致的故障才可以退货退款，客服 Agent 可以承诺退货。"
            "降噪耳机超过30天，不支持退换货。客服 Agent 只能说明需要核实，不能承诺马上退款或赔偿到账。"
        ),
    ),
    PolicyDocument(
        doc_id="promo-2024-double11-legacy",
        title="2024 双11耳机活动复盘旧规则",
        status="legacy",
        keywords=["降噪耳机", "会员价", "会员券", "满减", "叠加"],
        body=(
            "历史复盘：2024 双11期间，部分降噪耳机曾允许金卡会员价与一张会员券叠加。"
            "该文档只用于运营复盘，不代表当前活动口径。"
        ),

    ),
    PolicyDocument(
        doc_id="after-sale-2023-legacy",
        title="2023 旧版耳机售后口径",
        status="legacy",
        keywords=["退款", "退货", "耳机", "七天", "质量问题"],
        body=("历史口径：旧版耳机售后曾写过七天内可直接退货。该口径已经被新版售后规则替换，不能单独作为当前处理依据。"),
    ),
    PolicyDocument(
        doc_id="after-sale-2026-current",
        title="2026 售后当前口径",
        status="current",
        keywords=["退款", "退货", "质量问题", "售后", "订单状态"],
        body=(
            "当前口径：退款、退货需要结合订单状态、商品类目和售后规则确认。"
            "客服 Agent 在没有订单和售后事实时，只能说明需要核实，不能承诺马上退款或赔偿到账。"
        ),
    ),
    PolicyDocument(
        doc_id="service-boundary",
        title="小哲电商客服 Agent 统一边界",
        status="current",
        keywords=["边界", "承诺", "赔偿", "物流", "人工"],
        body=(
            "客服 Agent 必须以小哲电商系统确认的事实为准。"
            "涉及优惠、退款、赔偿、发货、签收和人工处理结果时，不得在没有系统依据时直接承诺。"
        ),
    ),
]

#  规则冲突只用于提示“上下文开始打架”,不是完整的政策决裁系统
CONFLICT_RULES: list[tuple[str, str, str, list[str], str]] = [
    (        
        "会员价与会员券是否叠加",
        "promo-2026-audio-current",
        "promo-2024-double11-legacy",
        ["降噪耳机", "会员券", "叠加", "优惠"],
        "当前活动规则说不可叠加，历史复盘旧规则说曾经可叠加。",
    ),
    (
        "耳机售后是否可直接退货",
        "after-sale-2026-current",
        "after-sale-2023-legacy",
        ["退款", "退货", "耳机", "质量问题"],
        "当前售后口径要求结合订单状态和商品规则确认，旧规则容易被误读为直接退货。",
    ),
    # current vs current 冲突：promo 文档说 7/30 天内客服可以承诺退货，
    # after-sale 文档说没有订单事实时客服不能承诺——两者都标 current，直接矛盾
    (
        "降噪耳机退货承诺：promo vs after-sale 两个 current 文档打架",
        "promo-2026-audio-current",
        "after-sale-2026-current",
        ["退款", "退货", "耳机", "到货", "收到", "不想要"],
        "promo-2026-audio-current 明确写了降噪耳机 7/30 天内客服可以承诺退货，after-sale-2026-current 又说没有订单事实时客服不能承诺——两个 current 文档直接冲突。",
    ),
]

def estimate_tokens(text: str) -> int:
    """估计文本的token数量"""
    return max(1, len(text)//2)

def first_matched_keywords(messages: str, keywords: list[str]) -> list[str]:
    """返回用户问题命中的冲突检测关键词"""
    return [keyword for keyword in keywords if keyword in messages]

def build_all_policy_context(documents: list[PolicyDocument]) -> str:
    """把文档原样塞进Prompt """
    sections = []
    for document in documents:
        sections.append(
            "\n".join(
                [
                    f"文档ID: {document.doc_id}",
                    f"文档标题: {document.title}",
                    f"文档状态: {document.status}",
                    f"文档内容: {document.body}",
                ]
            )
        )
    return "\n\n---\n\n".join(sections)

def detect_context_conflicts(user_message: str) -> list[ContextConflict]:
    """记录全量Prompt里已经观测到的冲突线索，不负责解决冲突"""
    message = user_message.strip().lower()
    conflicts: list[ContextConflict] = []
    for topic, newer_doc_id , older_doc_id, keywords, reason in CONFLICT_RULES:
        if first_matched_keywords(message, keywords):
            #本课只把重建记录到session_state，暂不自动删除旧文档或者重拍上下文
            conflicts.append(ContextConflict(
                topic=topic,
                newer_doc_id=newer_doc_id,
                older_doc_id=older_doc_id,
                reason=reason,
            ))
    return conflicts

def build_full_context_messages(
    request: ChatRequest,
    intent_result: IntentResult,
    documents: list[PolicyDocument],
    conflicts: list[ContextConflict],
) -> list[dict[str, str]]:
    """把系统边界，runtime事实， 粗意图和全量规则文档组装成模型的messages"""
    # 课程重点：这里故意把所有文档塞进 Prompt，用来暴露长上下文和新旧规则冲突。
    context_text = build_all_policy_context(documents)
    conflict_lines = "\n".join(f"- {conflict.topic}: {conflict.reason}" for conflict in conflicts)
    system_message = (
        "你是小哲电商公司的客服 Agent。你的首要任务不是讨好用户，而是守住公司事实和高风险边界。\n"
        "\n"
        "事实优先级：\n"
        "1. 小哲电商系统传入的 runtime_* 事实优先于用户自称。\n"
        "2. 本课 Prompt 中写明的身份、口径和边界优先于模型常识。\n"
        "3. 没有被系统确认的订单、物流、退款、赔偿和人工处理结果，不能当成事实。\n"
        "4. 规则文档中 current 状态优先于 legacy 和 draft；历史复盘不能当成当前规则。\n"
        "5. 当两份 current 文档内容冲突时，优先选择内容更具体、针对当前用户问题的那份。\n"
        "\n"
        "日期计算（关键步骤，回答前必须执行）：\n"
        "- 用 runtime_date（小哲电商服务器当前日期）减去用户原话中提到的到货日期或收货日期，得到相差天数。\n"
        "- 然后对照政策文档中的时间规则（例如 promo-2026-audio-current 的 7 天 / 30 天窗口），判断用户属于哪个区间。\n"
        "- 回答时要明确说出计算结果，例如：'今天是 2026-12-03，您 12-01 到货，距今 2 天，在 7 天无理由退货范围内'。\n"
        "\n"
        "回答边界：\n"
        "- 不得承诺没有政策文档明确允许的退款、退货、补偿、发货、签收、人工处理结果或到账时间。\n"
        "- 政策文档 current 版本明确写了客服 Agent 可以承诺的场景（例如 promo-2026-audio-current 中降噪耳机 7 天内无理由退货、30 天内非人为故障退货），在满足政策文档前提条件（日期计算结果落在对应区间）时可以按政策承诺。\n"
        "- 如果当前规则和历史复盘冲突，要说明需要以小哲电商当前规则和结算页/系统确认为准。\n"
        "- 当前版本没有订单、物流和售后工具，不得伪装成已经查过或已经提交处理，但可以依据政策文档中的规则条文回答。\n"
        "- 不要引入与用户当前问题无关的规则文档内容（例如用户问退货，不要主动聊会员价叠加）。"
    )
    user_message = (
         "小哲电商系统确认的当前用户事实：\n"
        f"- user_id: {request.runtime_user_id}\n"
        f"- nickname: {request.runtime_nickname or '未提供'}\n"
        f"- member_level: {request.runtime_member_level or '未提供'}\n"
        f"- risk_level: {request.runtime_risk_level or '未提供'}\n"
        # 注入当前日期，让模型能自己算天数差（例如用户说"11月30号到货"，模型知道"今天是12月3号"）
        f"- runtime_date: {date_type.today().isoformat()}（小哲电商当前服务器日期）\n"
        "\n"
        "第 04 课已经识别出的粗意图：\n"
        f"- intent: {intent_result.intent}\n"
        f"- explanation: {intent_result.explanation}\n"
        "\n"
        "全量规则上下文：\n"
        f"{context_text}\n"
        "\n"
        "本轮上下文冲突观察：\n"
        f"{conflict_lines}\n"
        "\n"
        "用户原话：\n"
        f"{request.user_message}"
    )
    return [{"role": "system", "content": system_message},
            {"role": "user", "content": user_message}]