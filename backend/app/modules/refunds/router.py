from typing import List
from fastapi import APIRouter, Depends

from app.core.deps import SupportDeps, get_support_deps
from app.core.exceptions import RBACPermissionDenied
from app.modules.orders.service import OrderService, get_order_service
from app.modules.refunds.schemas import RefundDTO, RefundRejectRequest, RefundRequest, RefundResult
from app.modules.refunds.service import RefundService, get_refund_service

router = APIRouter(prefix="/refunds", tags=["Refunds"], dependencies=[Depends(get_support_deps)])


@router.get("/pending", response_model=List[RefundDTO])
async def list_pending_refunds(
    deps: SupportDeps = Depends(get_support_deps),
    refund_service: RefundService = Depends(get_refund_service),
):
    if not deps.is_manager:
        raise RBACPermissionDenied("Manager role required to view pending refunds.")
    return await refund_service.list_pending_refunds()


@router.get("/order/{order_id}", response_model=List[RefundDTO])
async def list_order_refunds(
    order_id: str,
    deps: SupportDeps = Depends(get_support_deps),
    order_service: OrderService = Depends(get_order_service),
    refund_service: RefundService = Depends(get_refund_service),
):
    order = await order_service.get_order_by_id(order_id=order_id)
    if not deps.is_manager and order.customer_id != deps.user_id:
        raise RBACPermissionDenied("Access denied: cannot view refunds for another customer's order.")
    return await refund_service.list_refunds_for_order(order_id=order_id)


@router.post("", response_model=RefundResult)
async def create_refund(
    payload: RefundRequest,
    deps: SupportDeps = Depends(get_support_deps),
    order_service: OrderService = Depends(get_order_service),
    refund_service: RefundService = Depends(get_refund_service),
):
    deps.assert_active_verified_account("issue refunds")
    order = await order_service.get_order_by_id(order_id=payload.order_id)
    if not deps.is_manager and order.customer_id != deps.user_id:
        raise RBACPermissionDenied("Access denied: cannot refund another customer's order.")

    return await refund_service.execute_refund(
        order_id=payload.order_id,
        reason=payload.reason,
        approved_by=deps.user_id if deps.is_manager else None,
    )


@router.post("/{refund_id}/approve", response_model=RefundResult)
async def approve_refund(
    refund_id: str,
    deps: SupportDeps = Depends(get_support_deps),
    refund_service: RefundService = Depends(get_refund_service),
):
    if not deps.is_manager:
        raise RBACPermissionDenied("Manager role required to approve refunds.")
    return await refund_service.approve_refund(
        refund_id=refund_id,
        manager_id=deps.user_id,
    )


@router.post("/{refund_id}/reject", response_model=RefundResult)
async def reject_refund(
    refund_id: str,
    payload: RefundRejectRequest,
    deps: SupportDeps = Depends(get_support_deps),
    refund_service: RefundService = Depends(get_refund_service),
):
    if not deps.is_manager:
        raise RBACPermissionDenied("Manager role required to reject refunds.")
    return await refund_service.reject_refund(
        refund_id=refund_id,
        manager_id=deps.user_id,
        denial_reason=payload.denial_reason,
    )
