import asyncio

from app.core.seeder import seed_database_if_empty
from app.modules.auth.models import User  # noqa: F401
from app.modules.knowledge_base.models import KBActiveVersion, KBChunk, KBDocument  # noqa: F401
from app.modules.orders.models import Order, OrderItem  # noqa: F401
from app.modules.products.models import Product  # noqa: F401
from app.modules.refunds.models import Refund  # noqa: F401
from app.modules.support.models import SupportTicket  # noqa: F401
from app.modules.threads.models import ChatMessage, ThreadMetadata  # noqa: F401


async def main() -> None:
    """CLI entrypoint to seed initial data on demand (similar to `php artisan db:seed`)."""
    await seed_database_if_empty()
    print("Database seeding completed.")


if __name__ == "__main__":
    asyncio.run(main())
