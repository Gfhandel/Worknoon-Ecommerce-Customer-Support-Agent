from typing import List, Optional
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.orders.enums import OrderStatus
from app.modules.orders.models import Order, OrderItem


class OrderRepository:
    """Data-access repository for Order and OrderItem ORM records."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, order_id: str) -> Optional[Order]:
        stmt = (
            select(Order)
            .where(or_(Order.id == order_id, Order.order_number == order_id))
            .options(
                selectinload(Order.items).selectinload(OrderItem.product),
                selectinload(Order.refunds),
                selectinload(Order.customer),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_orders(
        self,
        customer_id: Optional[str] = None,
    ) -> List[Order]:
        stmt = select(Order).options(
            selectinload(Order.items).selectinload(OrderItem.product),
            selectinload(Order.refunds),
            selectinload(Order.customer),
        )
        if customer_id:
            stmt = stmt.where(Order.customer_id == customer_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_orders_by_status(self, status: OrderStatus) -> List[Order]:
        stmt = (
            select(Order)
            .where(Order.status == status)
            .options(
                selectinload(Order.items).selectinload(OrderItem.product),
                selectinload(Order.refunds),
                selectinload(Order.customer),
            )
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_orders_by_identifiers(self, identifiers: List[str]) -> List[Order]:
        cleaned = [i.strip() for i in identifiers if i and i.strip()]
        if not cleaned:
            return []
        stmt = (
            select(Order)
            .where(or_(Order.id.in_(cleaned), Order.order_number.in_(cleaned)))
            .options(
                selectinload(Order.items).selectinload(OrderItem.product),
                selectinload(Order.refunds),
                selectinload(Order.customer),
            )
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def save_all(self) -> None:
        await self.session.commit()
