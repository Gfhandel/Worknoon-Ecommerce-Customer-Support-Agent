from datetime import datetime, timezone
from sqlalchemy import select
from app.core.database import get_session
from app.core.deps import UserRole
from app.modules.auth.models import User
from app.modules.auth.utils import generate_passwd_hash
from app.modules.products.models import Currency, Product


async def seed_database_if_empty() -> None:
    """Seed the manager account, 15 customers, and 15 products idempotently."""
    async with get_session() as session:
        now = datetime.now(timezone.utc)
        pw_hash = generate_passwd_hash("password123")

        # Seed Manager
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
                    password_hash=pw_hash,
                    verified_at=now,
                )
            )

        # Seed 15 Customers (all sharing password "password123")
        customer_specs = [
            ("usr_alice", "alice", "alice@techcorp.io", "Alice", "Johnson"),
            ("usr_bob", "bob", "bob@northstar.io", "Bob", "Williams"),
            ("usr_carol", "carol", "carol@techcorp.io", "Carol", "Martinez"),
            ("usr_david", "david", "david@globex.com", "David", "Brown"),
            ("usr_emma", "emma", "emma@initech.io", "Emma", "Wilson"),
            ("usr_frank", "frank", "frank@umbrella.co", "Frank", "Miller"),
            ("usr_grace", "grace", "grace@acme.org", "Grace", "Taylor"),
            ("usr_henry", "henry", "henry@starkind.io", "Henry", "Anderson"),
            ("usr_iris", "iris", "iris@waynecorp.com", "Iris", "Thomas"),
            ("usr_jack", "jack", "jack@oscorp.net", "Jack", "Moore"),
            ("usr_karen", "karen", "karen@cyberdyne.io", "Karen", "Jackson"),
            ("usr_liam", "liam", "liam@soylent.co", "Liam", "White"),
            ("usr_maya", "maya", "maya@tyrell.io", "Maya", "Harris"),
            ("usr_noah", "noah", "noah@weyland.com", "Noah", "Clark"),
            ("usr_olivia", "olivia", "olivia@aperture.org", "Olivia", "Lewis"),
        ]

        existing_emails = set(
            (
                await session.execute(
                    select(User.email).where(User.email.in_([c[2] for c in customer_specs]))
                )
            ).scalars()
        )

        new_customers = [
            User(
                id=uid,
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name,
                role=UserRole.CUSTOMER,
                password_hash=pw_hash,
                verified_at=now,
            )
            for uid, username, email, first_name, last_name in customer_specs
            if email not in existing_emails
        ]
        if new_customers:
            session.add_all(new_customers)

        # 3. Seed 15 Products
        created_ts = datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc)
        products = [
            Product(
                sku="KB-RGB-01",
                slug="mechanical-keyboard-rgb",
                name="Mechanical Keyboard RGB",
                description="Tactile mechanical gaming keyboard with per-key RGB lighting.",
                price=69.50,
                currency=Currency.USD,
                stock_quantity=42,
                created_at=created_ts,
            ),
            Product(
                sku="DP-EXT-01",
                slug="extended-desk-pad",
                name="Extended Desk Pad",
                description="Water-resistant stitched-edge XXL desk mat.",
                price=15.00,
                currency=Currency.USD,
                stock_quantity=120,
                created_at=created_ts,
            ),
            Product(
                sku="MN-4K-144",
                slug="27-inch-4k-144hz-gaming-monitor",
                name="27-inch 4K 144Hz Gaming Monitor",
                description="IPS 1ms UHD 144Hz HDR gaming display.",
                price=349.00,
                currency=Currency.USD,
                stock_quantity=15,
                created_at=created_ts,
            ),
            Product(
                sku="LP-PRO-32",
                slug="pro-ultra-laptop-32gb-ram",
                name="Pro Ultra Laptop 32GB RAM",
                description="16-inch workstation laptop with 32GB unified memory.",
                price=1299.00,
                currency=Currency.USD,
                stock_quantity=8,
                created_at=created_ts,
            ),
            Product(
                sku="DK-ERG-01",
                slug="ergonomic-standing-desk",
                name="Ergonomic Standing Desk",
                description="Dual-motor sit-stand desk frame with bamboo top.",
                price=450.00,
                currency=Currency.USD,
                stock_quantity=19,
                created_at=created_ts,
            ),
            Product(
                sku="MS-WLS-02",
                slug="wireless-ergonomic-mouse",
                name="Wireless Ergonomic Mouse",
                description="Multi-device Bluetooth and 2.4GHz ergonomic mouse with silent clicks.",
                price=49.99,
                currency=Currency.USD,
                stock_quantity=65,
                created_at=created_ts,
            ),
            Product(
                sku="DC-USB-11",
                slug="usb-c-11-in-1-docking-station",
                name="USB-C 11-in-1 Docking Station",
                description="Dual 4K HDMI, 100W PD charging, Gigabit Ethernet, and SD card hub.",
                price=89.00,
                currency=Currency.USD,
                stock_quantity=34,
                created_at=created_ts,
            ),
            Product(
                sku="WC-4K-PRO",
                slug="4k-autofocus-webcam-pro",
                name="4K Autofocus Webcam Pro",
                description="Ultra-HD streaming webcam with dual noise-canceling mics and privacy shutter.",
                price=119.00,
                currency=Currency.USD,
                stock_quantity=27,
                created_at=created_ts,
            ),
            Product(
                sku="HP-ANC-01",
                slug="wireless-anc-studio-headphones",
                name="Wireless ANC Studio Headphones",
                description="Over-ear active noise-canceling headphones with 40-hour battery life.",
                price=179.00,
                currency=Currency.USD,
                stock_quantity=30,
                created_at=created_ts,
            ),
            Product(
                sku="ST-ALU-01",
                slug="adjustable-aluminum-laptop-stand",
                name="Adjustable Aluminum Laptop Stand",
                description="Foldable ventilated riser stand compatible with 10 to 17-inch laptops.",
                price=34.50,
                currency=Currency.USD,
                stock_quantity=85,
                created_at=created_ts,
            ),
            Product(
                sku="LT-BAR-01",
                slug="asymmetrical-monitor-light-bar",
                name="Asymmetrical Monitor Light Bar",
                description="Glare-free screen task lamp with stepless color temperature control.",
                price=44.00,
                currency=Currency.USD,
                stock_quantity=50,
                created_at=created_ts,
            ),
            Product(
                sku="SD-NVME-2T",
                slug="portable-nvme-ssd-2tb",
                name="Portable NVMe SSD 2TB",
                description="Rugged USB 3.2 Gen 2 external solid-state drive up to 1050MB/s.",
                price=149.00,
                currency=Currency.USD,
                stock_quantity=22,
                created_at=created_ts,
            ),
            Product(
                sku="CH-MSH-01",
                slug="ergonomic-mesh-office-chair",
                name="Ergonomic Mesh Office Chair",
                description="Breathable high-back task chair with adjustable lumbar support and 4D armrests.",
                price=329.00,
                currency=Currency.USD,
                stock_quantity=12,
                created_at=created_ts,
            ),
            Product(
                sku="MC-USB-01",
                slug="cardioid-usb-condenser-microphone",
                name="Cardioid USB Condenser Microphone",
                description="Plug-and-play desktop podcast and call microphone with shock mount.",
                price=79.00,
                currency=Currency.USD,
                stock_quantity=38,
                created_at=created_ts,
            ),
            Product(
                sku="CB-TB4-2M",
                slug="braided-thunderbolt-4-cable-2m",
                name="Braided Thunderbolt 4 Cable 2m",
                description="40Gbps data transfer, 8K video support, and 240W fast-charging cable.",
                price=29.00,
                currency=Currency.USD,
                stock_quantity=95,
                created_at=created_ts,
            ),
        ]

        existing_skus = set(
            (
                await session.execute(
                    select(Product.sku).where(Product.sku.in_([p.sku for p in products]))
                )
            ).scalars()
        )
        new_products = [p for p in products if p.sku not in existing_skus]
        if new_products:
            session.add_all(new_products)

        await session.commit()