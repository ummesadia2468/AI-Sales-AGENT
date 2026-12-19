"""Opt-in live TShop retrieval test."""

import os

import pytest

from crawlers.tshop.crawler import TShopCrawler


@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("RUN_TSHOP_LIVE") != "1",
    reason="Set RUN_TSHOP_LIVE=1 to test live TShop access",
)
def test_live_tshop_product_retrieval() -> None:
    product = TShopCrawler(
        max_retries=0,
        browser_fallback=False,
    ).crawl_product(
        "https://www.t-shop.com.pk/shop/notebooks/"
        "lenovo-thinkbook-14-g2-itl-intel-core-i5-1135g7-"
        "8gb-ram-256gb-ssd-m-2-141920x1080-non-touch-win-11-pro-20vd/"
    )
    assert product.name
    assert product.source_url.startswith("https://www.t-shop.com.pk/")
    assert product.retrieved_at.tzinfo is not None
