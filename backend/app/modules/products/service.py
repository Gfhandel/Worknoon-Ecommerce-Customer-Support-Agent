from typing import List
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import ResourceNotFound
from app.modules.products.models import Currency, Product
from app.modules.products.repository import ProductRepository
from app.modules.products.schemas import ProductDTO


class ProductService:
    """Domain service for e-commerce product catalog queries."""

    def __init__(self, repo: ProductRepository) -> None:
        self.repo = repo

    @staticmethod
    def to_dto(record: Product) -> ProductDTO:
        return ProductDTO(
            id=record.id,
            sku=record.sku,
            slug=record.slug,
            name=record.name,
            description=record.description,
            price=record.price,
            currency=Currency(record.currency),
            stock_quantity=record.stock_quantity,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )

    async def get_product_by_id(self, product_id: str) -> ProductDTO:
        product = await self.repo.get_by_id(product_id)
        if not product:
            raise ResourceNotFound(f"Product '{product_id}' not found.")
        return self.to_dto(product)

    async def get_product_by_slug(self, slug: str) -> ProductDTO:
        cleaned_slug = slug.strip().lower()
        product = await self.repo.get_by_slug(slug=cleaned_slug)
        if not product:
            raise ResourceNotFound(f"Product '{cleaned_slug}' not found.")
        return self.to_dto(product)

    async def list_products(self) -> List[ProductDTO]:
        products = await self.repo.list_all()
        return [self.to_dto(p) for p in products]


def get_product_service(session: AsyncSession = Depends(get_db)) -> ProductService:
    """FastAPI dependency wiring AsyncSession -> ProductRepository -> ProductService."""
    return ProductService(ProductRepository(session))
