from typing import List, Optional
from pydantic_ai import RunContext
from pydantic_ai.exceptions import CallDeferred, ToolFailed
from pydantic_ai.toolsets import FunctionToolset

from app.core.database import get_session
from app.core.deps import SupportDeps
from app.modules.copilot.enums import DeferredWidget
from app.modules.support.enums import TicketCategory, TicketStatus, TicketUrgency
from app.modules.support.repository import SupportTicketRepository
from app.modules.support.service import SupportService


support_toolset = FunctionToolset[SupportDeps]()


@support_toolset.tool
async def create_support_ticket(
    ctx: RunContext[SupportDeps],
    subject: str,
    description: str,
    category: TicketCategory,
    urgency: TicketUrgency,
) -> dict:
    """Create a tracked customer support ticket for unresolved inquiries or product issues.

    Select the most appropriate `category` and `urgency` based on the customer's reported issue.

    Args:
        ctx: Execution context containing tenant_id and caller user_id.
        subject: Brief title describing the issue.
        description: Detailed explanation of the customer inquiry or problem.
        category: TicketCategory enum selected from the issue context.
        urgency: TicketUrgency enum ('LOW', 'MEDIUM', 'HIGH', or 'CRITICAL') based on severity.
    """
    if ctx.deps.is_manager:
        raise ToolFailed("Admins/managers cannot create support tickets for themselves.")
    async with get_session() as session:
        svc = SupportService(SupportTicketRepository(session))
        ticket = await svc.create_ticket(
            customer_id=ctx.deps.user_id,
            subject=subject,
            category=category,
            description=description,
            urgency=urgency,
        )
        return ticket.model_dump()


@support_toolset.tool
async def list_support_tickets(
    ctx: RunContext[SupportDeps],
    status: Optional[TicketStatus] = None,
) -> List[dict]:
    """List support tickets, optionally filtered by status.

    Managers see all customers' tickets; customers see only their own tickets.
    """
    async with get_session() as session:
        svc = SupportService(SupportTicketRepository(session))
        customer_id = None if ctx.deps.is_manager else ctx.deps.user_id
        tickets = await svc.list_tickets_for_customer(customer_id=customer_id, status=status)
        return [t.model_dump(mode="json") for t in tickets]


@support_toolset.tool
async def update_ticket_status(
    ctx: RunContext[SupportDeps],
    ticket_id: str,
    status: TicketStatus = TicketStatus.RESOLVED,
) -> dict:
    """Update or resolve a support ticket's status by ticket UUID or ticket number (e.g. 'TK-101').

    Only available to MANAGER/admin users. Defaults to resolving the ticket (`RESOLVED`).
    """
    if not ctx.deps.is_manager:
        raise ToolFailed("Manager role required to update support ticket status.")
    try:
        async with get_session() as session:
            svc = SupportService(SupportTicketRepository(session))
            updated = await svc.update_ticket_status(ticket_id=ticket_id, new_status=status)
            return updated.model_dump(mode="json")
    except Exception as exc:
        raise ToolFailed(f"Could not update ticket '{ticket_id}': {exc}") from exc


@support_toolset.tool
async def request_human_escalation(
    ctx: RunContext[SupportDeps],
    reason: str,
    urgency: TicketUrgency = TicketUrgency.HIGH,
    ticket_id: Optional[str] = None,
) -> dict:
    """Escalate the current interaction or an existing support ticket to a human support specialist.

    Use this when the customer asks to speak with a human or manager, or when an issue
    cannot be resolved with automated policies.

    Args:
        ctx: Execution context containing caller user_id and role.
        reason: Explanation of why human handover is required.
        urgency: TicketUrgency enum ('MEDIUM', 'HIGH', or 'CRITICAL').
        ticket_id: Optional existing ticket UUID or ticket number (e.g. 'TK-101') to escalate.
    """
    if ctx.deps.is_manager:
        raise ToolFailed("Admins/managers cannot escalate support tickets for themselves.")
    try:
        async with get_session() as session:
            svc = SupportService(SupportTicketRepository(session))
            res = await svc.escalate_to_human(
                customer_id=ctx.deps.user_id,
                reason=reason,
                urgency=urgency,
                ticket_id=ticket_id,
            )
            return res.model_dump()
    except Exception as exc:
        raise ToolFailed(f"Could not escalate ticket: {str(exc)}")


@support_toolset.tool
async def request_refund_details_form(
    ctx: RunContext[SupportDeps],
    order_id: str,
    fields: Optional[List[str]] = None,
) -> dict:
    """Request detailed return/refund information by presenting an interactive form to the user.

    This invokes a CallDeferred action so the frontend dynamically renders a structured form widget.

    Args:
        ctx: Execution context containing tenant_id.
        order_id: The target order ID (e.g. ORD-2089).
        fields: Required fields to collect from the customer (e.g. ['item_condition', 'refund_reason', 'damage_photos_attached']).
    """
    requested_fields = fields or ["item_condition", "refund_reason", "damage_photos_attached"]

    raise CallDeferred(
        metadata={
            "widget": DeferredWidget.REFUND_DETAILS_FORM.value,
            "order_id": order_id,
            "fields": requested_fields,
            "instructions": f"Please fill in the required return details for {order_id} to continue.",
        }
    )
