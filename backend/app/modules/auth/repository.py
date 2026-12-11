from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import User
from app.modules.orders.enums import OrderCarrier, OrderStatus
from app.modules.orders.models import Order, OrderItem
from app.modules.products.models import Product


class AuthRepository:
    """Data-access repository for User ORM records."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_user_by_email(self, email: str) -> Optional[User]:
        stmt = select(User).where(User.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_by_username(self, username: str) -> Optional[User]:
        stmt = select(User).where(User.username == username)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        stmt = select(User).where(User.id == user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_email(self, user_id: str) -> Optional[str]:
        stmt = select(User.email).where(User.id == user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_emails(self, user_ids: List[str]) -> Dict[str, str]:
        """Batch-fetch {user_id: email} for a list of user IDs."""
        unique_ids = list({uid for uid in user_ids if uid})
        if not unique_ids:
            return {}
        stmt = select(User.id, User.email).where(User.id.in_(unique_ids))
        result = await self.session.execute(stmt)
        return {row[0]: row[1] for row in result.all()}

    async def create_user(self, user: User) -> User:
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def update_user(self, user: User) -> User:
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def create_starter_order_for_user(self, user_id: str) -> List[Order]:
        """Provision 5 starter orders (1 IN_TRANSIT, 1 SHIPPED, 3 PROCESSING) for new users."""
        products_stmt = select(Product).order_by(Product.created_at.asc()).limit(5)
        products = list((await self.session.execute(products_stmt)).scalars().all())
        if not products:
            return []

        starter_statuses = [
            OrderStatus.IN_TRANSIT,
            OrderStatus.SHIPPED,
            OrderStatus.PROCESSING,
            OrderStatus.PROCESSING,
            OrderStatus.PROCESSING,
        ]
        carriers = [OrderCarrier.FEDEX, OrderCarrier.UPS, OrderCarrier.DHL]
        created_orders: List[Order] = []

        for idx, status in enumerate(starter_statuses):
            product = products[idx % len(products)]
            order = Order(
                customer_id=user_id,
                carrier=carriers[idx % len(carriers)],
                status=status,
                total_amount=round(float(product.price), 2),
                currency=product.currency,
                estimated_delivery=(datetime.now(timezone.utc) + timedelta(days=2 + idx)).date(),
            )
            self.session.add(order)
            await self.session.flush()
            self.session.add(
                OrderItem(
                    order_id=order.id,
                    product_id=product.id,
                    quantity=1,
                    unit_price=product.price,
                )
            )
            created_orders.append(order)

        await self.session.commit()
        for order in created_orders:
            await self.session.refresh(order)
        return created_orders
