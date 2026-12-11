from datetime import datetime, timezone
from enum import Enum
from uuid6 import uuid7
from typing import TYPE_CHECKING, Optional
from sqlalchemy import Boolean, DateTime, Enum as SAEnum, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.modules.refunds.stripe_simulator import StripeRefundStatus

if TYPE_CHECKING:
    from app.modules.orders.models import Order


class RefundStatus(str, Enum):
    PENDING_APPROVAL = "PENDING_APPROVAL"
    PROCESSED = "PROCESSED"
    REJECTED = "REJECTED"


class Refund(Base):
    __tablename__ = "refunds"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid7()))
    order_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[RefundStatus] = mapped_column(
        SAEnum(RefundStatus, values_callable=lambda e: [m.value for m in e], native_enum=False, length=32),
        nullable=False,
        default=RefundStatus.PROCESSED,
        index=True,
    )
    approved_by: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    rejection_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    auto_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    stripe_refund_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    stripe_status: Mapped[Optional[StripeRefundStatus]] = mapped_column(
        SAEnum(StripeRefundStatus, values_callable=lambda e: [m.value for m in e], native_enum=False, length=32),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    order: Mapped["Order"] = relationship(back_populates="refunds")
