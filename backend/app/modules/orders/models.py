from datetime import date, datetime, timezone
from uuid6 import uuid7
from typing import TYPE_CHECKING, List
from sqlalchemy import Date, DateTime, Enum as SAEnum, Float, ForeignKey, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.config import settings
from app.core.database import Base
from app.modules.orders.enums import OrderCarrier, OrderStatus
from app.modules.products.models import Currency

if TYPE_CHECKING:
    from app.modules.auth.models import User
    from app.modules.products.models import Product
    from app.modules.refunds.models import Refund


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid7()))
    order_number: Mapped[str] = mapped_column(
        String(32),
        unique=True,
        nullable=False,
        index=True,
        server_default=text(f"'{settings.ORDER_NUMBER_PREFIX}' || nextval('order_number_seq')::text"),
    )
    customer_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    carrier: Mapped[OrderCarrier] = mapped_column(
        SAEnum(OrderCarrier, values_callable=lambda e: [m.value for m in e], native_enum=False, length=32),
        nullable=False,
    )
    # Shipping carrier parcel tracking number (e.g. FedEx/UPS/DHL), distinct from store order_number
    tracking_number: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
        index=True,
        server_default=text(f"'{settings.TRACKING_NUMBER_PREFIX}' || nextval('tracking_number_seq')::text"),
    )
    status: Mapped[OrderStatus] = mapped_column(
        SAEnum(OrderStatus, values_callable=lambda e: [m.value for m in e], native_enum=False, length=32),
        default=OrderStatus.PROCESSING,
        nullable=False,
    )
    total_amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[Currency] = mapped_column(
        SAEnum(Currency, values_callable=lambda e: [m.value for m in e], native_enum=False, length=8),
        nullable=False,
    )
    estimated_delivery: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    items: Mapped[List["OrderItem"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    refunds: Mapped[List["Refund"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    customer: Mapped["User"] = relationship(lazy="selectin")


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid7()))
    order_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)

    order: Mapped["Order"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship(lazy="selectin")
