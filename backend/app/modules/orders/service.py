from typing import Any, Dict, List, Optional
from celery import group
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_tasks import send_email
from app.core.database import get_db
from app.core.exceptions import ResourceNotFound
from app.modules.auth.repository import AuthRepository
from app.modules.orders.courier_simulator import get_next_order_status, simulate_courier_tracking
from app.modules.orders.enums import OrderCarrier, OrderStatus
from app.modules.orders.models import Currency, Order
from app.modules.orders.repository import OrderRepository
from app.modules.orders.schemas import OrderDTO, OrderItemDTO, OrderTrackingDTO
from app.modules.refunds.service import RefundService


class OrderService:
    """Domain service for tenant-scoped e-commerce order queries and tracking."""

    def __init__(self, repo: OrderRepository) -> None:
        self.repo = repo

    @staticmethod
    def to_dto(record: Order) -> OrderDTO:
        item_dtos = [
            OrderItemDTO(
                id=item.id,
                product_id=item.product_id,
                product_name=item.product.name if item.product else item.product_id,
                quantity=item.quantity,
                unit_price=item.unit_price,
                subtotal=round(item.quantity * item.unit_price, 2),
            )
            for item in (record.items or [])
        ]
        refund_dtos = [RefundService.to_dto(ref) for ref in (record.refunds or [])]
        customer = record.__dict__.get("customer")
        customer_name = (
            f"{customer.first_name} {customer.last_name}".strip() or customer.username
            if customer is not None
            else None
        )

        return OrderDTO(
            id=record.id,
            order_number=record.order_number,
            customer_id=record.customer_id,
            customer_name=customer_name,
            carrier=OrderCarrier(record.carrier),
            tracking_number=record.tracking_number,
            status=OrderStatus(record.status),
            items=item_dtos,
            refunds=refund_dtos,
            total_amount=record.total_amount,
            currency=Currency(record.currency),
            estimated_delivery=record.estimated_delivery,
            created_at=record.created_at,
        )

    async def get_order_by_id(self, order_id: str) -> OrderDTO:
        order = await self.repo.get_by_id(order_id)
        if not order:
            raise ResourceNotFound(f"Order '{order_id}' not found.")
        return self.to_dto(order)

    async def list_orders_for_customer(
        self,
        customer_id: Optional[str] = None,
    ) -> List[OrderDTO]:
        orders = await self.repo.list_orders(customer_id=customer_id)
        return [self.to_dto(o) for o in orders]

    async def get_order_tracking(self, order_id: str) -> OrderTrackingDTO:
        order = await self.get_order_by_id(order_id)
        carrier_slug = order.carrier.value.lower().replace(" ", "")
        tracking_url = f"https://track.{carrier_slug}.com?q={order.tracking_number}"
        current_location, events = simulate_courier_tracking(
            carrier=order.carrier,
            tracking_number=order.tracking_number,
            status=order.status,
            created_at=order.created_at,
            estimated_delivery=order.estimated_delivery,
        )

        return OrderTrackingDTO(
            order_id=order.id,
            order_number=order.order_number,
            carrier=order.carrier,
            tracking_number=order.tracking_number,
            status=order.status,
            estimated_delivery=order.estimated_delivery,
            tracking_url=tracking_url,
            current_location=current_location,
            events=events,
        )

    @staticmethod
    def _build_order_status_email_args(
        customer_email: Optional[str],
        order: Order,
        new_status: OrderStatus,
    ) -> Optional[tuple[list[str], str, str]]:
        if not customer_email:
            return None
        carrier_enum = OrderCarrier(order.carrier)
        current_location, events = simulate_courier_tracking(
            carrier=carrier_enum,
            tracking_number=order.tracking_number,
            status=new_status,
            created_at=order.created_at,
            estimated_delivery=order.estimated_delivery,
        )
        latest_desc = events[0].description if events else f"Order status updated to {new_status.value}."
        subject = f"Order {order.order_number} Status Update: {new_status.value}"
        html = (
            f"<h2>Order Status Update</h2>"
            f"<p>Your order <strong>{order.order_number}</strong> is now <strong>{new_status.value}</strong>.</p>"
            f"<ul>"
            f"<li><strong>Carrier:</strong> {carrier_enum.value}</li>"
            f"<li><strong>Tracking #:</strong> {order.tracking_number}</li>"
            f"<li><strong>Current Location:</strong> {current_location}</li>"
            f"<li><strong>Latest Scan:</strong> {latest_desc}</li>"
            f"</ul>"
        )
        return ([customer_email], subject, html)

    async def update_order_status(self, order_id: str, new_status: OrderStatus) -> OrderDTO:
        order = await self.repo.get_by_id(order_id.strip())
        if not order:
            raise ResourceNotFound(f"Order '{order_id}' not found.")
        order.status = new_status
        await self.repo.save_all()
        emails = await AuthRepository(self.repo.session).get_user_emails([order.customer_id])
        payload = self._build_order_status_email_args(emails.get(order.customer_id), order, new_status)
        if payload:
            send_email.delay(*payload)
        return self.to_dto(order)

    async def advance_order_status(self, order_id: str) -> OrderDTO:
        order = await self.repo.get_by_id(order_id.strip())
        if not order:
            raise ResourceNotFound(f"Order '{order_id}' not found.")
        next_status = get_next_order_status(OrderStatus(order.status))
        return await self.update_order_status(order.id, next_status)

    async def bulk_update_order_status(
        self,
        new_status: OrderStatus,
        identifiers: Optional[List[str]] = None,
        filter_status: Optional[OrderStatus] = None,
    ) -> Dict[str, Any]:
        if identifiers:
            orders = await self.repo.list_orders_by_identifiers(identifiers)
        elif filter_status is not None:
            orders = await self.repo.list_orders_by_status(filter_status)
        else:
            orders = await self.repo.list_orders()

        updated: List[Order] = []
        skipped: List[str] = []
        for order in orders:
            current = OrderStatus(order.status)
            if current == OrderStatus.REFUNDED or current == new_status:
                skipped.append(order.order_number)
                continue
            order.status = new_status
            updated.append(order)

        if updated:
            await self.repo.save_all()
            emails = await AuthRepository(self.repo.session).get_user_emails(
                [o.customer_id for o in updated]
            )
            email_tasks = []
            for order in updated:
                payload = self._build_order_status_email_args(
                    emails.get(order.customer_id), order, new_status
                )
                if payload:
                    email_tasks.append(send_email.s(*payload))
            if email_tasks:
                group(email_tasks).apply_async()

        return {
            "updated_count": len(updated),
            "skipped_count": len(skipped),
            "new_status": new_status.value,
            "updated_orders": [self.to_dto(o).model_dump(mode="json") for o in updated],
        }


def get_order_service(session: AsyncSession = Depends(get_db)) -> OrderService:
    """FastAPI dependency wiring AsyncSession -> OrderRepository -> OrderService."""
    return OrderService(OrderRepository(session))
