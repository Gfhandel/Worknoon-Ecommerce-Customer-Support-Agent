from typing import List
from fastapi import APIRouter, Depends
from app.core.deps import SupportDeps, get_support_deps
from app.modules.products.schemas import ProductDTO
from app.modules.products.service import ProductService, get_product_service

router = APIRouter(prefix="/products", tags=["Products"], dependencies=[Depends(get_support_deps)])


@router.get("", response_model=List[ProductDTO])
async def list_products(
    deps: SupportDeps = Depends(get_support_deps),
    service: ProductService = Depends(get_product_service),
):
    return await service.list_products()


@router.get("/{slug}", response_model=ProductDTO)
async def get_product(
    slug: str,
    deps: SupportDeps = Depends(get_support_deps),
    service: ProductService = Depends(get_product_service),
):
    return await service.get_product_by_slug(slug=slug)
