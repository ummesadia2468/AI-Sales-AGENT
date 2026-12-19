"""Product repository implementations."""

from __future__ import annotations

from typing import Protocol, cast

from supabase import Client

from catalogue.models import Product


class ProductRepository(Protocol):
    def list(self) -> list[Product]: ...

    def get_by_source_url(self, source_url: str) -> Product | None: ...

    def upsert(self, product: Product) -> Product: ...


class InMemoryProductRepository:
    def __init__(self, products: list[Product] | None = None) -> None:
        self._products = {
            product.source_url: product
            for product in products or []
        }

    def list(self) -> list[Product]:
        return list(self._products.values())

    def get_by_source_url(self, source_url: str) -> Product | None:
        return self._products.get(source_url)

    def upsert(self, product: Product) -> Product:
        self._products[product.source_url] = product
        return product


class SupabaseProductRepository:
    def __init__(self, client: Client) -> None:
        self.client = client

    def list(self) -> list[Product]:
        response = (
            self.client.table("product_sources")
            .select("raw_snapshot")
            .eq("source_name", "tshop")
            .execute()
        )
        return [
            Product.model_validate(row["raw_snapshot"])
            for row in cast(list[dict[str, object]], response.data)
            if isinstance(row.get("raw_snapshot"), dict)
        ]

    def get_by_source_url(self, source_url: str) -> Product | None:
        response = (
            self.client.table("product_sources")
            .select("raw_snapshot")
            .eq("source_name", "tshop")
            .eq("source_url", source_url)
            .limit(1)
            .execute()
        )
        rows = cast(list[dict[str, object]], response.data)
        if not rows:
            return None
        snapshot = rows[0].get("raw_snapshot")
        if not isinstance(snapshot, dict):
            return None
        return Product.model_validate(snapshot)

    def upsert(self, product: Product) -> Product:
        product_response = (
            self.client.table("products")
            .upsert(
                {
                    "name": product.name,
                    "description": product.description,
                    "canonical_url": product.source_url,
                    "status": "active",
                },
                on_conflict="canonical_url",
            )
            .execute()
        )
        product_rows = cast(list[dict[str, object]], product_response.data)
        if not product_rows:
            raise RuntimeError("Supabase did not return the product row")
        product_id = product_rows[0].get("id")
        if not isinstance(product_id, str):
            raise RuntimeError("Supabase product row has no UUID")

        source_response = (
            self.client.table("product_sources")
            .upsert(
                {
                    "product_id": product_id,
                    "source_name": "tshop",
                    "external_id": product.external_id,
                    "source_url": product.source_url,
                    "retrieved_at": product.retrieved_at.isoformat(),
                    "raw_snapshot": product.model_dump(mode="json"),
                    "content_hash": product.content_hash,
                    "is_verified": True,
                },
                on_conflict="source_name,external_id",
            )
            .execute()
        )
        source_rows = cast(list[dict[str, object]], source_response.data)
        if not source_rows:
            raise RuntimeError("Supabase did not return the source row")
        source_id = source_rows[0].get("id")
        if not isinstance(source_id, str):
            raise RuntimeError("Supabase source row has no UUID")

        if (
            product.published_price is not None
            and product.currency is not None
        ):
            (
                self.client.table("product_price_history")
                .insert(
                    {
                        "product_id": product_id,
                        "source_record_id": source_id,
                        "price": str(product.published_price),
                        "discounted_price": (
                            str(product.discounted_price)
                            if product.discounted_price is not None
                            else None
                        ),
                        "currency": product.currency,
                        "availability": product.availability,
                        "recorded_at": product.retrieved_at.isoformat(),
                    }
                )
                .execute()
            )
        return product
