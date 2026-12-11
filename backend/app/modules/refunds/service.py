import math
from typing import List, Optional
from celery import group
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_tasks import send_email
from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import ResourceNotFound
from app.modules.auth.repository import AuthRepository
from app.modules.orders.enums import OrderStatus
from app.modules.orders.models import Order
from app.modules.refunds.models import Refund, RefundStatus
from app.modules.refunds.repository import RefundRepository
from app.modules.refunds.schemas import RefundDTO, RefundResult
from app.modules.refunds.stripe_simulator import simulate_stripe_refund


class RefundService:
    """Domain service for full-order refunds and manager approval workflow."""

    def __init__(self, repo: RefundRepository) -> None:
        self.repo = repo

    @staticmethod
    def to_dto(record: Refund) -> RefundDTO:
        order = record.__dict__.get("order")
        customer = order.__dict__.get("customer") if order is not None else None
        customer_name = (
            f"{customer.first_name} {customer.last_name}".strip() or customer.username
            if customer is not None
            else None
        )
        return RefundDTO(
            id=record.id,
            order_id=record.order_id,
            order_number=order.order_number if order is not None else None,
            customer_name=customer_name,
            amount=order.total_amount if order is not None else None,
            reason=record.reason,
            status=RefundStatus(record.status),
            approved_by=record.approved_by,
            rejection_reason=record.rejection_reason,
            auto_approved=record.auto_approved,
            stripe_refund_id=record.stripe_refund_id,
            stripe_status=record.stripe_status,
            created_at=record.created_at,
        )

    @staticmethod
    def _is_already_refunded(order: Order) -> bool:
        return order.status == OrderStatus.REFUNDED or any(
            r.status == RefundStatus.PROCESSED for r in (order.refunds or [])
        )

    @staticmethod
    def _has_pending_refund(order: Order) -> bool:
        return any(r.status == RefundStatus.PENDING_APPROVAL for r in (order.refunds or []))

    @staticmethod
    def _build_refund_status_email_args(
        customer_email: Optional[str],
        order: Order,
        refund: Refund,
        approved: bool,
    ) -> Optional[tuple[list[str], str, str]]:
        if not customer_email:
            return None
        currency_code = order.currency.value if hasattr(order.currency, "value") else str(order.currency)
        if approved:
            subject = f"Refund Processed for Order {order.order_number}"
            html = (
                "<h2>Refund Confirmation</h2>"
                f"<p>Your refund of <strong>{order.total_amount:.2f} {currency_code}</strong> "
                f"for order <strong>{order.order_number}</strong> has been processed successfully.</p>"
                f"<p><strong>Reason:</strong> {refund.reason}</p>"
                f"<p><strong>Reference:</strong> {refund.stripe_refund_id or refund.id}</p>"
            )
        else:
            subject = f"Refund Request Rejected for Order {order.order_number}"
            html = (
                "<h2>Refund Request Update</h2>"
                f"<p>Your refund request of <strong>{order.total_amount:.2f} {currency_code}</strong> "
                f"for order <strong>{order.order_number}</strong> was not approved.</p>"
                f"<p><strong>Reason:</strong> {refund.rejection_reason or 'No reason specified'}</p>"
            )
        return ([customer_email], subject, html)

    async def _send_refund_status_email(self, order: Order, refund: Refund, approved: bool) -> None:
        customer_email = await AuthRepository(self.repo.session).get_user_email(order.customer_id)
        payload = self._build_refund_status_email_args(customer_email, order, refund, approved)
        if payload:
            send_email.delay(*payload)

    async def list_refunds_for_order(self, order_id: str) -> List[RefundDTO]:
        order = await self.repo.get_order_by_id(order_id)
        if not order:
            raise ResourceNotFound(f"Order '{order_id}' not found.")
        refunds = await self.repo.list_by_order_id(order.id)
        return [self.to_dto(r) for r in refunds]

    async def list_pending_refunds(self) -> List[RefundDTO]:
        refunds = await self.repo.list_pending()
        return [self.to_dto(r) for r in refunds]

    async def _finalize_refund(
        self,
        order: Order,
        refund: Refund,
        approved_by: Optional[str],
        auto_approved: bool,
        message_prefix: str,
    ) -> RefundResult:
        if (
            not isinstance(order.total_amount, (int, float))
            or not math.isfinite(order.total_amount)
            or order.total_amount <= 0
            or self._is_already_refunded(order)
        ):
            return RefundResult(
                success=False,
                refund_id=refund.id,
                order_id=order.id,
                amount=order.total_amount,
                new_status=OrderStatus(order.status),
                refund_status=RefundStatus(refund.status),
                message="Order has already been refunded or has a zero total.",
                auto_approved=auto_approved,
                approved_by=approved_by,
            )

        currency_code = order.currency.value if hasattr(order.currency, "value") else str(order.currency)
        stripe_res = simulate_stripe_refund(
            order_id=order.id,
            amount=order.total_amount,
            currency=currency_code,
            reason=refund.reason,
        )

        refund.status = RefundStatus.PROCESSED
        refund.approved_by = approved_by
        refund.auto_approved = auto_approved
        refund.stripe_refund_id = stripe_res.id
        refund.stripe_status = stripe_res.status
        order.status = OrderStatus.REFUNDED

        refund = await self.repo.add_refund_and_update_order(refund, order)
        await self._send_refund_status_email(order, refund, approved=True)

        return RefundResult(
            success=True,
            refund_id=refund.id,
            order_id=order.id,
            amount=order.total_amount,
            new_status=OrderStatus(order.status),
            refund_status=RefundStatus.PROCESSED,
            message=f"{message_prefix} for order {order.order_number} (Stripe {stripe_res.id}).",
            auto_approved=auto_approved,
            approved_by=approved_by,
            stripe_refund_id=stripe_res.id,
            stripe_status=stripe_res.status,
        )

    async def _get_refund(self, refund_id: str) -> Refund:
        refund = await self.repo.get_by_id(refund_id)
        if not refund:
            raise ResourceNotFound(f"Refund '{refund_id}' not found.")
        return refund

    @staticmethod
    def _already_resolved_result(refund: Refund) -> RefundResult:
        return RefundResult(
            success=False,
            refund_id=refund.id,
            order_id=refund.order.id,
            amount=refund.order.total_amount,
            new_status=OrderStatus(refund.order.status),
            refund_status=RefundStatus(refund.status),
            message=f"Refund '{refund.id}' is already {refund.status.value}.",
            auto_approved=refund.auto_approved,
            approved_by=refund.approved_by,
            stripe_refund_id=refund.stripe_refund_id,
            stripe_status=refund.stripe_status,
        )

    async def execute_refund(
        self,
        order_id: str,
        reason: str,
        approved_by: Optional[str] = None,
        auto_approved: Optional[bool] = None,
    ) -> RefundResult:
        order = await self.repo.get_order_by_id(order_id)
        if not order:
            raise ResourceNotFound(f"Order '{order_id}' not found.")

        refund_amount = order.total_amount
        if isinstance(refund_amount, bool) or not isinstance(refund_amount, (int, float)) or not math.isfinite(refund_amount) or refund_amount <= 0:
            raise ValueError(f"Invalid order total amount for refund: {refund_amount!r}.")

        if self._is_already_refunded(order):
            return RefundResult(
                success=False,
                order_id=order.id,
                amount=refund_amount,
                new_status=OrderStatus(order.status),
                message="Order has already been refunded.",
                auto_approved=bool(auto_approved),
                approved_by=approved_by,
            )

        if self._has_pending_refund(order) and approved_by is None:
            return RefundResult(
                success=False,
                order_id=order.id,
                amount=refund_amount,
                new_status=OrderStatus(order.status),
                refund_status=RefundStatus.PENDING_APPROVAL,
                message="A refund request is already pending manager approval for this order.",
                auto_approved=False,
                approved_by=None,
            )

        exceeds_limit = refund_amount > settings.AUTO_APPROVE_REFUND_LIMIT
        if exceeds_limit and approved_by is None:
            pending_record = Refund(
                order_id=order.id,
                reason=reason,
                status=RefundStatus.PENDING_APPROVAL,
                approved_by=None,
                auto_approved=False,
            )
            pending_record = await self.repo.save_refund(pending_record)
            return RefundResult(
                success=True,
                refund_id=pending_record.id,
                order_id=order.id,
                amount=refund_amount,
                new_status=OrderStatus(order.status),
                refund_status=RefundStatus.PENDING_APPROVAL,
                message=(
                    f"Refund request of ${refund_amount:.2f} for order {order.order_number} exceeds the "
                    f"auto-approval limit and is pending manager approval."
                ),
                auto_approved=False,
                approved_by=None,
            )

        is_auto = (not exceeds_limit) if auto_approved is None else auto_approved
        refund_record = Refund(
            order_id=order.id,
            reason=reason,
        )
        return await self._finalize_refund(
            order=order,
            refund=refund_record,
            approved_by=approved_by,
            auto_approved=is_auto,
            message_prefix=f"Refund of ${refund_amount:.2f} processed successfully",
        )

    async def approve_refund(self, refund_id: str, manager_id: str) -> RefundResult:
        refund = await self._get_refund(refund_id)
        if refund.status != RefundStatus.PENDING_APPROVAL:
            return self._already_resolved_result(refund)
        return await self._finalize_refund(
            order=refund.order,
            refund=refund,
            approved_by=manager_id,
            auto_approved=False,
            message_prefix=f"Refund of ${refund.order.total_amount:.2f} approved by manager and processed",
        )

    async def reject_refund(
        self,
        refund_id: str,
        manager_id: str,
        denial_reason: str,
    ) -> RefundResult:
        refund = await self._get_refund(refund_id)
        if refund.status != RefundStatus.PENDING_APPROVAL:
            return self._already_resolved_result(refund)

        order = refund.order
        refund.status = RefundStatus.REJECTED
        refund.approved_by = manager_id
        refund.rejection_reason = denial_reason.strip()
        refund = await self.repo.save_refund(refund)
        await self._send_refund_status_email(order, refund, approved=False)

        return RefundResult(
            success=True,
            refund_id=refund.id,
            order_id=order.id,
            amount=order.total_amount,
            new_status=OrderStatus(order.status),
            refund_status=RefundStatus.REJECTED,
            message=f"Refund '{refund_id}' rejected by manager: {refund.rejection_reason}",
            auto_approved=False,
            approved_by=manager_id,
        )

    async def resolve_pending_refund_id(self, identifier: str) -> str:
        """Resolve either a refund UUID or an order ID/number (e.g. ORD-2089) to a pending refund ID."""
        cleaned = identifier.strip()
        by_refund = await self.repo.get_by_id(cleaned)
        if by_refund is not None and by_refund.status == RefundStatus.PENDING_APPROVAL:
            return by_refund.id
            
        by_order = await self.repo.get_pending_by_order_key(
            cleaned.upper() if cleaned.upper().startswith(settings.ORDER_NUMBER_PREFIX) else cleaned
        )
        if by_order is not None:
            return by_order.id
            
        raise ResourceNotFound(f"No pending refund found for '{cleaned}'.")

    def _apply_decision_without_commit(
        self,
        refund: Refund,
        manager_id: str,
        approved: bool,
        denial_reason: Optional[str] = None,
    ) -> RefundResult:
        """Apply an approval or rejection to Refund + Order in memory before committing."""
        if refund.status != RefundStatus.PENDING_APPROVAL:
            return self._already_resolved_result(refund)

        order = refund.order
        if approved:
            if (
                not isinstance(order.total_amount, (int, float))
                or not math.isfinite(order.total_amount)
                or order.total_amount <= 0
                or self._is_already_refunded(order)
            ):
                return RefundResult(
                    success=False,
                    refund_id=refund.id,
                    order_id=order.id,
                    amount=order.total_amount,
                    new_status=OrderStatus(order.status),
                    refund_status=RefundStatus(refund.status),
                    message="Order has already been refunded or has a zero total.",
                    auto_approved=False,
                    approved_by=manager_id,
                )

            currency_code = order.currency.value if hasattr(order.currency, "value") else str(order.currency)
            stripe_res = simulate_stripe_refund(
                order_id=order.id,
                amount=order.total_amount,
                currency=currency_code,
                reason=refund.reason,
            )
            refund.status = RefundStatus.PROCESSED
            refund.approved_by = manager_id
            refund.auto_approved = False
            refund.stripe_refund_id = stripe_res.id
            refund.stripe_status = stripe_res.status
            order.status = OrderStatus.REFUNDED
            return RefundResult(
                success=True,
                refund_id=refund.id,
                order_id=order.id,
                amount=order.total_amount,
                new_status=OrderStatus(order.status),
                refund_status=RefundStatus.PROCESSED,
                message=f"Refund of ${order.total_amount:.2f} approved by manager and processed for order {order.order_number} (Stripe {stripe_res.id}).",
                auto_approved=False,
                approved_by=manager_id,
                stripe_refund_id=stripe_res.id,
                stripe_status=stripe_res.status,
            )

        refund.status = RefundStatus.REJECTED
        refund.approved_by = manager_id
        refund.rejection_reason = (denial_reason or "Rejected in bulk by manager").strip()
        return RefundResult(
            success=True,
            refund_id=refund.id,
            order_id=order.id,
            amount=order.total_amount,
            new_status=OrderStatus(order.status),
            refund_status=RefundStatus.REJECTED,
            message=f"Refund '{refund.id}' rejected by manager: {refund.rejection_reason}",
            auto_approved=False,
            approved_by=manager_id,
        )

    async def bulk_decide_refunds(
        self,
        manager_id: str,
        approved: bool,
        identifiers: Optional[List[str]] = None,
        decide_all: bool = False,
        denial_reason: Optional[str] = None,
    ) -> dict:
        """Approve or reject multiple (or all) pending refunds in bulk with batch queries and one commit."""
        if decide_all:
            pending_refunds = await self.repo.list_pending()
            ordered_targets: List[tuple[str, Optional[Refund]]] = [(r.id, r) for r in pending_refunds]
        elif identifiers:
            pending_refunds = await self.repo.list_pending_by_refund_or_order_ids(identifiers)
            lookup: dict[str, Refund] = {}
            for r in pending_refunds:
                lookup[r.id] = r
                lookup[r.order_id] = r
                if r.order and r.order.order_number:
                    lookup[r.order.order_number.upper()] = r
            
            ordered_targets = []
            seen_refund_ids: set[str] = set()
            for raw_id in identifiers:
                cleaned = raw_id.strip()
                key = cleaned.upper() if cleaned.upper().startswith(settings.ORDER_NUMBER_PREFIX) else cleaned
                match = lookup.get(key)
                if match is not None and match.id in seen_refund_ids:
                    continue
                if match is not None:
                    seen_refund_ids.add(match.id)
                ordered_targets.append((raw_id, match))
        else:
            return {"processed_count": 0, "failed_count": 0, "results": []}

        results = []
        processed_count = 0
        failed_count = 0
        emails_to_send: List[tuple[Order, Refund]] = []

        for raw_id, refund in ordered_targets:
            if refund is None:
                failed_count += 1
                results.append({"identifier": raw_id, "success": False, "message": f"No pending refund found for '{raw_id}'."})
                continue

            res = self._apply_decision_without_commit(
                refund=refund,
                manager_id=manager_id,
                approved=approved,
                denial_reason=denial_reason,
            )
            if res.success:
                processed_count += 1
                emails_to_send.append((refund.order, refund))
            else:
                failed_count += 1
            results.append(res.model_dump(mode="json"))

        if emails_to_send:
            customer_emails = await AuthRepository(self.repo.session).get_user_emails(
                [order.customer_id for order, _ in emails_to_send]
            )
            await self.repo.session.commit()
            email_tasks = []
            for order, refund in emails_to_send:
                payload = self._build_refund_status_email_args(
                    customer_emails.get(order.customer_id),
                    order,
                    refund,
                    approved,
                )
                if payload:
                    email_tasks.append(send_email.s(*payload))
            if email_tasks:
                group(email_tasks).apply_async()

        return {
            "processed_count": processed_count,
            "failed_count": failed_count,
            "results": results,
        }


def get_refund_service(session: AsyncSession = Depends(get_db)) -> RefundService:
    """FastAPI dependency wiring AsyncSession -> RefundRepository -> RefundService."""
    return RefundService(RefundRepository(session))
