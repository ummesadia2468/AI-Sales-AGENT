"""Product catalogue service tests."""

from datetime import UTC, datetime, timedelta

import pytest

from catalogue.models import Product
from catalogue.repository import InMemoryProductRepository
from catalogue.service import ProductCatalogueService


def _product(
    *,
    external_id: str,
    name: str,
    category: str,
    specifications: dict[str, str],
    price: str,
    retrieved_at: datetime,
) -> Product:
    return Product(
        external_id=external_id,
        name=name,
        source_url=f"https://www.t-shop.com.pk/product/{external_id}/",
        retrieved_at=retrieved_at,
        content_hash=f"hash-{external_id}",
        brand="Lenovo",
        category=category,
        specifications=specifications,
        published_price=price,
        currency="PKR",
        availability="InStock",
    )


@pytest.mark.unit
def test_search_by_name_and_specification() -> None:
    now = datetime.now(UTC)
    repository = InMemoryProductRepository(
        [
            _product(
                external_id="14515",
                name="Lenovo Thinkbook 14",
                category="Notebooks",
                specifications={"Memory": "8GB RAM"},
                price="222000",
                retrieved_at=now,
            ),
            _product(
                external_id="14516",
                name="Lenovo IdeaPad",
                category="Notebooks",
                specifications={"Memory": "16GB RAM"},
                price="289900",
                retrieved_at=now,
            ),
        ]
    )
    service = ProductCatalogueService(repository=repository)

    assert [product.external_id for product in service.search("Thinkbook")] == [
        "14515"
    ]
    assert [product.external_id for product in service.search("16GB")] == [
        "14516"
    ]
    assert service.filter_category("Notebooks")


@pytest.mark.unit
def test_compare_only_returns_verified_fields() -> None:
    now = datetime.now(UTC)
    repository = InMemoryProductRepository(
        [
            _product(
                external_id="14515",
                name="Lenovo Thinkbook 14",
                category="Notebooks",
                specifications={"Memory": "8GB RAM"},
                price="222000",
                retrieved_at=now,
            ),
            _product(
                external_id="14516",
                name="Lenovo IdeaPad",
                category="Notebooks",
                specifications={"Memory": "16GB RAM"},
                price="289900",
                retrieved_at=now,
            ),
        ]
    )
    comparison = ProductCatalogueService(repository=repository).compare(
        ["14515", "14516"]
    )

    price_field = next(
        field
        for field in comparison.fields
        if field.name == "published_price"
    )
    assert price_field.values == {
        "14515": "222000",
        "14516": "289900",
    }
    description_field = next(
        field
        for field in comparison.fields
        if field.name == "description"
    )
    assert description_field.values == {
        "14515": None,
        "14516": None,
    }


@pytest.mark.unit
def test_stale_detection() -> None:
    now = datetime.now(UTC)
    product = _product(
        external_id="14515",
        name="Lenovo Thinkbook 14",
        category="Notebooks",
        specifications={"Memory": "8GB RAM"},
        price="222000",
        retrieved_at=now - timedelta(hours=25),
    )
    service = ProductCatalogueService()

    assert service.is_stale(product, now=now)
    assert not service.is_stale(
        product,
        max_age=timedelta(hours=26),
        now=now,
    )
