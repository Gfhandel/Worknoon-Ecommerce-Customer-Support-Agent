import hashlib
from datetime import date, datetime, timezone
from sqlalchemy import func, select
from app.core.database import get_session
from app.core.deps import UserRole
from app.modules.auth.models import User
from app.modules.auth.utils import generate_passwd_hash
from app.modules.knowledge_base.models import KBActiveVersion, KBChunk, KBDocument
from app.modules.orders.models import Order, OrderCarrier, OrderItem, OrderStatus
from app.modules.products.models import Currency, Product
from app.modules.support.enums import TicketCategory, TicketStatus, TicketUrgency
from app.modules.support.models import SupportTicket


async def seed_database_if_empty() -> None:
    """Populate initial e-commerce dummy data if the database is empty."""
    async with get_session() as session:
        order_count_stmt = select(func.count(Order.id))
        order_count = (await session.execute(order_count_stmt)).scalar() or 0
        if order_count > 0:
            return

        now = datetime.now(timezone.utc)
        demo_password_hash = generate_passwd_hash("password123")
        users = [
            User(
                id="usr_alice",
                username="alice",
                email="alice@techcorp.io",
                first_name="Alice",
                last_name="Johnson",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_bob",
                username="bob",
                email="bob@acme.org",
                first_name="Bob",
                last_name="Smith",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="manager",
                username="manager",
                email="manager@manager.com",
                first_name="App",
                last_name="Manager",
                role=UserRole.MANAGER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_david",
                username="david",
                email="david@globex.com",
                first_name="David",
                last_name="Brown",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_emma",
                username="emma",
                email="emma@initech.io",
                first_name="Emma",
                last_name="Wilson",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_frank",
                username="frank",
                email="frank@umbrella.co",
                first_name="Frank",
                last_name="Miller",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_grace",
                username="grace",
                email="grace@starkind.io",
                first_name="Grace",
                last_name="Taylor",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_henry",
                username="henry",
                email="henry@waynecorp.com",
                first_name="Henry",
                last_name="Anderson",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_iris",
                username="iris",
                email="iris@oscorp.net",
                first_name="Iris",
                last_name="Thomas",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_jack",
                username="jack",
                email="jack@cyberdyne.io",
                first_name="Jack",
                last_name="Moore",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_karen",
                username="karen",
                email="karen@soylent.co",
                first_name="Karen",
                last_name="Jackson",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_liam",
                username="liam",
                email="liam@tyrell.io",
                first_name="Liam",
                last_name="White",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_maya",
                username="maya",
                email="maya@weyland.com",
                first_name="Maya",
                last_name="Harris",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_noah",
                username="noah",
                email="noah@aperture.org",
                first_name="Noah",
                last_name="Clark",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
            User(
                id="usr_olivia",
                username="olivia",
                email="olivia@blackmesa.io",
                first_name="Olivia",
                last_name="Lewis",
                role=UserRole.CUSTOMER,
                password_hash=demo_password_hash,
                verified_at=now,
            ),
        ]
        for u in users:
            session.add(u)

        prod_kb = Product(
            sku="KB-RGB-01",
            slug="mechanical-keyboard-rgb",
            name="Mechanical Keyboard RGB",
            description="Tactile mechanical gaming keyboard with per-key RGB lighting.",
            price=69.50,
            currency=Currency.USD,
            stock_quantity=42,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        prod_dp = Product(
            sku="DP-EXT-01",
            slug="extended-desk-pad",
            name="Extended Desk Pad",
            description="Water-resistant stitched-edge XXL desk mat.",
            price=15.00,
            currency=Currency.USD,
            stock_quantity=120,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        prod_mn = Product(
            sku="MN-4K-144",
            slug="27-inch-4k-144hz-gaming-monitor",
            name="27-inch 4K 144Hz Gaming Monitor",
            description="IPS 1ms UHD 144Hz HDR gaming display.",
            price=349.00,
            currency=Currency.USD,
            stock_quantity=15,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        prod_lp = Product(
            sku="LP-PRO-32",
            slug="pro-ultra-laptop-32gb-ram",
            name="Pro Ultra Laptop 32GB RAM",
            description="16-inch workstation laptop with 32GB unified memory.",
            price=1299.00,
            currency=Currency.USD,
            stock_quantity=8,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        prod_dk = Product(
            sku="DK-ERG-01",
            slug="ergonomic-standing-desk",
            name="Ergonomic Standing Desk",
            description="Dual-motor sit-stand desk frame with bamboo top.",
            price=450.00,
            currency=Currency.USD,
            stock_quantity=19,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        prod_ms = Product(
            sku="MS-WLS-02",
            slug="wireless-ergonomic-mouse",
            name="Wireless Ergonomic Mouse",
            description="Multi-device Bluetooth and 2.4GHz ergonomic mouse with silent clicks.",
            price=49.99,
            currency=Currency.USD,
            stock_quantity=65,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        prod_dc = Product(
            sku="DC-USB-11",
            slug="usb-c-11-in-1-docking-station",
            name="USB-C 11-in-1 Docking Station",
            description="Dual 4K HDMI, 100W PD charging, Gigabit Ethernet, and SD card hub.",
            price=89.00,
            currency=Currency.USD,
            stock_quantity=34,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        prod_wc = Product(
            sku="WC-4K-PRO",
            slug="4k-autofocus-webcam-pro",
            name="4K Autofocus Webcam Pro",
            description="Ultra-HD streaming webcam with dual noise-canceling mics and privacy shutter.",
            price=119.00,
            currency=Currency.USD,
            stock_quantity=27,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        prod_hp = Product(
            sku="HP-ANC-01",
            slug="wireless-anc-studio-headphones",
            name="Wireless ANC Studio Headphones",
            description="Over-ear active noise-canceling headphones with 40-hour battery life.",
            price=179.00,
            currency=Currency.USD,
            stock_quantity=30,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        prod_st = Product(
            sku="ST-ALU-01",
            slug="adjustable-aluminum-laptop-stand",
            name="Adjustable Aluminum Laptop Stand",
            description="Foldable ventilated riser stand compatible with 10 to 17-inch laptops.",
            price=34.50,
            currency=Currency.USD,
            stock_quantity=85,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        prod_lt = Product(
            sku="LT-BAR-01",
            slug="asymmetrical-monitor-light-bar",
            name="Asymmetrical Monitor Light Bar",
            description="Glare-free screen task lamp with stepless color temperature control.",
            price=44.00,
            currency=Currency.USD,
            stock_quantity=50,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        prod_sd = Product(
            sku="SD-NVME-2T",
            slug="portable-nvme-ssd-2tb",
            name="Portable NVMe SSD 2TB",
            description="Rugged USB 3.2 Gen 2 external solid-state drive up to 1050MB/s.",
            price=149.00,
            currency=Currency.USD,
            stock_quantity=22,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        prod_ch = Product(
            sku="CH-MSH-01",
            slug="ergonomic-mesh-office-chair",
            name="Ergonomic Mesh Office Chair",
            description="Breathable high-back task chair with adjustable lumbar support and 4D armrests.",
            price=329.00,
            currency=Currency.USD,
            stock_quantity=12,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        prod_mc = Product(
            sku="MC-USB-01",
            slug="cardioid-usb-condenser-microphone",
            name="Cardioid USB Condenser Microphone",
            description="Plug-and-play desktop podcast and call microphone with shock mount.",
            price=79.00,
            currency=Currency.USD,
            stock_quantity=38,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        prod_cb = Product(
            sku="CB-TB4-2M",
            slug="braided-thunderbolt-4-cable-2m",
            name="Braided Thunderbolt 4 Cable 2m",
            description="40Gbps data transfer, 8K video support, and 240W fast-charging cable.",
            price=29.00,
            currency=Currency.USD,
            stock_quantity=95,
            created_at=datetime(2026, 11, 1, 10, 0, 0, tzinfo=timezone.utc),
        )
        session.add_all([
            prod_kb,
            prod_dp,
            prod_mn,
            prod_lp,
            prod_dk,
            prod_ms,
            prod_dc,
            prod_wc,
            prod_hp,
            prod_st,
            prod_lt,
            prod_sd,
            prod_ch,
            prod_mc,
            prod_cb,
        ])
        await session.flush()

        # Alice (3 orders)
        ord_1042 = Order(
            order_number="ORD-1042",
            customer_id="usr_alice",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-8931201948US",
            status=OrderStatus.IN_TRANSIT,
            total_amount=84.50,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 2),
            created_at=datetime(2026, 11, 20, 10, 20, 0, tzinfo=timezone.utc),
        )
        ord_2089 = Order(
            order_number="ORD-2089",
            customer_id="usr_alice",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-449102837190",
            status=OrderStatus.DELIVERED,
            total_amount=378.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 25),
            created_at=datetime(2026, 11, 22, 14, 50, 0, tzinfo=timezone.utc),
        )
        ord_2103 = Order(
            order_number="ORD-2103",
            customer_id="usr_alice",
            carrier=OrderCarrier.DHL,
            tracking_number="DHL-449102831",
            status=OrderStatus.DELIVERED,
            total_amount=213.50,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 28),
            created_at=datetime(2026, 11, 25, 16, 10, 0, tzinfo=timezone.utc),
        )

        # Bob (3 orders)
        ord_3011 = Order(
            order_number="ORD-3011",
            customer_id="usr_bob",
            carrier=OrderCarrier.DHL,
            tracking_number="DHL-992104812",
            status=OrderStatus.PROCESSING,
            total_amount=1348.99,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 5),
            created_at=datetime(2026, 11, 24, 9, 25, 0, tzinfo=timezone.utc),
        )
        ord_3012 = Order(
            order_number="ORD-3012",
            customer_id="usr_bob",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-992104813US",
            status=OrderStatus.DELIVERED,
            total_amount=238.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 27),
            created_at=datetime(2026, 11, 23, 11, 15, 0, tzinfo=timezone.utc),
        )
        ord_3013 = Order(
            order_number="ORD-3013",
            customer_id="usr_bob",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-992104814901",
            status=OrderStatus.IN_TRANSIT,
            total_amount=198.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 4),
            created_at=datetime(2026, 11, 29, 14, 40, 0, tzinfo=timezone.utc),
        )

        # David (3 orders)
        ord_9001 = Order(
            order_number="ORD-9001",
            customer_id="usr_david",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-7710293847US",
            status=OrderStatus.DELIVERED,
            total_amount=494.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 25),
            created_at=datetime(2026, 11, 25, 12, 5, 0, tzinfo=timezone.utc),
        )
        ord_9002 = Order(
            order_number="ORD-9002",
            customer_id="usr_david",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-771029384802",
            status=OrderStatus.DELIVERED,
            total_amount=344.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 29),
            created_at=datetime(2026, 11, 26, 8, 30, 0, tzinfo=timezone.utc),
        )
        ord_9003 = Order(
            order_number="ORD-9003",
            customer_id="usr_david",
            carrier=OrderCarrier.DHL,
            tracking_number="DHL-771029384",
            status=OrderStatus.IN_TRANSIT,
            total_amount=119.49,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 6),
            created_at=datetime(2026, 12, 1, 15, 20, 0, tzinfo=timezone.utc),
        )

        # Emma (3 orders)
        ord_4001 = Order(
            order_number="ORD-4001",
            customer_id="usr_emma",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-510293847101",
            status=OrderStatus.DELIVERED,
            total_amount=393.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 24),
            created_at=datetime(2026, 11, 20, 9, 10, 0, tzinfo=timezone.utc),
        )
        ord_4002 = Order(
            order_number="ORD-4002",
            customer_id="usr_emma",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-5102938472US",
            status=OrderStatus.IN_TRANSIT,
            total_amount=258.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 5),
            created_at=datetime(2026, 11, 30, 13, 45, 0, tzinfo=timezone.utc),
        )
        ord_4003 = Order(
            order_number="ORD-4003",
            customer_id="usr_emma",
            carrier=OrderCarrier.DHL,
            tracking_number="DHL-510293847",
            status=OrderStatus.PROCESSING,
            total_amount=63.50,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 9),
            created_at=datetime(2026, 12, 4, 17, 0, 0, tzinfo=timezone.utc),
        )

        # Frank (3 orders)
        ord_4101 = Order(
            order_number="ORD-4101",
            customer_id="usr_frank",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-6102938471US",
            status=OrderStatus.DELIVERED,
            total_amount=1388.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 26),
            created_at=datetime(2026, 11, 21, 10, 0, 0, tzinfo=timezone.utc),
        )
        ord_4102 = Order(
            order_number="ORD-4102",
            customer_id="usr_frank",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-610293847202",
            status=OrderStatus.DELIVERED,
            total_amount=178.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 30),
            created_at=datetime(2026, 11, 26, 14, 20, 0, tzinfo=timezone.utc),
        )
        ord_4103 = Order(
            order_number="ORD-4103",
            customer_id="usr_frank",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-6102938473US",
            status=OrderStatus.IN_TRANSIT,
            total_amount=298.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 7),
            created_at=datetime(2026, 12, 2, 11, 30, 0, tzinfo=timezone.utc),
        )

        # Grace (3 orders)
        ord_4201 = Order(
            order_number="ORD-4201",
            customer_id="usr_grace",
            carrier=OrderCarrier.DHL,
            tracking_number="DHL-620293847",
            status=OrderStatus.DELIVERED,
            total_amount=779.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 25),
            created_at=datetime(2026, 11, 19, 16, 40, 0, tzinfo=timezone.utc),
        )
        ord_4202 = Order(
            order_number="ORD-4202",
            customer_id="usr_grace",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-620293847202",
            status=OrderStatus.IN_TRANSIT,
            total_amount=84.50,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 5),
            created_at=datetime(2026, 12, 1, 9, 50, 0, tzinfo=timezone.utc),
        )
        ord_4203 = Order(
            order_number="ORD-4203",
            customer_id="usr_grace",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-6202938473US",
            status=OrderStatus.PROCESSING,
            total_amount=78.50,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 10),
            created_at=datetime(2026, 12, 5, 12, 15, 0, tzinfo=timezone.utc),
        )

        # Henry (3 orders)
        ord_4301 = Order(
            order_number="ORD-4301",
            customer_id="usr_henry",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-6302938471US",
            status=OrderStatus.DELIVERED,
            total_amount=438.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 27),
            created_at=datetime(2026, 11, 22, 11, 5, 0, tzinfo=timezone.utc),
        )
        ord_4302 = Order(
            order_number="ORD-4302",
            customer_id="usr_henry",
            carrier=OrderCarrier.DHL,
            tracking_number="DHL-630293847",
            status=OrderStatus.DELIVERED,
            total_amount=64.99,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 1),
            created_at=datetime(2026, 11, 27, 15, 30, 0, tzinfo=timezone.utc),
        )
        ord_4303 = Order(
            order_number="ORD-4303",
            customer_id="usr_henry",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-630293847303",
            status=OrderStatus.IN_TRANSIT,
            total_amount=328.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 8),
            created_at=datetime(2026, 12, 3, 10, 45, 0, tzinfo=timezone.utc),
        )

        # Iris (3 orders)
        ord_4401 = Order(
            order_number="ORD-4401",
            customer_id="usr_iris",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-640293847101",
            status=OrderStatus.DELIVERED,
            total_amount=198.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 26),
            created_at=datetime(2026, 11, 21, 14, 10, 0, tzinfo=timezone.utc),
        )
        ord_4402 = Order(
            order_number="ORD-4402",
            customer_id="usr_iris",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-6402938472US",
            status=OrderStatus.IN_TRANSIT,
            total_amount=1333.50,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 6),
            created_at=datetime(2026, 12, 1, 16, 25, 0, tzinfo=timezone.utc),
        )
        ord_4403 = Order(
            order_number="ORD-4403",
            customer_id="usr_iris",
            carrier=OrderCarrier.DHL,
            tracking_number="DHL-640293847",
            status=OrderStatus.PROCESSING,
            total_amount=73.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 11),
            created_at=datetime(2026, 12, 6, 9, 0, 0, tzinfo=timezone.utc),
        )

        # Jack (3 orders)
        ord_4501 = Order(
            order_number="ORD-4501",
            customer_id="usr_jack",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-6502938471US",
            status=OrderStatus.DELIVERED,
            total_amount=779.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 28),
            created_at=datetime(2026, 11, 23, 12, 35, 0, tzinfo=timezone.utc),
        )
        ord_4502 = Order(
            order_number="ORD-4502",
            customer_id="usr_jack",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-650293847202",
            status=OrderStatus.DELIVERED,
            total_amount=119.49,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 2),
            created_at=datetime(2026, 11, 28, 10, 15, 0, tzinfo=timezone.utc),
        )
        ord_4503 = Order(
            order_number="ORD-4503",
            customer_id="usr_jack",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-6502938473US",
            status=OrderStatus.IN_TRANSIT,
            total_amount=238.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 8),
            created_at=datetime(2026, 12, 3, 14, 50, 0, tzinfo=timezone.utc),
        )

        # Karen (3 orders)
        ord_4601 = Order(
            order_number="ORD-4601",
            customer_id="usr_karen",
            carrier=OrderCarrier.DHL,
            tracking_number="DHL-660293847",
            status=OrderStatus.DELIVERED,
            total_amount=194.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 25),
            created_at=datetime(2026, 11, 20, 13, 20, 0, tzinfo=timezone.utc),
        )
        ord_4602 = Order(
            order_number="ORD-4602",
            customer_id="usr_karen",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-6602938472US",
            status=OrderStatus.IN_TRANSIT,
            total_amount=378.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 6),
            created_at=datetime(2026, 12, 1, 11, 40, 0, tzinfo=timezone.utc),
        )
        ord_4603 = Order(
            order_number="ORD-4603",
            customer_id="usr_karen",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-660293847303",
            status=OrderStatus.PROCESSING,
            total_amount=163.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 11),
            created_at=datetime(2026, 12, 6, 15, 10, 0, tzinfo=timezone.utc),
        )

        # Liam (3 orders)
        ord_4701 = Order(
            order_number="ORD-4701",
            customer_id="usr_liam",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-670293847101",
            status=OrderStatus.DELIVERED,
            total_amount=228.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 27),
            created_at=datetime(2026, 11, 22, 16, 0, 0, tzinfo=timezone.utc),
        )
        ord_4702 = Order(
            order_number="ORD-4702",
            customer_id="usr_liam",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-6702938472US",
            status=OrderStatus.DELIVERED,
            total_amount=84.49,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 1),
            created_at=datetime(2026, 11, 27, 9, 30, 0, tzinfo=timezone.utc),
        )
        ord_4703 = Order(
            order_number="ORD-4703",
            customer_id="usr_liam",
            carrier=OrderCarrier.DHL,
            tracking_number="DHL-670293847",
            status=OrderStatus.IN_TRANSIT,
            total_amount=1478.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 9),
            created_at=datetime(2026, 12, 4, 13, 15, 0, tzinfo=timezone.utc),
        )

        # Maya (3 orders)
        ord_4801 = Order(
            order_number="ORD-4801",
            customer_id="usr_maya",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-6802938471US",
            status=OrderStatus.DELIVERED,
            total_amount=494.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 26),
            created_at=datetime(2026, 11, 21, 8, 45, 0, tzinfo=timezone.utc),
        )
        ord_4802 = Order(
            order_number="ORD-4802",
            customer_id="usr_maya",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-680293847202",
            status=OrderStatus.IN_TRANSIT,
            total_amount=104.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 7),
            created_at=datetime(2026, 12, 2, 12, 50, 0, tzinfo=timezone.utc),
        )
        ord_4803 = Order(
            order_number="ORD-4803",
            customer_id="usr_maya",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-6802938473US",
            status=OrderStatus.PROCESSING,
            total_amount=118.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 12),
            created_at=datetime(2026, 12, 7, 10, 25, 0, tzinfo=timezone.utc),
        )

        # Noah (3 orders)
        ord_4901 = Order(
            order_number="ORD-4901",
            customer_id="usr_noah",
            carrier=OrderCarrier.DHL,
            tracking_number="DHL-690293847",
            status=OrderStatus.DELIVERED,
            total_amount=344.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 28),
            created_at=datetime(2026, 11, 23, 15, 5, 0, tzinfo=timezone.utc),
        )
        ord_4902 = Order(
            order_number="ORD-4902",
            customer_id="usr_noah",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-6902938472US",
            status=OrderStatus.DELIVERED,
            total_amount=198.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 2),
            created_at=datetime(2026, 11, 28, 11, 20, 0, tzinfo=timezone.utc),
        )
        ord_4903 = Order(
            order_number="ORD-4903",
            customer_id="usr_noah",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-690293847303",
            status=OrderStatus.IN_TRANSIT,
            total_amount=398.99,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 9),
            created_at=datetime(2026, 12, 4, 16, 35, 0, tzinfo=timezone.utc),
        )

        # Olivia (3 orders)
        ord_5001 = Order(
            order_number="ORD-5001",
            customer_id="usr_olivia",
            carrier=OrderCarrier.UPS,
            tracking_number="UPS-700293847101",
            status=OrderStatus.DELIVERED,
            total_amount=328.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 11, 29),
            created_at=datetime(2026, 11, 24, 10, 40, 0, tzinfo=timezone.utc),
        )
        ord_5002 = Order(
            order_number="ORD-5002",
            customer_id="usr_olivia",
            carrier=OrderCarrier.DHL,
            tracking_number="DHL-700293847",
            status=OrderStatus.IN_TRANSIT,
            total_amount=133.00,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 7),
            created_at=datetime(2026, 12, 2, 14, 15, 0, tzinfo=timezone.utc),
        )
        ord_5003 = Order(
            order_number="ORD-5003",
            customer_id="usr_olivia",
            carrier=OrderCarrier.FEDEX,
            tracking_number="FX-7002938473US",
            status=OrderStatus.PROCESSING,
            total_amount=98.50,
            currency=Currency.USD,
            estimated_delivery=date(2026, 12, 12),
            created_at=datetime(2026, 12, 7, 17, 30, 0, tzinfo=timezone.utc),
        )

        session.add_all([
            ord_1042, ord_2089, ord_2103,
            ord_3011, ord_3012, ord_3013,
            ord_9001, ord_9002, ord_9003,
            ord_4001, ord_4002, ord_4003,
            ord_4101, ord_4102, ord_4103,
            ord_4201, ord_4202, ord_4203,
            ord_4301, ord_4302, ord_4303,
            ord_4401, ord_4402, ord_4403,
            ord_4501, ord_4502, ord_4503,
            ord_4601, ord_4602, ord_4603,
            ord_4701, ord_4702, ord_4703,
            ord_4801, ord_4802, ord_4803,
            ord_4901, ord_4902, ord_4903,
            ord_5001, ord_5002, ord_5003,
        ])
        await session.flush()

        order_items = [
            # Alice
            OrderItem(order_id=ord_1042.id, product_id=prod_kb.id, quantity=1, unit_price=69.50),
            OrderItem(order_id=ord_1042.id, product_id=prod_dp.id, quantity=1, unit_price=15.00),
            OrderItem(order_id=ord_2089.id, product_id=prod_mn.id, quantity=1, unit_price=349.00),
            OrderItem(order_id=ord_2089.id, product_id=prod_cb.id, quantity=1, unit_price=29.00),
            OrderItem(order_id=ord_2103.id, product_id=prod_hp.id, quantity=1, unit_price=179.00),
            OrderItem(order_id=ord_2103.id, product_id=prod_st.id, quantity=1, unit_price=34.50),
            # Bob
            OrderItem(order_id=ord_3011.id, product_id=prod_lp.id, quantity=1, unit_price=1299.00),
            OrderItem(order_id=ord_3011.id, product_id=prod_ms.id, quantity=1, unit_price=49.99),
            OrderItem(order_id=ord_3012.id, product_id=prod_dc.id, quantity=1, unit_price=89.00),
            OrderItem(order_id=ord_3012.id, product_id=prod_sd.id, quantity=1, unit_price=149.00),
            OrderItem(order_id=ord_3013.id, product_id=prod_wc.id, quantity=1, unit_price=119.00),
            OrderItem(order_id=ord_3013.id, product_id=prod_mc.id, quantity=1, unit_price=79.00),
            # David
            OrderItem(order_id=ord_9001.id, product_id=prod_dk.id, quantity=1, unit_price=450.00),
            OrderItem(order_id=ord_9001.id, product_id=prod_lt.id, quantity=1, unit_price=44.00),
            OrderItem(order_id=ord_9002.id, product_id=prod_ch.id, quantity=1, unit_price=329.00),
            OrderItem(order_id=ord_9002.id, product_id=prod_dp.id, quantity=1, unit_price=15.00),
            OrderItem(order_id=ord_9003.id, product_id=prod_kb.id, quantity=1, unit_price=69.50),
            OrderItem(order_id=ord_9003.id, product_id=prod_ms.id, quantity=1, unit_price=49.99),
            # Emma
            OrderItem(order_id=ord_4001.id, product_id=prod_mn.id, quantity=1, unit_price=349.00),
            OrderItem(order_id=ord_4001.id, product_id=prod_lt.id, quantity=1, unit_price=44.00),
            OrderItem(order_id=ord_4002.id, product_id=prod_hp.id, quantity=1, unit_price=179.00),
            OrderItem(order_id=ord_4002.id, product_id=prod_mc.id, quantity=1, unit_price=79.00),
            OrderItem(order_id=ord_4003.id, product_id=prod_st.id, quantity=1, unit_price=34.50),
            OrderItem(order_id=ord_4003.id, product_id=prod_cb.id, quantity=1, unit_price=29.00),
            # Frank
            OrderItem(order_id=ord_4101.id, product_id=prod_lp.id, quantity=1, unit_price=1299.00),
            OrderItem(order_id=ord_4101.id, product_id=prod_dc.id, quantity=1, unit_price=89.00),
            OrderItem(order_id=ord_4102.id, product_id=prod_sd.id, quantity=1, unit_price=149.00),
            OrderItem(order_id=ord_4102.id, product_id=prod_cb.id, quantity=1, unit_price=29.00),
            OrderItem(order_id=ord_4103.id, product_id=prod_wc.id, quantity=1, unit_price=119.00),
            OrderItem(order_id=ord_4103.id, product_id=prod_hp.id, quantity=1, unit_price=179.00),
            # Grace
            OrderItem(order_id=ord_4201.id, product_id=prod_dk.id, quantity=1, unit_price=450.00),
            OrderItem(order_id=ord_4201.id, product_id=prod_ch.id, quantity=1, unit_price=329.00),
            OrderItem(order_id=ord_4202.id, product_id=prod_kb.id, quantity=1, unit_price=69.50),
            OrderItem(order_id=ord_4202.id, product_id=prod_dp.id, quantity=1, unit_price=15.00),
            OrderItem(order_id=ord_4203.id, product_id=prod_lt.id, quantity=1, unit_price=44.00),
            OrderItem(order_id=ord_4203.id, product_id=prod_st.id, quantity=1, unit_price=34.50),
            # Henry
            OrderItem(order_id=ord_4301.id, product_id=prod_mn.id, quantity=1, unit_price=349.00),
            OrderItem(order_id=ord_4301.id, product_id=prod_dc.id, quantity=1, unit_price=89.00),
            OrderItem(order_id=ord_4302.id, product_id=prod_ms.id, quantity=1, unit_price=49.99),
            OrderItem(order_id=ord_4302.id, product_id=prod_dp.id, quantity=1, unit_price=15.00),
            OrderItem(order_id=ord_4303.id, product_id=prod_sd.id, quantity=1, unit_price=149.00),
            OrderItem(order_id=ord_4303.id, product_id=prod_hp.id, quantity=1, unit_price=179.00),
            # Iris
            OrderItem(order_id=ord_4401.id, product_id=prod_wc.id, quantity=1, unit_price=119.00),
            OrderItem(order_id=ord_4401.id, product_id=prod_mc.id, quantity=1, unit_price=79.00),
            OrderItem(order_id=ord_4402.id, product_id=prod_lp.id, quantity=1, unit_price=1299.00),
            OrderItem(order_id=ord_4402.id, product_id=prod_st.id, quantity=1, unit_price=34.50),
            OrderItem(order_id=ord_4403.id, product_id=prod_cb.id, quantity=1, unit_price=29.00),
            OrderItem(order_id=ord_4403.id, product_id=prod_lt.id, quantity=1, unit_price=44.00),
            # Jack
            OrderItem(order_id=ord_4501.id, product_id=prod_ch.id, quantity=1, unit_price=329.00),
            OrderItem(order_id=ord_4501.id, product_id=prod_dk.id, quantity=1, unit_price=450.00),
            OrderItem(order_id=ord_4502.id, product_id=prod_kb.id, quantity=1, unit_price=69.50),
            OrderItem(order_id=ord_4502.id, product_id=prod_ms.id, quantity=1, unit_price=49.99),
            OrderItem(order_id=ord_4503.id, product_id=prod_dc.id, quantity=1, unit_price=89.00),
            OrderItem(order_id=ord_4503.id, product_id=prod_sd.id, quantity=1, unit_price=149.00),
            # Karen
            OrderItem(order_id=ord_4601.id, product_id=prod_hp.id, quantity=1, unit_price=179.00),
            OrderItem(order_id=ord_4601.id, product_id=prod_dp.id, quantity=1, unit_price=15.00),
            OrderItem(order_id=ord_4602.id, product_id=prod_mn.id, quantity=1, unit_price=349.00),
            OrderItem(order_id=ord_4602.id, product_id=prod_cb.id, quantity=1, unit_price=29.00),
            OrderItem(order_id=ord_4603.id, product_id=prod_wc.id, quantity=1, unit_price=119.00),
            OrderItem(order_id=ord_4603.id, product_id=prod_lt.id, quantity=1, unit_price=44.00),
            # Liam
            OrderItem(order_id=ord_4701.id, product_id=prod_sd.id, quantity=1, unit_price=149.00),
            OrderItem(order_id=ord_4701.id, product_id=prod_mc.id, quantity=1, unit_price=79.00),
            OrderItem(order_id=ord_4702.id, product_id=prod_st.id, quantity=1, unit_price=34.50),
            OrderItem(order_id=ord_4702.id, product_id=prod_ms.id, quantity=1, unit_price=49.99),
            OrderItem(order_id=ord_4703.id, product_id=prod_lp.id, quantity=1, unit_price=1299.00),
            OrderItem(order_id=ord_4703.id, product_id=prod_hp.id, quantity=1, unit_price=179.00),
            # Maya
            OrderItem(order_id=ord_4801.id, product_id=prod_dk.id, quantity=1, unit_price=450.00),
            OrderItem(order_id=ord_4801.id, product_id=prod_lt.id, quantity=1, unit_price=44.00),
            OrderItem(order_id=ord_4802.id, product_id=prod_kb.id, quantity=1, unit_price=69.50),
            OrderItem(order_id=ord_4802.id, product_id=prod_st.id, quantity=1, unit_price=34.50),
            OrderItem(order_id=ord_4803.id, product_id=prod_dc.id, quantity=1, unit_price=89.00),
            OrderItem(order_id=ord_4803.id, product_id=prod_cb.id, quantity=1, unit_price=29.00),
            # Noah
            OrderItem(order_id=ord_4901.id, product_id=prod_ch.id, quantity=1, unit_price=329.00),
            OrderItem(order_id=ord_4901.id, product_id=prod_dp.id, quantity=1, unit_price=15.00),
            OrderItem(order_id=ord_4902.id, product_id=prod_mc.id, quantity=1, unit_price=79.00),
            OrderItem(order_id=ord_4902.id, product_id=prod_wc.id, quantity=1, unit_price=119.00),
            OrderItem(order_id=ord_4903.id, product_id=prod_mn.id, quantity=1, unit_price=349.00),
            OrderItem(order_id=ord_4903.id, product_id=prod_ms.id, quantity=1, unit_price=49.99),
            # Olivia
            OrderItem(order_id=ord_5001.id, product_id=prod_hp.id, quantity=1, unit_price=179.00),
            OrderItem(order_id=ord_5001.id, product_id=prod_sd.id, quantity=1, unit_price=149.00),
            OrderItem(order_id=ord_5002.id, product_id=prod_dc.id, quantity=1, unit_price=89.00),
            OrderItem(order_id=ord_5002.id, product_id=prod_lt.id, quantity=1, unit_price=44.00),
            OrderItem(order_id=ord_5003.id, product_id=prod_kb.id, quantity=1, unit_price=69.50),
            OrderItem(order_id=ord_5003.id, product_id=prod_cb.id, quantity=1, unit_price=29.00),
        ]
        for oi in order_items:
            session.add(oi)

        tickets = [
            SupportTicket(
                customer_id="usr_alice",
                subject="RGB Keyboard Firmware Configuration",
                category=TicketCategory.HARDWARE,
                description="Customer requested Linux driver download link for mechanical keyboard RGB lighting profiles.",
                urgency=TicketUrgency.LOW,
                status=TicketStatus.RESOLVED,
                created_at=datetime(2026, 11, 21, 11, 0, 0, tzinfo=timezone.utc),
                assigned_to="manager",
            ),
        ]
        for t in tickets:
            session.add(t)

        await session.flush()

        await session.commit()