import json
import logging
from uuid6 import uuid7
from typing import Any, AsyncGenerator, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic_ai.exceptions import ModelAPIError, ModelHTTPError, ModelUnavailableError

from app.core.deps import SupportDeps, get_support_deps
from app.core.rate_limit import rate_limit
from app.modules.copilot import agent
from app.modules.copilot.guardrails import (
    filter_output_guardrails,
    validate_input_guardrails,
)
from app.modules.copilot.enums import SSEEventType
from app.modules.copilot.schemas import (
    ChatRequest,
    ChatResponseDTO,
    ResumeRequest,
)
from app.modules.threads.enums import HITLStatus, MessageRole, ToolExecutionStatus
from app.modules.threads.schemas import HITLActionDTO, ToolExecutionBadgeDTO
from app.modules.threads.service import ThreadService, get_thread_service

router = APIRouter(
    prefix="/copilot",
    tags=["Copilot"],
    dependencies=[
        Depends(get_support_deps),
        Depends(rate_limit("copilot", max_requests=30, window_seconds=60)),
    ],
)
logger = logging.getLogger(__name__)


def _format_agent_error(exc: Exception) -> str:
    """Return a safe, user-facing error message for LLM/agent failures."""
    if isinstance(exc, ModelUnavailableError):
        return "The AI model is temporarily experiencing high demand. Please try again in a moment."
    if isinstance(exc, (ModelHTTPError, ModelAPIError)):
        return "The AI service encountered a temporary error. Please try again."
    return "An unexpected error occurred while generating a response. Please try again."


def _resolve_thread_id(thread_id: Optional[str]) -> str:
    """Use the provided thread_id or generate a new UUID for a fresh conversation."""
    if thread_id and thread_id.strip():
        return thread_id.strip()
    return str(uuid7())


def _build_tool_badges(raw_tool_calls: List[Dict[str, Any]]) -> List[ToolExecutionBadgeDTO]:
    """Convert raw agent tool call dicts into typed ToolExecutionBadgeDTO objects."""
    return [
        ToolExecutionBadgeDTO(
            tool_name=tc["tool_name"],
            args=tc.get("args", {}),
            output=tc.get("output"),
            status=tc.get("status", ToolExecutionStatus.COMPLETED.value),
        )
        for tc in raw_tool_calls
    ]


def _build_hitl_dto(raw_hitl: Optional[Dict[str, Any]]) -> Optional[HITLActionDTO]:
    """Convert a raw HITL pause dict into a typed HITLActionDTO if present."""
    if not raw_hitl:
        return None
    return HITLActionDTO(
        type=raw_hitl["type"],
        metadata=raw_hitl["metadata"],
        status=raw_hitl.get("status", HITLStatus.PENDING.value),
    )


def _format_sse(event: SSEEventType, **data: Any) -> str:
    """Format a Server-Sent Event frame."""
    payload = {"event": event.value, **data}
    return f"data: {json.dumps(payload)}\n\n"


@router.post("/chat/stream")
async def chat_stream(
    payload: ChatRequest,
    deps: SupportDeps = Depends(get_support_deps),
    thread_service: ThreadService = Depends(get_thread_service),
):
    """Server-Sent Events (SSE) streaming endpoint for live token streaming and GenUI tool events."""
    is_safe, reason = validate_input_guardrails(payload.message, deps)
    if not is_safe:
        async def guardrail_error_gen() -> AsyncGenerator[str, None]:
            yield _format_sse(SSEEventType.ERROR, data=reason)

        return StreamingResponse(guardrail_error_gen(), media_type="text/event-stream")

    thread_id = _resolve_thread_id(payload.thread_id)
    await thread_service.assert_thread_access(
        thread_id=thread_id,
        user_id=deps.user_id,
        is_manager=deps.is_manager,
    )

    history = await thread_service.get_recent_messages(thread_id=thread_id, limit=16)

    await thread_service.add_message(
        thread_id=thread_id,
        user_id=deps.user_id,
        role=MessageRole.USER,
        content=payload.message,
    )

    async def event_generator() -> AsyncGenerator[str, None]:
        yield _format_sse(SSEEventType.THREAD_INIT, thread_id=thread_id)

        try:
            result = await agent.execute_agent_turn(
                prompt=payload.message,
                deps=deps,
                message_history=history,
            )
        except Exception as exc:
            logger.exception("Copilot stream turn failed")
            yield _format_sse(SSEEventType.ERROR, data=_format_agent_error(exc))
            return

        tool_badges = _build_tool_badges(result["tool_calls"])
        for badge in tool_badges:
            yield _format_sse(SSEEventType.TOOL_CALL, tool=badge.model_dump(mode="json"))

        hitl_dto = _build_hitl_dto(result.get("hitl_action"))
        if hitl_dto:
            yield _format_sse(SSEEventType.HITL_REQUIRED, action=hitl_dto.model_dump(mode="json"))

        sanitized_text = filter_output_guardrails(result["content"], deps)
        words = sanitized_text.split(" ")
        for i, word in enumerate(words):
            token = word + (" " if i < len(words) - 1 else "")
            yield _format_sse(SSEEventType.TEXT_DELTA, delta=token)

        msg = await thread_service.add_message(
            thread_id=thread_id,
            user_id=None,
            role=MessageRole.ASSISTANT,
            content=sanitized_text,
            tool_calls=tool_badges,
            hitl_action=hitl_dto,
        )

        yield _format_sse(SSEEventType.DONE, message_id=msg.id, thread_id=thread_id)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/chat/sync", response_model=ChatResponseDTO)
async def chat_sync(
    payload: ChatRequest,
    deps: SupportDeps = Depends(get_support_deps),
    thread_service: ThreadService = Depends(get_thread_service),
):
    """Synchronous JSON endpoint for a single chat turn."""
    is_safe, reason = validate_input_guardrails(payload.message, deps)
    if not is_safe:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=reason)

    thread_id = _resolve_thread_id(payload.thread_id)
    await thread_service.assert_thread_access(
        thread_id=thread_id,
        user_id=deps.user_id,
        is_manager=deps.is_manager,
    )

    history = await thread_service.get_recent_messages(thread_id=thread_id, limit=16)

    await thread_service.add_message(
        thread_id=thread_id,
        user_id=deps.user_id,
        role=MessageRole.USER,
        content=payload.message,
    )

    try:
        result = await agent.execute_agent_turn(
            prompt=payload.message,
            deps=deps,
            message_history=history,
        )
    except (ModelUnavailableError, ModelHTTPError, ModelAPIError) as exc:
        logger.warning("Copilot sync turn unavailable: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=_format_agent_error(exc),
        ) from exc

    tool_badges = _build_tool_badges(result["tool_calls"])
    hitl_dto = _build_hitl_dto(result.get("hitl_action"))
    sanitized = filter_output_guardrails(result["content"], deps)

    msg = await thread_service.add_message(
        thread_id=thread_id,
        user_id=None,
        role=MessageRole.ASSISTANT,
        content=sanitized,
        tool_calls=tool_badges,
        hitl_action=hitl_dto,
    )

    return ChatResponseDTO(
        thread_id=thread_id,
        message_id=msg.id,
        role=MessageRole.ASSISTANT,
        content=sanitized,
        tool_calls=[tc.model_dump(mode="json") for tc in tool_badges],
        hitl_action=hitl_dto.model_dump(mode="json") if hitl_dto else None,
    )


@router.post("/resume", response_model=ChatResponseDTO)
async def resume_chat(
    payload: ResumeRequest,
    deps: SupportDeps = Depends(get_support_deps),
    thread_service: ThreadService = Depends(get_thread_service),
):
    """Resume a paused conversation following an ApprovalRequired decision or CallDeferred form submission."""
    await thread_service.ensure_thread(
        thread_id=payload.thread_id,
        user_id=deps.user_id,
    )
    if payload.approval:
        if not deps.is_manager:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Manager role required to approve or deny refunds exceeding the auto-approval threshold.",
            )

        if not payload.approval.approved:
            denial_reason = payload.approval.denial_reason or "No reason specified"
            denial_msg = f"Refund request denied by Manager {deps.user_id}: {denial_reason}."
            msg = await thread_service.add_message(
                thread_id=payload.thread_id,
                user_id=None,
                role=MessageRole.ASSISTANT,
                content=f"**Refund Request Denied**\n\n{denial_msg}",
            )
            return ChatResponseDTO(
                thread_id=payload.thread_id,
                message_id=msg.id,
                role=MessageRole.ASSISTANT,
                content=msg.content,
                tool_calls=[],
                hitl_action=None,
            )

        try:
            res = await agent.execute_agent_turn(
                prompt="Process approved refund",
                deps=deps,
                pre_approved_action=payload.approval,
            )
        except (ModelUnavailableError, ModelHTTPError, ModelAPIError) as exc:
            logger.warning("Copilot resume approval unavailable: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=_format_agent_error(exc),
            ) from exc
    elif payload.form_submission:
        submission_summary = ", ".join(f"{k}: {v}" for k, v in payload.form_submission.data.items())
        try:
            res = await agent.execute_agent_turn(
                prompt=f"Customer submitted return details for {payload.form_submission.order_id}: {submission_summary}",
                deps=deps,
                form_data=payload.form_submission,
            )
        except (ModelUnavailableError, ModelHTTPError, ModelAPIError) as exc:
            logger.warning("Copilot resume form unavailable: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=_format_agent_error(exc),
            ) from exc
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either approval or form_submission must be provided to resume conversation.",
        )

    tool_badges = _build_tool_badges(res["tool_calls"])

    msg = await thread_service.add_message(
        thread_id=payload.thread_id,
        user_id=None,
        role=MessageRole.ASSISTANT,
        content=res["content"],
        tool_calls=tool_badges,
    )

    return ChatResponseDTO(
        thread_id=payload.thread_id,
        message_id=msg.id,
        role=MessageRole.ASSISTANT,
        content=msg.content,
        tool_calls=[tc.model_dump(mode="json") for tc in tool_badges],
        hitl_action=None,
    )
