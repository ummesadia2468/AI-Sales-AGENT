"""TShop crawler models."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class TShopVariant(BaseModel):
    name: str
    attributes: dict[str, str]
    published_price: Decimal | None = None
    discounted_price: Decimal | None = None
    currency: str | None = None
    availability: str | None = None


class TShopProduct(BaseModel):
    external_id: str
    name: str
    source_url: str
    retrieved_at: datetime
    description: str | None = None
    brand: str | None = None
    category: str | None = None
    specifications: dict[str, str] = Field(default_factory=dict)
    published_price: Decimal | None = None
    discounted_price: Decimal | None = None
    currency: str | None = None
    availability: str | None = None
    image_urls: list[str] = Field(default_factory=list)
    variants: list[TShopVariant] = Field(default_factory=list)
    content_hash: str

