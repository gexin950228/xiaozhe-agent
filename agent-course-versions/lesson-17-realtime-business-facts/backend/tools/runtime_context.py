"""第 17 课：运行时上下文整理。这里把页面带入的当前用户订单转成工具可用的安全事实。"""

from __future__ import annotations

from typing import Any

from api.schemas import ChatRequest

def runtime_context(request: ChatRequest) -> dict[str, Any]:
    # 去除前端随请求代入的运行时上下文
    return request.runtime_context if isinstance(request.runtime_context, dict) else {}
   
def as_order_list(value: Any) -> list[dict[str, Any]]:
    # 把运行时订单上下文规整为订单字典列表
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]
   
def order_no(order: dict[str, Any]) -> str:
    # 从订单字典中提取订单号
    return str(order.get("order_no", "") or order.get("orderStatus", "")).strip()

def order_status(order: dict[str, Any]) -> str:
    #  从不同字段命名中提取同一订单状态
    return str(order.get("status") or order.get("orderStatus") or "").strip()

def public_runtime_context(request: ChatRequest) -> dict[str, Any]:
    """生成可展示的上下文摘要，避免暴露完整订单信息"""
    context = runtime_context(request)
    return {
        "currentPage": context.get("currentPage"),
        "relatedProductId": context.get("relatedProductId"),
        "relatedOrderNo": context.get("relatedOrderNo"),
        "relatedAfterSaleNo": context.get("relatedAfterSaleNo"),
        "CurrentUserOrderCount": len(as_order_list(context.get("CurrentUserOrder"))),
    }
    
def current_user_orders(request: ChatRequest) -> list[dict[str, Any]]:
    """读取已有业务后端校验过的当前用户订单候选"""
    context = runtime_context(request)
    orders = as_order_list(context.get("CurrentUserOrder"))
    related_order_no = str(context.get("relatedOrderNo" or "")).strip()
    if related_order_no and all(order_no(order) != related_order_no for order in orders):
        orders.append({"orderNo": related_order_no, "status": "已从当前页面带入"})
    return orders

def find_context_order(request: ChatRequest, target_order_no:str) -> dict[str, Any] | None:
    """只在当前用户上下文里查找目标订单""" 
    target = target_order_no.lower()
    for order in current_user_orders(request):
        if order_no(order).lower() == target:
            return order
    return None


