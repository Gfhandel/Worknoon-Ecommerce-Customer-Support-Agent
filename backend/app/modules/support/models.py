from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional
from uuid6 import uuid7
from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.config import settings
from app.core.database import Base
from app.modules.support.enums import TicketCategory, TicketStatus, TicketUrgency

if TYPE_CHECKING:
    from app.modules.auth.models import User


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid7()))
    ticket_number: Mapped[str] = mapped_column(
        String(32),
        unique=True,
        nullable=False,
        index=True,
        server_default=text(f"'{settings.TICKET_NUMBER_PREFIX}' || nextval('ticket_number_seq')::text"),
    )
    customer_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[TicketCategory] = mapped_column(
        SAEnum(TicketCategory, values_callable=lambda e: [m.value for m in e], native_enum=False, length=64),
        nullable=False,
        default=TicketCategory.GENERAL_SUPPORT,
    )
    description: Mapped[str] = mapped_column(String(2048), nullable=False)
    urgency: Mapped[TicketUrgency] = mapped_column(
        SAEnum(TicketUrgency, values_callable=lambda e: [m.value for m in e], native_enum=False, length=32),
        nullable=False,
        default=TicketUrgency.MEDIUM,
    )
    status: Mapped[TicketStatus] = mapped_column(
        SAEnum(TicketStatus, values_callable=lambda e: [m.value for m in e], native_enum=False, length=32),
        nullable=False,
        default=TicketStatus.OPEN,
    )
    assigned_to: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    customer: Mapped["User"] = relationship(foreign_keys=[customer_id], lazy="selectin")
