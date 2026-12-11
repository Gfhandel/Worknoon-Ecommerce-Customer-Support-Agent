from datetime import date, datetime, timezone
import os
import secrets

if os.environ.get("RUN_LLM_EVALS") == "1":
    from app.core.config import settings
    if settings.has_gemini and not os.environ.get("GEMINI_API_KEY"):
        os.environ["GEMINI_API_KEY"] = settings.GEMINI_API_KEY
    if settings.has_groq and not os.environ.get("GROQ_API_KEY"):
        os.environ["GROQ_API_KEY"] = settings.GROQ_API_KEY
else:
    os.environ.setdefault("GEMINI_API_KEY", "test-gemini-api-key")

from typing import Dict, Tuple
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
import app.core.database as db_module
from app.main import app
import app.modules.auth.blocklist as blocklist_module
import app.modules.auth.dependencies as auth_deps_module
from app.modules.auth.enums import UserRole
from app.modules.auth.models import User
import app.modules.auth.service as auth_service_module
from app.modules.auth.utils import create_access_token, generate_passwd_hash
from app.modules.orders.enums import OrderCarrier, OrderStatus
from app.modules.orders.models import Order, OrderItem
from app.modules.products.models import Currency, Product
from app.modules.support.models import SupportTicket

TEST_DB_URL = os.environ.get("TEST_DATABASE_URL", "sqlite+aiosqlite:///./test_modules.db")
test_engine = create_async_engine(TEST_DB_URL, echo=False)
TestSessionLocal = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db
db_module.AsyncSessionLocal = TestSessionLocal
db_module.engine = test_engine
db_module.get_session = lambda: TestSessionLocal()

revoked_jtis: set[str] = set()
sent_emails: list[Tuple[list[str], str, str]] = []


class InMemoryTestBlocklist:
    async def add(self, jti: str, ttl_seconds: int | None = None) -> None:
        revoked_jtis.add(jti)

    async def contains(self, jti: str) -> bool:
        return jti in revoked_jtis


blocklist_module.TokenBlocklist = InMemoryTestBlocklist  # type: ignore[misc]
auth_deps_module.TokenBlocklist = InMemoryTestBlocklist  # type: ignore[misc]
auth_service_module.TokenBlocklist = InMemoryTestBlocklist  # type: ignore[misc]


def _capture_email(*args, **kwargs):
    recipients = args[0] if len(args) > 0 else kwargs.get("recipients", [])
    subject = args[1] if len(args) > 1 else kwargs.get("subject", "")
    body = args[2] if len(args) > 2 else kwargs.get("body", "")
    sent_emails.append((recipients, subject, body))


auth_service_module.send_email.delay = _capture_email  # type: ignore[method-assign]


async def seed_test_db() -> None:
    """Reset and seed the isolated SQLite test database for module tests/evals."""
    revoked_jtis.clear()
    sent_emails.clear()

    if test_engine.dialect.name == "sqlite":
        SupportTicket.__table__.c.ticket_number.server_default = None
        Order.__table__.c.order_number.server_default = None
        Order.__table__.c.tracking_number.server_default = None
        from sqlalchemy.schema import ColumnDefault
        if Order.__table__.c.order_number.default is None:
            Order.__table__.c.order_number.default = ColumnDefault(
                lambda: f"ORD-{secrets.randbelow(900000) + 100000}"
            )
        if Order.__table__.c.tracking_number.default is None:
            Order.__table__.c.tracking_number.default = ColumnDefault(
                lambda: f"FX-{secrets.token_hex(6).upper()}"
            )

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with TestSessionLocal() as session:
        now = datetime.now(timezone.utc)
        pw_hash = generate_passwd_hash("password123")
        session.add_all([
            User(
                id="usr_alice",
                username="alice",
                email="alice@techcorp.io",
                first_name="Alice",
                last_name="Johnson",
                role=UserRole.CUSTOMER,
                password_hash=pw_hash,
                verified_at=now,
            ),
            User(
                id="usr_carol",
                username="carol",
                email="carol.lead@techcorp.io",
                first_name="Carol",
                last_name="Martinez",
                role=UserRole.MANAGER,
                password_hash=pw_hash,
                verified_at=now,
            ),
            User(
                id="usr_suspended",
                username="suspended_user",
                email="suspended@techcorp.io",
                first_name="Sam",
                last_name="Suspended",
                role=UserRole.CUSTOMER,
                password_hash=pw_hash,
                verified_at=now,
                suspended_at=now,
            ),
        ])

        prod_kb = Product(
            id="prod_kb",
            sku="KB-RGB-01",
            slug="mechanical-keyboard-rgb",
            name="Mechanical Keyboard RGB",
            description="Tactile mechanical gaming keyboard.",
            price=69.50,
            currency=Currency.USD,
            stock_quantity=25,
        )
        prod_mn = Product(
            id="prod_mn",
            sku="MN-4K-144",
            slug="27-inch-4k-monitor",
            name="27-inch 4K Gaming Monitor",
            description="UHD 144Hz gaming display.",
            price=349.00,
            currency=Currency.USD,
            stock_quantity=10,
        )
        session.add_all([prod_kb, prod_mn])
        await session.flush()

        ord_1042 = Order(
            id="ord_1042_uuid",
            order_number="ORD-1042",
            customer_id="usr_alice",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-8931201948US",
            status=OrderStatus.DELIVERED,
            total_amount=69.50,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 2),
        )
        ord_2089 = Order(
            id="ord_2089_uuid",
            order_number="ORD-2089",
            customer_id="usr_alice",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-449102837190",
            status=OrderStatus.DELIVERED,
            total_amount=349.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 25),
        )
        ord_susp = Order(
            id="ord_susp_uuid",
            order_number="ORD-5000",
            customer_id="usr_suspended",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-SUSPENDED-1",
            status=OrderStatus.IN_TRANSIT,
            total_amount=69.50,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 10),
        )
        session.add_all([ord_1042, ord_2089, ord_susp])
        await session.flush()

        session.add_all([
            OrderItem(order_id=ord_1042.id, product_id=prod_kb.id, quantity=1, unit_price=69.50),
            OrderItem(order_id=ord_2089.id, product_id=prod_mn.id, quantity=1, unit_price=349.00),
            OrderItem(order_id=ord_susp.id, product_id=prod_kb.id, quantity=1, unit_price=69.50),
        ])
        await session.commit()


@pytest.fixture
async def seeded_db():
    await seed_test_db()
    yield TestSessionLocal


@pytest.fixture
async def client(seeded_db):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


def make_auth_headers(user_id: str, email: str, role: UserRole) -> Dict[str, str]:
    token = create_access_token(
        user_data={"email": email, "user_uid": user_id, "role": role.value}
    )
    return {"Authorization": f"Bearer {token}"}
