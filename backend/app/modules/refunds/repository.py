from typing import List, Optional
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.modules.orders.models import Order
from app.modules.refunds.models import Refund, RefundStatus


class RefundRepository:
    """Data-access repository for Refund ORM records and order refund updates."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, refund_id: str) -> Optional[Refund]:
        stmt = (
            select(Refund)
            .where(Refund.id == refund_id)
            .options(selectinload(Refund.order).selectinload(Order.refunds))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_order_by_id(self, order_id: str) -> Optional[Order]:
        stmt = (
            select(Order)
            .where(or_(Order.id == order_id, Order.order_number == order_id))
            .options(selectinload(Order.refunds))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_order_id(self, order_id: str) -> List[Refund]:
        stmt = (
            select(Refund)
            .where(Refund.order_id == order_id)
            .options(selectinload(Refund.order))
            .order_by(Refund.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_pending(self) -> List[Refund]:
        stmt = (
            select(Refund)
            .where(Refund.status == RefundStatus.PENDING_APPROVAL)
            .options(selectinload(Refund.order).selectinload(Order.refunds))
            .order_by(Refund.created_at.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_pending_by_refund_or_order_ids(self, identifiers: List[str]) -> List[Refund]:
        """Batch-fetch pending refunds matching any refund UUID, order UUID, or order number."""
        cleaned = [i.strip() for i in identifiers if i and i.strip()]
        if not cleaned:
            return []
            
        order_numbers = [
            i.upper() for i in cleaned if i.upper().startswith(settings.ORDER_NUMBER_PREFIX)
        ]
        stmt = (
            select(Refund)
            .join(Order, Refund.order_id == Order.id)
            .where(
                Refund.status == RefundStatus.PENDING_APPROVAL,
                or_(
                    Refund.id.in_(cleaned),
                    Order.id.in_(cleaned),
                    Order.order_number.in_(order_numbers) if order_numbers else False,
                ),
            )
            .options(selectinload(Refund.order).selectinload(Order.refunds))
        )
        result = await self.session.execute(stmt)

        return list(result.scalars().all())

    async def get_pending_by_order_key(self, order_key: str) -> Optional[Refund]:
        stmt = (
            select(Refund)
            .join(Order, Refund.order_id == Order.id)
            .where(
                Refund.status == RefundStatus.PENDING_APPROVAL,
                or_(Order.id == order_key, Order.order_number == order_key),
            )
            .options(selectinload(Refund.order).selectinload(Order.refunds))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def save_refund(self, refund: Refund) -> Refund:
        self.session.add(refund)
        await self.session.commit()
        await self.session.refresh(refund)
        return refund

    async def add_refund_and_update_order(self, refund: Refund, order: Order) -> Refund:
        self.session.add(refund)
        await self.session.commit()
        await self.session.refresh(refund)
        await self.session.refresh(order)
        return refund
