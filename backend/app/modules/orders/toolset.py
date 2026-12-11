import re
from typing import List, Optional
from pydantic_ai import RunContext
from pydantic_ai.exceptions import ModelRetry, ToolFailed
from pydantic_ai.toolsets import FunctionToolset

from app.core.config import settings
from app.core.database import get_session
from app.core.deps import SupportDeps
from app.core.exceptions import RBACPermissionDenied
from app.modules.orders.enums import OrderStatus
from app.modules.orders.repository import OrderRepository
from app.modules.orders.service import OrderService


orders_toolset = FunctionToolset[SupportDeps]()


@orders_toolset.tool
async def lookup_order(ctx: RunContext[SupportDeps], order_id: str) -> dict:
    """Look up an existing customer order, purchased items, and shipping tracking details.

    Args:
        ctx: Execution context containing tenant_id.
        order_id: Order identifier formatted strictly as 'ORD-XXXX' (e.g. ORD-1042).
    """
    try:
        ctx.deps.assert_active_verified_account("track orders")
    except RBACPermissionDenied as exc:
        raise ToolFailed(str(exc)) from exc

    cleaned_id = order_id.strip()
    upper_id = cleaned_id.upper()
    is_order_num = bool(re.match(rf"^{re.escape(settings.ORDER_NUMBER_PREFIX)}\d+$", upper_id))
    is_uuid = bool(re.match(r"^[0-9a-fA-F-]{36}$", cleaned_id))
    if not is_order_num and not is_uuid:
        raise ModelRetry(
            f"Invalid order format '{order_id}'. Provide an order number (e.g. 'ORD-1042') or order UUID."
        )
    lookup_key = upper_id if is_order_num else cleaned_id

    try:
        async with get_session() as session:
            svc = OrderService(OrderRepository(session))
            dto = await svc.get_order_by_id(order_id=lookup_key)
            if not ctx.deps.is_manager and dto.customer_id != ctx.deps.user_id:
                raise ToolFailed(f"Access denied: Order '{lookup_key}' belongs to another customer.")
            tracking = await svc.get_order_tracking(order_id=lookup_key)
            return {
                **dto.model_dump(),
                "tracking_url": tracking.tracking_url,
            }
    except Exception as e:
        raise ToolFailed(f"Could not retrieve order '{lookup_key}': {str(e)}")


@orders_toolset.tool
async def lookup_customer_orders(
    ctx: RunContext[SupportDeps],
    customer_id: Optional[str] = None,
) -> list:
    """List recent orders.

    For MANAGER callers, omitting `customer_id` returns all customers' orders.
    For CUSTOMER callers, always returns only the current authenticated user's orders.

    Args:
        ctx: Execution context with tenant_id and caller user_id.
        customer_id: Optional customer UUID (manager-only filter). Omit to list all orders (manager) or own orders (customer).
    """
    target_customer = ctx.deps.resolve_customer_scope(customer_id)
    async with get_session() as session:
        svc = OrderService(OrderRepository(session))
        orders = await svc.list_orders_for_customer(customer_id=target_customer)
        return [o.model_dump() for o in orders]


@orders_toolset.tool
async def update_order_status(
    ctx: RunContext[SupportDeps],
    order_id: str,
    status: OrderStatus,
) -> dict:
    """Update a single order's fulfillment/courier status and notify the customer by email.

    Only available to MANAGER/admin users.
    """
    if not ctx.deps.is_manager:
        raise ToolFailed("Manager role required to update order status.")
    try:
        async with get_session() as session:
            svc = OrderService(OrderRepository(session))
            updated = await svc.update_order_status(order_id=order_id, new_status=status)
            return updated.model_dump(mode="json")
    except Exception as exc:
        raise ToolFailed(f"Could not update order '{order_id}': {exc}") from exc


@orders_toolset.tool
async def bulk_update_order_status(
    ctx: RunContext[SupportDeps],
    new_status: OrderStatus,
    order_ids: Optional[List[str]] = None,
    filter_status: Optional[OrderStatus] = None,
) -> dict:
    """Update multiple orders' fulfillment status in bulk (e.g. deliver all PROCESSING orders) and email customers.

    Only available to MANAGER/admin users.
    """
    if not ctx.deps.is_manager:
        raise ToolFailed("Manager role required to bulk-update order status.")
    try:
        async with get_session() as session:
            svc = OrderService(OrderRepository(session))
            return await svc.bulk_update_order_status(
                new_status=new_status,
                identifiers=order_ids,
                filter_status=filter_status,
            )
    except Exception as exc:
        raise ToolFailed(f"Could not bulk-update orders: {exc}") from exc
