from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.modules.orders.enums import OrderStatus
from app.modules.refunds.models import RefundStatus
from app.modules.refunds.stripe_simulator import StripeRefundStatus


class RefundDTO(BaseModel):
    id: str
    order_id: str
    order_number: Optional[str] = None
    customer_name: Optional[str] = None
    amount: Optional[float] = None
    reason: str
    status: RefundStatus
    approved_by: Optional[str] = None
    rejection_reason: Optional[str] = None
    auto_approved: bool
    stripe_refund_id: Optional[str] = None
    stripe_status: Optional[StripeRefundStatus] = None
    created_at: datetime


class RefundRequest(BaseModel):
    order_id: str = Field(..., description="Order ID to refund (ORD-XXXX)")
    reason: str = Field(..., min_length=3, description="Reason for refund")


class RefundRejectRequest(BaseModel):
    denial_reason: str = Field(..., min_length=3, description="Reason for rejecting the refund")


class RefundResult(BaseModel):
    success: bool
    refund_id: Optional[str] = None
    order_id: str
    amount: float
    new_status: OrderStatus
    refund_status: Optional[RefundStatus] = None
    message: str
    auto_approved: bool
    approved_by: Optional[str] = None
    stripe_refund_id: Optional[str] = None
    stripe_status: Optional[StripeRefundStatus] = None
