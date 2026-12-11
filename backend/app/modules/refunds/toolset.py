import re
from typing import List, Optional
from pydantic_ai import RunContext
from pydantic_ai.exceptions import ApprovalRequired, ModelRetry, ToolFailed
from pydantic_ai.toolsets import FunctionToolset

from app.core.config import settings
from app.core.database import get_session
from app.core.deps import SupportDeps, UserRole
from app.core.exceptions import RBACPermissionDenied
from app.modules.copilot.enums import ActionType
from app.modules.orders.enums import OrderStatus
from app.modules.orders.repository import OrderRepository
from app.modules.orders.service import OrderService
from app.modules.refunds.repository import RefundRepository
from app.modules.refunds.service import RefundService

refunds_toolset = FunctionToolset[SupportDeps]()


@refunds_toolset.tool
async def issue_refund(
    ctx: RunContext[SupportDeps],
    order_id: str,
    reason: str,
) -> dict:
    """Issue a refund against a purchased customer order.

    The refundable amount is derived from the order's remaining balance.
    Refunds up to the configured limit are auto-approved.
    Refunds exceeding the threshold are saved as PENDING_APPROVAL and require manager approval.

    Args:
        ctx: Execution context containing caller role and tenant_id.
        order_id: The order identifier format 'ORD-XXXX'.
        reason: Explanation/justification for the refund request.
    """
    try:
        ctx.deps.assert_active_verified_account("issue refunds")
    except RBACPermissionDenied as exc:
        raise ToolFailed(str(exc)) from exc

    cleaned_id = order_id.strip()
    upper_id = cleaned_id.upper()
    is_order_num = bool(re.match(rf"^{re.escape(settings.ORDER_NUMBER_PREFIX)}\d+$", upper_id))
    is_uuid = bool(re.match(r"^[0-9a-fA-F-]{36}$", cleaned_id))
    if not is_order_num and not is_uuid:
        raise ModelRetry(
            f"Invalid order ID format '{order_id}'. Provide an order number (e.g. 'ORD-1042') or order UUID."
        )
    lookup_key = upper_id if is_order_num else cleaned_id

    async with get_session() as session:
        order_svc = OrderService(OrderRepository(session))
        try:
            order = await order_svc.get_order_by_id(order_id=lookup_key)
        except Exception as e:
            raise ToolFailed(f"Cannot refund order '{lookup_key}': {str(e)}")

        if not ctx.deps.is_manager and order.customer_id != ctx.deps.user_id:
            raise ToolFailed(f"Access denied: Order '{lookup_key}' belongs to another customer.")

        if order.status == OrderStatus.REFUNDED or order.total_amount <= 0:
            raise ToolFailed(f"Order '{order.order_number}' has already been refunded or has no refundable balance.")

        refundable_amount = order.total_amount
        refund_svc = RefundService(RefundRepository(session))
        threshold = settings.AUTO_APPROVE_REFUND_LIMIT

        if refundable_amount > threshold:
            is_pre_approved = getattr(ctx, "tool_call_approved", False)
            if not is_pre_approved and not ctx.deps.is_manager:
                pending = await refund_svc.execute_refund(
                    order_id=order.id,
                    reason=reason,
                    approved_by=None,
                )
                raise ApprovalRequired(
                    metadata={
                        "action": ActionType.ISSUE_REFUND.value,
                        "refund_id": pending.refund_id,
                        "order_id": order.id,
                        "order_number": order.order_number,
                        "amount": refundable_amount,
                        "reason": reason,
                        "required_role": UserRole.MANAGER.value,
                        "customer_id": order.customer_id,
                        "order_total": order.total_amount,
                    }
                )

        result = await refund_svc.execute_refund(
            order_id=order.id,
            reason=reason,
            approved_by=ctx.deps.user_id if ctx.deps.is_manager else None,
            auto_approved=(refundable_amount <= threshold),
        )
        return result.model_dump()


def _require_manager(ctx: RunContext[SupportDeps], action: str) -> None:
    try:
        ctx.deps.assert_active_verified_account(action)
    except RBACPermissionDenied as exc:
        raise ToolFailed(str(exc)) from exc
    if not ctx.deps.is_manager:
        raise ToolFailed(f"Manager/admin role required to {action}.")


@refunds_toolset.tool
async def list_pending_refunds(ctx: RunContext[SupportDeps]) -> list:
    """List all refund requests currently pending manager/admin approval.

    Only available to MANAGER/admin users.
    """
    _require_manager(ctx, "view pending refunds")
    async with get_session() as session:
        refund_service = RefundService(RefundRepository(session))
        pending = await refund_service.list_pending_refunds()
        return [p.model_dump(mode="json") for p in pending]


@refunds_toolset.tool
async def decide_refund(
    ctx: RunContext[SupportDeps],
    refund_or_order_id: str,
    approved: bool,
    denial_reason: Optional[str] = None,
) -> dict:
    """Approve or reject a single pending refund by refund ID or order number (e.g. ORD-2089).

    Only available to MANAGER/admin users.
    """
    _require_manager(ctx, "approve or reject refunds")
    async with get_session() as session:
        refund_service = RefundService(RefundRepository(session))
        try:
            refund_id = await refund_service.resolve_pending_refund_id(refund_or_order_id)
            if approved:
                res = await refund_service.approve_refund(refund_id=refund_id, manager_id=ctx.deps.user_id)
            else:
                res = await refund_service.reject_refund(
                    refund_id=refund_id,
                    manager_id=ctx.deps.user_id,
                    denial_reason=denial_reason or "Rejected by manager via copilot",
                )
            return res.model_dump(mode="json")
        except Exception as exc:
            raise ToolFailed(f"Could not decide refund '{refund_or_order_id}': {exc}") from exc


@refunds_toolset.tool
async def bulk_decide_refunds(
    ctx: RunContext[SupportDeps],
    approved: bool,
    refund_or_order_ids: Optional[List[str]] = None,
    decide_all_pending: bool = False,
    denial_reason: Optional[str] = None,
) -> dict:
    """Approve or reject multiple pending refunds in bulk (or all pending refunds).

    Only available to MANAGER/admin users.
    """
    _require_manager(ctx, "bulk approve or reject refunds")
    async with get_session() as session:
        refund_service = RefundService(RefundRepository(session))
        return await refund_service.bulk_decide_refunds(
            manager_id=ctx.deps.user_id,
            approved=approved,
            identifiers=refund_or_order_ids,
            decide_all=decide_all_pending,
            denial_reason=denial_reason,
        )
