from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from app.modules.threads.enums import (
    HITLStatus,
    HITLType,
    MessageRole,
    ToolExecutionStatus,
)


class ToolExecutionBadgeDTO(BaseModel):
    tool_name: str
    args: Dict[str, Any] = Field(default_factory=dict)
    output: Optional[Any] = None
    status: ToolExecutionStatus = ToolExecutionStatus.COMPLETED


class HITLActionDTO(BaseModel):
    type: HITLType
    metadata: Dict[str, Any] = Field(default_factory=dict)
    status: HITLStatus = HITLStatus.PENDING


class MessageDTO(BaseModel):
    id: str = Field(..., description="Unique message ID")
    thread_id: str
    role: MessageRole
    content: str
    tool_calls: List[ToolExecutionBadgeDTO] = Field(default_factory=list)
    hitl_action: Optional[HITLActionDTO] = None
    created_at: datetime


class PaginatedMessagesResponse(BaseModel):
    items: List[MessageDTO]
    next_cursor: Optional[str] = None
    has_more: bool
    total_count: int


class ThreadSummaryDTO(BaseModel):
    thread_id: str
    user_id: str
    title: str
    message_count: int
    last_message_at: datetime
