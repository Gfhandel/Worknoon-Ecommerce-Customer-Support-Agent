from pydantic_ai import RunContext
from pydantic_ai.exceptions import ToolFailed
from pydantic_ai.toolsets import FunctionToolset

from app.core.database import get_session
from app.core.deps import SupportDeps
from app.modules.products.repository import ProductRepository
from app.modules.products.service import ProductService

products_toolset = FunctionToolset[SupportDeps]()


@products_toolset.tool
async def lookup_product(ctx: RunContext[SupportDeps], product_id: str) -> dict:
    """Look up an e-commerce product's details, price, and stock availability."""
    try:
        async with get_session() as session:
            svc = ProductService(ProductRepository(session))
            dto = await svc.get_product_by_id(product_id=product_id.strip())
            return dto.model_dump()
    except Exception as exc:
        raise ToolFailed(f"Could not retrieve product '{product_id}': {str(exc)}")


@products_toolset.tool
async def list_store_products(ctx: RunContext[SupportDeps]) -> list:
    """List available products in the authenticated store."""
    async with get_session() as session:
        svc = ProductService(ProductRepository(session))
        products = await svc.list_products()
        return [p.model_dump() for p in products]
