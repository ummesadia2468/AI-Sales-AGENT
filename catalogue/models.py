"""Canonical product catalogue models."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class ProductVariant(BaseModel):
    name: str
    attributes: dict[str, str]
    published_price: Decimal | None = None
    discounted_price: Decimal | None = None
    currency: str | None = None
    availability: str | None = None


class Product(BaseModel):
    external_id: str
    name: str
    source_url: str
    retrieved_at: datetime
    content_hash: str
    description: str | None = None
    brand: str | None = None
    category: str | None = None
    specifications: dict[str, str] = Field(default_factory=dict)
    published_price: Decimal | None = None
    discounted_price: Decimal | None = None
    currency: str | None = None
    availability: str | None = None
    image_urls: list[str] = Field(default_factory=list)
    variants: list[ProductVariant] = Field(default_factory=list)


class ProductComparisonField(BaseModel):
    name: str
    values: dict[str, str | None]


class ProductComparison(BaseModel):
    product_ids: list[str]
    fields: list[ProductComparisonField]


class ProductRefreshResult(BaseModel):
    product: Product
    changed: bool
    price_changed: bool

