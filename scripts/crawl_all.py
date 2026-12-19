"""Approved, scheduled refresh entry point.

Only explicitly supplied TShop product URLs are refreshed. Texitech page
crawling remains disabled until its approved crawler implementation is added.
"""

from __future__ import annotations

import argparse
import logging

from catalogue.repository import SupabaseProductRepository
from catalogue.service import ProductCatalogueService
from database.supabase.client import SupabaseClient

logger = logging.getLogger(__name__)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Refresh approved TShop product records",
    )
    parser.add_argument(
        "--tshop-url",
        action="append",
        default=[],
        help="Approved TShop product URL; repeat for multiple URLs",
    )
    args = parser.parse_args()

    if not args.tshop_url:
        logger.warning(
            "No approved TShop URLs supplied; no live records were changed"
        )
        return 0

    client = SupabaseClient().create()
    repository = SupabaseProductRepository(client)
    service = ProductCatalogueService(repository=repository)

    failures = 0
    for source_url in args.tshop_url:
        try:
            result = service.refresh(source_url)
            product = result.product
            logger.info(
                "TShop refresh completed",
                extra={
                    "source_url": product.source_url,
                    "changed": result.changed,
                    "price_changed": result.price_changed,
                },
            )
        except Exception as exc:
            failures += 1
            logger.error(
                "TShop refresh failed",
                extra={"source_url": source_url, "error": str(exc)},
            )
    return 1 if failures else 0


if __name__ == "__main__":
    main()

