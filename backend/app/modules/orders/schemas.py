from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from app.modules.orders.courier_simulator import CourierEvent
from app.modules.orders.enums import OrderCarrier, OrderStatus
from app.modules.products.models import Currency
from app.modules.refunds.schemas import RefundDTO


class OrderItemDTO(BaseModel):
    id: str
    product_id: str
    product_name: str
    quantity: int
    unit_price: float
    subtotal: float


class OrderDTO(BaseModel):
    id: str
    order_number: str = Field(..., description="Order number format: ORD-XXXX")
    customer_id: str
    customer_name: Optional[str] = None
    carrier: OrderCarrier
    tracking_number: str
    status: OrderStatus
    items: List[OrderItemDTO]
    refunds: List[RefundDTO] = Field(default_factory=list)
    total_amount: float
    currency: Currency
    estimated_delivery: date
    created_at: datetime


class OrderTrackingDTO(BaseModel):
    order_id: str
    order_number: str
    carrier: OrderCarrier
    tracking_number: str
    status: OrderStatus
    estimated_delivery: date
    tracking_url: str
    current_location: Optional[str] = None
    events: List[CourierEvent] = Field(default_factory=list)


class UpdateOrderStatusRequest(BaseModel):
    status: OrderStatus
