from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from app.modules.copilot.enums import ActionType, DeferredWidget
from app.modules.threads.enums import MessageRole


REFUND_DETAILS_FORM_FIELDS: tuple[str, ...] = (
    "item_condition",
    "damage_reason",
    "damage_photo_attached",
)


class ChatRequest(BaseModel):
    thread_id: Optional[str] = Field(None, description="Optional conversation thread ID; generated if omitted")
    message: str = Field(..., min_length=1, description="User prompt message")


class ApprovalDecision(BaseModel):
    action: ActionType = Field(default=ActionType.ISSUE_REFUND, description="Action being approved or denied")
    approved: bool = Field(..., description="True if approved, False if denied")
    order_id: Optional[str] = Field(None, description="Target order ID")
    reason: Optional[str] = Field(None, description="Approval reason")
    override_args: Optional[Dict[str, Any]] = Field(None, description="Optional override arguments")
    denial_reason: Optional[str] = Field(None, description="Reason if denied")


class FormSubmission(BaseModel):
    widget: DeferredWidget = Field(..., description="Target widget (e.g. REFUND_DETAILS_FORM)")
    order_id: str = Field(...)
    data: Dict[str, Any] = Field(default_factory=dict, description="Customer form input key-values")


class ResumeRequest(BaseModel):
    thread_id: str = Field(..., description="Target thread to resume")
    approval: Optional[ApprovalDecision] = Field(None, description="HITL approval decision if responding to ApprovalRequired")
    form_submission: Optional[FormSubmission] = Field(None, description="Structured form response if responding to CallDeferred")


class ChatResponseDTO(BaseModel):
    thread_id: str
    message_id: str
    role: MessageRole = MessageRole.ASSISTANT
    content: str
    tool_calls: List[Dict[str, Any]] = Field(default_factory=list)
    hitl_action: Optional[Dict[str, Any]] = None
