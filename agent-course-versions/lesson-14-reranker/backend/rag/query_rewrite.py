"""第 13 课查询改写逻辑。
用户原话用于对话和审计，改写后的 rewritten_query 只用于检索。
"""

from __future__ import annotations

from api.schemas import ChatRequest, Intent, QueryRewrite 
from config.settings import NORMALIZATION_RULES

def normalize_query(query: str) -> str:
    #  把用户口语归一到知识库常见的检索词
    normalized= text.lower()
    for source, target, _reason in NORMALIZATION_RULES:
        normalized= normalized.replace(source, target)
    return normalized

def describe_normalization(original_query: str) -> list[str]:
    # 返回本轮归一化命中的原因说明
    query = original_query.lower()
    return [reason for source, _target, reason in NORMALIZATION_RULES if source in query]

def add_rewrite_terms(target: list[str], terms: list[str]) -> None:
    # 合并改写后的关键词
    for item in terms:
        if item not in target:
            target.append(item)

def build_rewrite_reason(normalization_reasons: list[str], rewrite_reasons: list[str]) -> str:
        # 向改写词列表中追加不重复的检索补词
        reasons = [*normalization_reasons, *rewrite_reasons]
        if reasons:
            return ";".join(reasons) +"。"
        print(reasons)
        return "未命中归一化或补词规则，保留原问题直接检索，后续只对候选片段做reranker重拍排"

def rewrite_retriever_query(request: ChatRequest, intent: Intent) -> QueryRewrite:
    #  根据粗意图、口语表达和运行时上下文生成检索问题
    normalized = normalize_query(request.user_message)
    add_terms: list[str] = []
    rewrite_reasons: list[str] = []
    if intent == "promotion_consule" and " 耳机" in normalized:
        add_rewrite_terms(add_terms, ["当前", "2026", "春季音频节"])
        rewrite_reasons.append("促销资讯提到耳机，补齐当前活动时间和活动名")
        rewrite_reasons.append("用户意图是咨询耳机，归一化后为耳机")
        add_rewrite_terms(added_terms, ["降噪耳机"])
        rewrite_reasons.append("补齐知识库里的具体商品类目“降噪耳机”")
        add_rewrite_terms(added_terms, ["会员价", "优惠券", "叠加", "结算页"])
        rewrite_reasons.append("补齐会员价、优惠券叠加和结算页边界，给 reranker 更多排序信号")
        if request.runtime_member_level =="gold":
            add_rewrite_terms(added_terms, ["金卡"])
            rewrite_reasons.append("运行时上下文显示当前用户是金卡会员，补充会员等级用于检索和重排")
    elif intent == "refund_request":
        add_rewrite_terms(added_terms, ["售后规则", "签收时间", "退回条件", "凭证"])
        rewrite_reasons.append("用户意图是申请售后，补齐售后相关关键词")
    rewritten_query = " ".join(part for part in [normalized, *added_terms] if part).strip() or request.user_message
    print("===========================================================")
    printf(f"rewritten_query: {rewritten_query}")
    return QueryRewrite(
        original_query=request.user_message,
        rewritten_query=rewritten_query,
        applied=rewritten_query != request.user_message,
        added_terms=added_terms,
        reason=build_rewrite_reason(describe_normalization(request.user_message), rewrite_reasons),
    )
    