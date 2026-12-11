from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from app.modules.support.enums import TicketCategory, TicketStatus, TicketUrgency


class SupportTicketDTO(BaseModel):
    id: str
    ticket_number: str = Field(..., description="Ticket number format: TK-XXXX")
    customer_id: str
    customer_name: Optional[str] = None
    subject: str
    category: TicketCategory
    description: str
    urgency: TicketUrgency
    status: TicketStatus
    created_at: datetime
    updated_at: datetime
    assigned_to: Optional[str] = None


class CreateTicketRequest(BaseModel):
    subject: str = Field(..., min_length=3)
    description: str = Field(..., min_length=5)
    category: Optional[TicketCategory] = None
    urgency: Optional[TicketUrgency] = None


class UpdateTicketStatusRequest(BaseModel):
    status: TicketStatus


class EscalationRequest(BaseModel):
    reason: str = Field(..., min_length=3)
    urgency: TicketUrgency = Field(default=TicketUrgency.HIGH)
    ticket_id: Optional[str] = Field(
        None,
        description="Optional existing ticket UUID or ticket number (e.g. TK-101) to escalate",
    )


class EscalationResult(BaseModel):
    ticket_id: str
    ticket_number: str
    status: TicketStatus
    queue_position: int
    estimated_response_minutes: int
    message: str


class FormFieldDTO(BaseModel):
    name: str
    label: str
    field_type: str
    required: bool = True
    placeholder: Optional[str] = None
    options: Optional[List[str]] = None


class FeedbackFormSpec(BaseModel):
    widget: str
    order_id: str
    fields: List[FormFieldDTO]
