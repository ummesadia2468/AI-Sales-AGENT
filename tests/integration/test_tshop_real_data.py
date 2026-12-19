"""Tests using a real TShop product snapshot captured from the public page."""

import json
from datetime import datetime
from pathlib import Path

import pytest

from crawlers.tshop.extractor import TShopExtractor


@pytest.mark.integration
def test_extract_real_tshop_product_snapshot() -> None:
    fixture = json.loads(
        (Path(__file__).parents[1] / "fixtures/tshop_lenovo_real.json").read_text(
            encoding="utf-8"
        )
    )

    product = TShopExtractor().extract(
        html=fixture["html"],
        source_url=fixture["source_url"],
        retrieved_at=datetime.fromisoformat(fixture["retrieved_at"]),
    )

    assert product.external_id == "14515"
    assert product.name.startswith("Lenovo Thinkbook")
    assert product.brand == "Lenovo"
    assert product.category == "Notebooks"
    assert product.published_price == 222000
    assert product.currency == "PKR"
    assert product.availability == "InStock"
    assert product.specifications["PERFORMANCE / Memory"] == "8GB RAM"
    assert product.source_url == fixture["source_url"]
    assert product.retrieved_at.isoformat() == "2026-12-14T10:22:25+00:00"


@pytest.mark.integration
def test_missing_availability_is_not_assumed() -> None:
    html = """
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "Product",
      "name": "Public product",
      "sku": "public-1",
      "offers": [{"price": "100", "priceCurrency": "PKR"}]
    }
    </script>
    """
    product = TShopExtractor().extract(
        html=html,
        source_url="https://www.t-shop.com.pk/product/public-1/",
        retrieved_at=datetime.fromisoformat("2026-12-14T10:22:25Z"),
    )

    assert product.availability is None

