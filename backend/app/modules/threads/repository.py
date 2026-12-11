from typing import List, Optional
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.threads.models import ChatMessage, ThreadMetadata


class ThreadRepository:
    """Data-access repository for ThreadMetadata and ChatMessage ORM records."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_metadata(self, thread_id: str) -> Optional[ThreadMetadata]:
        stmt = select(ThreadMetadata).where(ThreadMetadata.thread_id == thread_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def add_metadata(self, meta: ThreadMetadata) -> None:
        self.session.add(meta)
        await self.session.flush()

    async def count_messages(self, thread_id: str) -> int:
        stmt = select(func.count(ChatMessage.id)).where(ChatMessage.thread_id == thread_id)
        result = await self.session.execute(stmt)
        return result.scalar() or 0

    async def add_message(self, message: ChatMessage) -> ChatMessage:
        self.session.add(message)
        await self.session.commit()
        await self.session.refresh(message)
        return message

    async def list_messages_ordered(self, thread_id: str) -> List[ChatMessage]:
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.thread_id == thread_id)
            .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_recent_messages(self, thread_id: str, limit: int = 16) -> List[ChatMessage]:
        """Fetch the most recent N messages in chronological order."""
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.thread_id == thread_id)
            .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(reversed(list(result.scalars().all())))

    async def list_threads(
        self,
        user_id: Optional[str] = None,
    ) -> List[ThreadMetadata]:
        stmt = select(ThreadMetadata)
        if user_id:
            stmt = stmt.where(ThreadMetadata.user_id == user_id)
        stmt = stmt.order_by(ThreadMetadata.last_message_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
