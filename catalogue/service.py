"""Product catalogue search, comparison, refresh, and freshness service."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from ai_services.rag.retriever import RagRetriever
from catalogue.models import (
    Product,
    ProductComparison,
    ProductComparisonField,
    ProductRefreshResult,
)
from catalogue.repository import InMemoryProductRepository, ProductRepository
from crawlers.tshop.crawler import TShopCrawler


@dataclass
class ProductCatalogueService:
    repository: ProductRepository | None = None
    crawler: TShopCrawler | None = None
    rag_retriever: RagRetriever | None = None

    def _repository(self) -> ProductRepository:
        if self.repository is None:
            self.repository = InMemoryProductRepository()
        return self.repository

    def _crawler(self) -> TShopCrawler:
        if self.crawler is None:
            self.crawler = TShopCrawler()
        return self.crawler

    def _rag(self) -> RagRetriever:
        if self.rag_retriever is None:
            self.rag_retriever = RagRetriever()
        return self.rag_retriever

    def search(
        self,
        query: str,
        category: str | None = None,
        limit: int = 10,
    ) -> list[Product]:
        stop_words = {
            "a",
            "an",
            "and",
            "buy",
            "for",
            "i",
            "is",
            "named",
            "of",
            "product",
            "the",
            "to",
            "verified",
            "what",
            "with",
            "want",
            "need",
        }
        terms = [
            term
            for term in re.findall(r"[a-z0-9]+", query.casefold())
            if term not in stop_words
        ]
        if not terms:
            return []

        results: list[tuple[int, Product]] = []
        for product in self._repository().list():
            if category and (
                product.category is None
                or product.category.casefold() != category.casefold()
            ):
                continue

            searchable = [
                product.name,
                product.description or "",
                product.brand or "",
                product.category or "",
                *product.specifications.keys(),
                *product.specifications.values(),
            ]
            searchable_text = " ".join(searchable).casefold()
            if "laptop" in terms or "laptops" in terms:
                if product.category and "notebook" in product.category.casefold():
                    searchable_text += " laptop notebook"
            matches = sum(
                1
                for term in terms
                if term in searchable_text
            )
            if matches:
                results.append((matches, product))

        ranked = sorted(
            results,
            key=lambda item: (-item[0], item[1].name.casefold()),
        )
        return [product for _, product in ranked[:limit]]

    def filter_category(
        self,
        category: str,
        limit: int = 10,
    ) -> list[Product]:
        return [
            product
            for product in self._repository().list()
            if product.category
            and product.category.casefold() == category.casefold()
        ][:limit]

    def compare(self, product_ids: list[str]) -> ProductComparison:
        products = {
            product.external_id: product
            for product in self._repository().list()
        }
        selected = [
            products[product_id]
            for product_id in product_ids
            if product_id in products
        ]
        field_names = (
            "brand",
            "category",
            "published_price",
            "discounted_price",
            "currency",
            "availability",
            "description",
        )
        fields: list[ProductComparisonField] = []
        for field_name in field_names:
            values: dict[str, str | None] = {}
            for product in selected:
                value = getattr(product, field_name)
                values[product.external_id] = (
                    str(value) if value is not None else None
                )
            fields.append(
                ProductComparisonField(name=field_name, values=values)
            )

        specification_names = sorted(
            {
                name
                for product in selected
                for name in product.specifications
            }
        )
        for specification_name in specification_names:
            fields.append(
                ProductComparisonField(
                    name=f"specification:{specification_name}",
                    values={
                        product.external_id: product.specifications.get(
                            specification_name
                        )
                        for product in selected
                    },
                )
            )

        return ProductComparison(
            product_ids=[product.external_id for product in selected],
            fields=fields,
        )

    def refresh(self, source_url: str) -> ProductRefreshResult:
        current = self._crawler().crawl_product(source_url)
        product = Product.model_validate(current.model_dump())
        previous = self._repository().get_by_source_url(source_url)
        changed = previous is None or previous.content_hash != product.content_hash
        price_changed = (
            previous is None
            or previous.published_price != product.published_price
            or previous.discounted_price != product.discounted_price
            or previous.currency != product.currency
        )
        self._repository().upsert(product)
        self._rag().index_tshop_product(product=product)
        return ProductRefreshResult(
            product=product,
            changed=changed,
            price_changed=price_changed,
        )

    def is_stale(
        self,
        product: Product,
        max_age: timedelta = timedelta(hours=24),
        now: datetime | None = None,
    ) -> bool:
        current = now or datetime.now(UTC)
        if product.retrieved_at.tzinfo is None:
            retrieved_at = product.retrieved_at.replace(tzinfo=UTC)
        else:
            retrieved_at = product.retrieved_at
        return current - retrieved_at > max_age
