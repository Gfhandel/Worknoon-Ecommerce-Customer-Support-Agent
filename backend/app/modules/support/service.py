import random
from typing import List, Optional
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_tasks import send_email
from app.core.database import get_db
from app.core.exceptions import RBACPermissionDenied, ResourceNotFound
from app.modules.auth.repository import AuthRepository
from app.modules.support.classifier import classify_ticket_with_agent
from app.modules.support.enums import TicketCategory, TicketStatus, TicketUrgency
from app.modules.support.models import SupportTicket
from app.modules.support.repository import SupportTicketRepository
from app.modules.support.schemas import EscalationResult, SupportTicketDTO


class SupportService:
    """Domain service for customer support tickets and human escalations."""

    def __init__(self, repo: SupportTicketRepository) -> None:
        self.repo = repo

    @staticmethod
    def to_dto(rec: SupportTicket) -> SupportTicketDTO:
        customer = rec.__dict__.get("customer")
        customer_name = (
            f"{customer.first_name} {customer.last_name}".strip() or customer.username
            if customer is not None
            else None
        )
        return SupportTicketDTO(
            id=rec.id,
            ticket_number=rec.ticket_number,
            customer_id=rec.customer_id,
            customer_name=customer_name,
            subject=rec.subject,
            category=TicketCategory(rec.category),
            description=rec.description,
            urgency=TicketUrgency(rec.urgency),
            status=TicketStatus(rec.status),
            created_at=rec.created_at,
            updated_at=rec.updated_at,
            assigned_to=rec.assigned_to,
        )

    async def _send_ticket_email(self, ticket: SupportTicket, subject: str, intro: str) -> None:
        customer_email = await AuthRepository(self.repo.session).get_user_email(ticket.customer_id)
        if not customer_email:
            return
            
        category_val = ticket.category.value if hasattr(ticket.category, "value") else str(ticket.category)
        urgency_val = ticket.urgency.value if hasattr(ticket.urgency, "value") else str(ticket.urgency)
        status_val = ticket.status.value if hasattr(ticket.status, "value") else str(ticket.status)
        html = (
            f"<h2>{subject}</h2>"
            f"<p>{intro}</p>"
            f"<ul>"
            f"<li><strong>Ticket #:</strong> {ticket.ticket_number}</li>"
            f"<li><strong>Subject:</strong> {ticket.subject}</li>"
            f"<li><strong>Category:</strong> {category_val}</li>"
            f"<li><strong>Urgency:</strong> {urgency_val}</li>"
            f"<li><strong>Status:</strong> {status_val}</li>"
            f"</ul>"
            f"<p><strong>Details:</strong> {ticket.description}</p>"
        )
        send_email.delay([customer_email], subject, html)

    async def update_ticket_status(self, ticket_id: str, new_status: TicketStatus) -> SupportTicketDTO:
        ticket = await self.repo.get_by_id_or_number(ticket_id.strip())
        if not ticket:
            raise ResourceNotFound(f"Support ticket '{ticket_id}' not found.")
        ticket.status = new_status
        updated = await self.repo.update(ticket)
        status_val = new_status.value if hasattr(new_status, "value") else str(new_status)
        await self._send_ticket_email(
            updated,
            subject=f"Support Ticket Update: {updated.ticket_number} ({status_val})",
            intro=f"Your support ticket <strong>{updated.ticket_number}</strong> status has been updated to <strong>{status_val}</strong>.",
        )
        return self.to_dto(updated)

    async def create_ticket(
        self,
        customer_id: str,
        subject: str,
        description: str,
        category: Optional[TicketCategory] = None,
        urgency: Optional[TicketUrgency] = None,
        status: TicketStatus = TicketStatus.OPEN,
        assigned_to: Optional[str] = None,
    ) -> SupportTicketDTO:
        if category is None or urgency is None:
            classification = await classify_ticket_with_agent(subject=subject, description=description)
            resolved_category = category or classification.category
            resolved_urgency = urgency or classification.urgency
        else:
            resolved_category = category
            resolved_urgency = urgency

        resolved_manager_id = await self.repo.get_manager_id(preferred_user_id=assigned_to)
        rec = SupportTicket(
            customer_id=customer_id,
            subject=subject,
            category=resolved_category,
            description=description,
            urgency=resolved_urgency,
            status=status,
            assigned_to=resolved_manager_id,
        )
        rec = await self.repo.create(rec)
        await self._send_ticket_email(
            rec,
            subject=f"Support Ticket Created: {rec.ticket_number}",
            intro="Your support ticket has been created. Here are your ticket details:",
        )
        return self.to_dto(rec)

    async def list_tickets_for_customer(
        self,
        customer_id: Optional[str] = None,
        status: Optional[TicketStatus] = None,
    ) -> List[SupportTicketDTO]:
        records = await self.repo.list_tickets(customer_id=customer_id, status=status)
        return [self.to_dto(r) for r in records]

    async def escalate_to_human(
        self,
        customer_id: str,
        reason: str,
        urgency: TicketUrgency = TicketUrgency.HIGH,
        ticket_id: Optional[str] = None,
    ) -> EscalationResult:
        if ticket_id:
            cleaned = ticket_id.strip()
            existing = await self.repo.get_by_id_or_number(cleaned)
            if not existing:
                raise ResourceNotFound(f"Support ticket '{cleaned}' not found.")
            if existing.customer_id != customer_id:
                raise RBACPermissionDenied("Access denied: you can only escalate your own support ticket.")

            existing.status = TicketStatus.ESCALATED
            existing.urgency = urgency
            existing.category = TicketCategory.HUMAN_ESCALATION
            if not existing.assigned_to:
                existing.assigned_to = await self.repo.get_manager_id()
            existing.description = f"{existing.description}\n\n[Escalation]: {reason}"
            updated = await self.repo.update(existing)
            ticket = self.to_dto(updated)
        else:
            ticket = await self.create_ticket(
                customer_id=customer_id,
                subject=f"[ESCALATED] Customer Support Handoff: {reason[:40]}",
                category=TicketCategory.HUMAN_ESCALATION,
                description=reason,
                urgency=urgency,
                status=TicketStatus.ESCALATED,
            )

        queue_pos = random.randint(1, 4)
        est_minutes = 15 if urgency in (TicketUrgency.HIGH, TicketUrgency.CRITICAL) else 30

        return EscalationResult(
            ticket_id=ticket.id,
            ticket_number=ticket.ticket_number,
            status=TicketStatus.ESCALATED,
            queue_position=queue_pos,
            estimated_response_minutes=est_minutes,
            message=f"Conversation escalated to a human specialist. Ticket {ticket.ticket_number} is now ESCALATED.",
        )


def get_support_service(session: AsyncSession = Depends(get_db)) -> SupportService:
    """FastAPI dependency wiring AsyncSession -> SupportTicketRepository -> SupportService."""
    return SupportService(SupportTicketRepository(session))
