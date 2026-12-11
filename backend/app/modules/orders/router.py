from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from app.core.deps import SupportDeps, get_support_deps
from app.core.exceptions import RBACPermissionDenied
from app.modules.orders.schemas import OrderDTO, OrderTrackingDTO, UpdateOrderStatusRequest
from app.modules.orders.service import OrderService, get_order_service
from app.modules.refunds.schemas import RefundRequest, RefundResult
from app.modules.refunds.service import RefundService, get_refund_service

router = APIRouter(prefix="/orders", tags=["Orders"], dependencies=[Depends(get_support_deps)])


@router.get("", response_model=List[OrderDTO])
async def list_orders(
    customer_id: Optional[str] = None,
    deps: SupportDeps = Depends(get_support_deps),
    service: OrderService = Depends(get_order_service),
):
    target_customer = deps.resolve_customer_scope(customer_id)
    return await service.list_orders_for_customer(customer_id=target_customer)


@router.get("/{order_id}", response_model=OrderDTO)
async def get_order(
    order_id: str,
    deps: SupportDeps = Depends(get_support_deps),
    service: OrderService = Depends(get_order_service),
):
    order = await service.get_order_by_id(order_id=order_id)
    if not deps.is_manager and order.customer_id != deps.user_id:
        raise RBACPermissionDenied("Access denied: cannot view another customer's order.")
    return order


@router.get("/{order_id}/tracking", response_model=OrderTrackingDTO)
async def get_order_tracking(
    order_id: str,
    deps: SupportDeps = Depends(get_support_deps),
    service: OrderService = Depends(get_order_service),
):
    deps.assert_active_verified_account("track orders")
    order = await service.get_order_by_id(order_id=order_id)
    if not deps.is_manager and order.customer_id != deps.user_id:
        raise RBACPermissionDenied("Access denied: cannot view another customer's tracking.")
    return await service.get_order_tracking(order_id=order_id)


@router.post("/{order_id}/refund", response_model=RefundResult)
async def refund_order(
    order_id: str,
    payload: RefundRequest,
    deps: SupportDeps = Depends(get_support_deps),
    order_service: OrderService = Depends(get_order_service),
    refund_service: RefundService = Depends(get_refund_service),
):
    deps.assert_active_verified_account("issue refunds")
    order = await order_service.get_order_by_id(order_id=order_id)
    if not deps.is_manager and order.customer_id != deps.user_id:
        raise RBACPermissionDenied("Access denied: cannot refund another customer's order.")

    return await refund_service.execute_refund(
        order_id=order_id,
        reason=payload.reason,
        approved_by=deps.user_id if deps.is_manager else None,
    )


@router.patch("/{order_id}/status", response_model=OrderDTO)
async def update_order_status(
    order_id: str,
    payload: UpdateOrderStatusRequest,
    deps: SupportDeps = Depends(get_support_deps),
    service: OrderService = Depends(get_order_service),
):
    if not deps.is_manager:
        raise RBACPermissionDenied("Manager role required to update order status.")
    return await service.update_order_status(order_id=order_id, new_status=payload.status)


@router.post("/{order_id}/advance", response_model=OrderDTO)
async def advance_order_status(
    order_id: str,
    deps: SupportDeps = Depends(get_support_deps),
    service: OrderService = Depends(get_order_service),
):
    if not deps.is_manager:
        raise RBACPermissionDenied("Manager role required to simulate next carrier scan.")
    try:
        return await service.advance_order_status(order_id=order_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
