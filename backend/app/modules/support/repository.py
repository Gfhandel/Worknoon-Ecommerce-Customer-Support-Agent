from typing import List, Optional
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import UserRole
from app.modules.auth.models import User
from app.modules.support.enums import TicketStatus
from app.modules.support.models import SupportTicket


class SupportTicketRepository:
    """Data-access repository for SupportTicket ORM records."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def count_all(self) -> int:
        stmt = select(func.count(SupportTicket.id))
        result = await self.session.execute(stmt)
        return result.scalar() or 0

    async def get_by_id_or_number(self, identifier: str) -> Optional[SupportTicket]:
        stmt = select(SupportTicket).where(
            or_(
                SupportTicket.id == identifier,
                SupportTicket.ticket_number == identifier,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_manager_id(
        self,
        preferred_user_id: Optional[str] = None,
    ) -> Optional[str]:
        stmt = select(User.id).where(User.role == UserRole.MANAGER)
        if preferred_user_id:
            stmt = stmt.where(User.id == preferred_user_id)
        stmt = stmt.limit(1)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(self, ticket: SupportTicket) -> SupportTicket:
        self.session.add(ticket)
        await self.session.commit()
        await self.session.refresh(ticket)
        return ticket

    async def update(self, ticket: SupportTicket) -> SupportTicket:
        await self.session.commit()
        await self.session.refresh(ticket)
        return ticket

    async def list_tickets(
        self,
        customer_id: Optional[str] = None,
        status: Optional[TicketStatus] = None,
    ) -> List[SupportTicket]:
        stmt = select(SupportTicket).order_by(SupportTicket.created_at.desc())
        if customer_id:
            stmt = stmt.where(SupportTicket.customer_id == customer_id)
        if status is not None:
            stmt = stmt.where(SupportTicket.status == status)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
