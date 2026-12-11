from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from app.core.deps import SupportDeps, get_support_deps
from app.modules.threads.schemas import PaginatedMessagesResponse, ThreadSummaryDTO
from app.modules.threads.service import ThreadService, get_thread_service

router = APIRouter(prefix="/threads", tags=["Chat Threads"], dependencies=[Depends(get_support_deps)])


@router.get("", response_model=List[ThreadSummaryDTO])
async def list_threads(
    deps: SupportDeps = Depends(get_support_deps),
    service: ThreadService = Depends(get_thread_service),
):
    return await service.list_threads_for_user(
        user_id=deps.user_id if not deps.is_manager else None,
    )


@router.get("/{thread_id}/messages", response_model=PaginatedMessagesResponse)
async def get_messages(
    thread_id: str,
    before_id: Optional[str] = Query(None, description="Cursor message ID to fetch older messages before"),
    limit: int = Query(30, ge=1, le=100, description="Page size limit"),
    deps: SupportDeps = Depends(get_support_deps),
    service: ThreadService = Depends(get_thread_service),
):
    await service.assert_thread_access(
        thread_id=thread_id,
        user_id=deps.user_id,
        is_manager=deps.is_manager,
    )
    return await service.get_paginated_messages(
        thread_id=thread_id,
        before_id=before_id,
        limit=limit,
    )
