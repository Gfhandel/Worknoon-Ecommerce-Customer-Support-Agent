from datetime import datetime, timezone
from typing import List, Optional
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import RBACPermissionDenied
from app.modules.threads.enums import (
    HITLStatus,
    HITLType,
    MessageRole,
    ToolExecutionStatus,
)
from app.modules.threads.models import ChatMessage, ThreadMetadata
from app.modules.threads.repository import ThreadRepository
from app.modules.threads.schemas import (
    HITLActionDTO,
    MessageDTO,
    PaginatedMessagesResponse,
    ThreadSummaryDTO,
    ToolExecutionBadgeDTO,
)


class ThreadService:
    """Domain service for conversation threads, messages, and reverse cursor pagination."""

    def __init__(self, repo: ThreadRepository) -> None:
        self.repo = repo

    @staticmethod
    def to_dto(m: ChatMessage) -> MessageDTO:
        tool_badges = []
        if isinstance(m.tool_calls, list):
            for tc in m.tool_calls:
                tool_badges.append(
                    ToolExecutionBadgeDTO(
                        tool_name=tc.get("tool_name", ""),
                        args=tc.get("args", {}),
                        output=tc.get("output"),
                        status=ToolExecutionStatus(tc.get("status", ToolExecutionStatus.COMPLETED.value)),
                    )
                )

        hitl_dto = None
        if m.hitl_action and isinstance(m.hitl_action, dict):
            hitl_dto = HITLActionDTO(
                type=HITLType(m.hitl_action.get("type", HITLType.APPROVAL_REQUIRED.value)),
                metadata=m.hitl_action.get("metadata", {}),
                status=HITLStatus(m.hitl_action.get("status", HITLStatus.PENDING.value)),
            )

        return MessageDTO(
            id=m.id,
            thread_id=m.thread_id,
            role=MessageRole(m.role),
            content=m.content,
            tool_calls=tool_badges,
            hitl_action=hitl_dto,
            created_at=m.created_at,
        )

    async def assert_thread_access(self, thread_id: str, user_id: str, is_manager: bool) -> None:
        if is_manager:
            return
        meta = await self.repo.get_metadata(thread_id)
        if meta and meta.user_id != user_id:
            raise RBACPermissionDenied("Access denied: cannot access another customer's conversation thread.")

    async def ensure_thread(
        self,
        thread_id: str,
        user_id: str,
        title: str = "Support Conversation",
    ) -> None:
        meta = await self.repo.get_metadata(thread_id)
        if not meta:
            now = datetime.now(timezone.utc)
            await self.repo.add_metadata(
                ThreadMetadata(
                    thread_id=thread_id,
                    user_id=user_id,
                    title=title[:40] if title else "Support Conversation",
                    created_at=now,
                    last_message_at=now,
                )
            )
            await self.repo.session.commit()

    async def add_message(
        self,
        thread_id: str,
        user_id: Optional[str],
        role: MessageRole | str,
        content: str,
        tool_calls: Optional[List[ToolExecutionBadgeDTO]] = None,
        hitl_action: Optional[HITLActionDTO] = None,
    ) -> MessageDTO:
        meta = await self.repo.get_metadata(thread_id)
        now = datetime.now(timezone.utc)

        if not meta:
            if not user_id:
                raise ValueError("Only a user can start a new conversation thread.")
            meta = ThreadMetadata(
                thread_id=thread_id,
                user_id=user_id,
                title=content[:40] if content else "Support Conversation",
                created_at=now,
                last_message_at=now,
            )
            await self.repo.add_metadata(meta)
        else:
            meta.last_message_at = now

        resolved_role = role if isinstance(role, MessageRole) else MessageRole(str(role).upper())

        msg = ChatMessage(
            thread_id=thread_id,
            user_id=user_id,
            role=resolved_role,
            content=content,
            tool_calls=[tc.model_dump(mode="json") for tc in tool_calls] if tool_calls else [],
            hitl_action=hitl_action.model_dump(mode="json") if hitl_action else None,
            created_at=now,
        )
        msg = await self.repo.add_message(msg)
        return self.to_dto(msg)

    async def get_paginated_messages(
        self,
        thread_id: str,
        before_id: Optional[str] = None,
        limit: int = 30,
    ) -> PaginatedMessagesResponse:
        """Reverse cursor pagination (before_id) for infinite scrollback."""
        all_msgs = await self.repo.list_messages_ordered(thread_id)

        total_count = len(all_msgs)
        if not all_msgs:
            return PaginatedMessagesResponse(
                items=[],
                next_cursor=None,
                has_more=False,
                total_count=0,
            )

        if before_id:
            cursor_idx = -1
            for idx, m in enumerate(all_msgs):
                if m.id == before_id:
                    cursor_idx = idx
                    break
            end_idx = cursor_idx if cursor_idx != -1 else total_count
        else:
            end_idx = total_count

        start_idx = max(0, end_idx - limit)
        slice_items = all_msgs[start_idx:end_idx]

        has_more = start_idx > 0
        next_cursor = slice_items[0].id if has_more and slice_items else None

        return PaginatedMessagesResponse(
            items=[self.to_dto(m) for m in slice_items],
            next_cursor=next_cursor,
            has_more=has_more,
            total_count=total_count,
        )

    async def get_recent_messages(self, thread_id: str, limit: int = 16) -> List[MessageDTO]:
        """Return the latest N messages in chronological order for LLM conversation memory."""
        recent = await self.repo.list_recent_messages(thread_id=thread_id, limit=limit)
        return [self.to_dto(m) for m in recent]

    async def list_threads_for_user(
        self,
        user_id: Optional[str] = None,
    ) -> List[ThreadSummaryDTO]:
        threads = await self.repo.list_threads(user_id=user_id)

        summaries = []
        for th in threads:
            count = await self.repo.count_messages(th.thread_id)
            summaries.append(
                ThreadSummaryDTO(
                    thread_id=th.thread_id,
                    user_id=th.user_id,
                    title=th.title,
                    message_count=count,
                    last_message_at=th.last_message_at,
                )
            )
        return summaries


def get_thread_service(session: AsyncSession = Depends(get_db)) -> ThreadService:
    """FastAPI dependency wiring AsyncSession -> ThreadRepository -> ThreadService."""
    return ThreadService(ThreadRepository(session))
