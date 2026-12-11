from datetime import datetime
from pydantic import BaseModel
from app.modules.products.models import Currency


class ProductDTO(BaseModel):
    id: str
    sku: str
    slug: str
    name: str
    description: str
    price: float
    currency: Currency
    stock_quantity: int
    created_at: datetime
    updated_at: datetime
