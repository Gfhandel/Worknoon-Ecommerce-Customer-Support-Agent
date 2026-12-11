from typing import List, Optional
from fastapi import APIRouter, Depends
from app.core.deps import SupportDeps, get_support_deps
from app.core.exceptions import RBACPermissionDenied
from app.modules.support.schemas import (
    CreateTicketRequest,
    EscalationRequest,
    EscalationResult,
    SupportTicketDTO,
    UpdateTicketStatusRequest,
)
from app.modules.support.service import SupportService, get_support_service

router = APIRouter(prefix="/support", tags=["Customer Support"], dependencies=[Depends(get_support_deps)])


@router.get("/tickets", response_model=List[SupportTicketDTO])
async def list_my_tickets(
    deps: SupportDeps = Depends(get_support_deps),
    service: SupportService = Depends(get_support_service),
):
    return await service.list_tickets_for_customer(customer_id=deps.user_id)


@router.get("/tickets/all", response_model=List[SupportTicketDTO])
async def list_all_tickets(
    customer_id: Optional[str] = None,
    deps: SupportDeps = Depends(get_support_deps),
    service: SupportService = Depends(get_support_service),
):
    if not deps.is_manager:
        raise RBACPermissionDenied("Manager role required to view all support tickets.")
    return await service.list_tickets_for_customer(customer_id=customer_id)


@router.post("/tickets", response_model=SupportTicketDTO)
async def create_ticket(
    payload: CreateTicketRequest,
    deps: SupportDeps = Depends(get_support_deps),
    service: SupportService = Depends(get_support_service),
):
    if deps.is_manager:
        raise RBACPermissionDenied("Admins/managers cannot create support tickets for themselves.")
    return await service.create_ticket(
        customer_id=deps.user_id,
        subject=payload.subject,
        category=payload.category,
        description=payload.description,
        urgency=payload.urgency,
    )


@router.patch("/tickets/{ticket_id}/status", response_model=SupportTicketDTO)
async def update_ticket_status(
    ticket_id: str,
    payload: UpdateTicketStatusRequest,
    deps: SupportDeps = Depends(get_support_deps),
    service: SupportService = Depends(get_support_service),
):
    if not deps.is_manager:
        raise RBACPermissionDenied("Manager role required to update support ticket status.")
    return await service.update_ticket_status(ticket_id=ticket_id, new_status=payload.status)


@router.post("/escalate", response_model=EscalationResult)
async def escalate(
    payload: EscalationRequest,
    deps: SupportDeps = Depends(get_support_deps),
    service: SupportService = Depends(get_support_service),
):
    if deps.is_manager:
        raise RBACPermissionDenied("Admins/managers cannot escalate support tickets for themselves.")
    return await service.escalate_to_human(
        customer_id=deps.user_id,
        reason=payload.reason,
        urgency=payload.urgency,
        ticket_id=payload.ticket_id,
    )
