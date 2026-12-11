from datetime import datetime, timezone
from sqlalchemy import func, select
from app.core.database import get_session
from app.core.deps import UserRole
from app.modules.auth.models import User
from app.modules.auth.utils import generate_passwd_hash
from app.modules.products.models import Currency, Product


async def seed_database_if_empty() -> None:
    """Seed the manager account and product catalog idempotently."""
    async with get_session() as session:
        now = datetime.now(timezone.utc)

        existing_manager = (
            await session.execute(select(User).where(User.email == "manager@manager.com"))
        ).scalar_one_or_none()

        if existing_manager is None:
            session.add(
                User(
                    id="usr_manager",
                    username="manager",
                    email="manager@manager.com",
                    first_name="Store",
                    last_name="Manager",
                    role=UserRole.MANAGER,
                    password_hash=generate_passwd_hash("password123"),
                    verified_at=now,
                )
            )

        product_count = (await session.execute(select(func.count(Product.id)))).scalar() or 0
        if product_count == 0:
            products = [
                Product(
                    sku="KB-RGB-01",
                    slug="mechanical-keyboard-rgb",
                    name="Mechanical Keyboard RGB",
                    description="Tactile mechanical gaming keyboard with per-key RGB lighting.",
                    price=69.50,
                    currency=Currency.USD,
                    stock_quantity=42,
                    created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
                ),
                Product(
                    sku="DP-EXT-01",
                    slug="extended-desk-pad",
                    name="Extended Desk Pad",
                    description="Water-resistant stitched-edge XXL desk mat.",
                    price=15.00,
                    currency=Currency.USD,
                    stock_quantity=120,
                    created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
                ),
                Product(
                    sku="MN-4K-144",
                    slug="27-inch-4k-144hz-gaming-monitor",
                    name="27-inch 4K 144Hz Gaming Monitor",
                    description="IPS 1ms UHD 144Hz HDR gaming display.",
                    price=349.00,
                    currency=Currency.USD,
                    stock_quantity=15,
                    created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
                ),
                Product(
                    sku="LP-PRO-32",
                    slug="pro-ultra-laptop-32gb-ram",
                    name="Pro Ultra Laptop 32GB RAM",
                    description="16-inch workstation laptop with 32GB unified memory.",
                    price=1299.00,
                    currency=Currency.USD,
                    stock_quantity=8,
                    created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
                ),
                Product(
                    sku="DK-ERG-01",
                    slug="ergonomic-standing-desk",
                    name="Ergonomic Standing Desk",
                    description="Dual-motor sit-stand desk frame with bamboo top.",
                    price=450.00,
                    currency=Currency.USD,
                    stock_quantity=19,
                    created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
                ),
            ]
            session.add_all(products)

        await session.commit()
