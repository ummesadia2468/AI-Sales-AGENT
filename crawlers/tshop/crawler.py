"""HTTP-first TShop crawler with API preference and browser fallback."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

import httpx

from crawlers.shared.http import CrawlPolicy, robots_allows
from crawlers.tshop.errors import (
    TShopAccessError,
    TShopRobotsDeniedError,
)
from crawlers.tshop.extractor import TShopExtractor
from crawlers.tshop.models import TShopProduct

logger = logging.getLogger(__name__)


@dataclass
class TShopCrawler:
    start_url: str = "https://www.t-shop.com.pk/"
    policy: CrawlPolicy | None = None
    extractor: TShopExtractor | None = None
    max_retries: int = 2
    retry_delay_seconds: float = 1
    browser_fallback: bool = True

    def _policy(self) -> CrawlPolicy:
        return self.policy or CrawlPolicy(
            user_agent="TexitechAISalesBot/0.1",
            timeout_seconds=20,
            max_pages=100,
        )

    def _extractor(self) -> TShopExtractor:
        return self.extractor or TShopExtractor()

    def crawl_product(self, source_url: str) -> TShopProduct:
        policy = self._policy()
        if not robots_allows(source_url, policy):
            raise TShopRobotsDeniedError(
                f"robots.txt denied TShop URL: {source_url}"
            )

        api_payload = self._fetch_api(source_url, policy)
        retrieved_at = datetime.now(UTC)
        if api_payload is not None:
            logger.info(
                "TShop product retrieved through WooCommerce API",
                extra={"source_url": source_url},
            )
            return self._extractor().extract_api(
                api_payload,
                source_url,
                retrieved_at,
            )

        html = self._fetch_html(source_url, policy)
        logger.info(
            "TShop product retrieved through public HTML",
            extra={"source_url": source_url},
        )
        return self._extractor().extract(
            html,
            source_url,
            retrieved_at,
        )

    def _fetch_api(
        self,
        source_url: str,
        policy: CrawlPolicy,
    ) -> dict[str, Any] | None:
        parsed = urlparse(source_url)
        slug = parsed.path.rstrip("/").rsplit("/", 1)[-1]
        api_url = (
            f"{parsed.scheme}://{parsed.netloc}"
            "/wp-json/wc/store/v1/products"
            f"?slug={slug}"
        )
        try:
            response = httpx.get(
                api_url,
                headers={"User-Agent": policy.user_agent},
                timeout=policy.timeout_seconds,
                follow_redirects=True,
            )
            if response.status_code in (403, 404):
                return None
            response.raise_for_status()
            payload = response.json()
        except (httpx.RequestError, httpx.HTTPStatusError, ValueError):
            return None

        if isinstance(payload, list) and payload:
            item = payload[0]
            return item if isinstance(item, dict) else None
        return None

    def _fetch_html(
        self,
        source_url: str,
        policy: CrawlPolicy,
    ) -> str:
        attempt = 0
        while True:
            try:
                response = httpx.get(
                    source_url,
                    headers={"User-Agent": policy.user_agent},
                    timeout=policy.timeout_seconds,
                    follow_redirects=True,
                )
                response.raise_for_status()
                html = response.text
                if "Performing security verification" not in html:
                    return html
                raise TShopAccessError(
                    "TShop returned a Cloudflare security challenge"
                )
            except httpx.TimeoutException as exc:
                error: Exception = exc
            except httpx.RequestError as exc:
                error = exc
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code not in (
                    403,
                    429,
                    500,
                    502,
                    503,
                    504,
                ):
                    raise TShopAccessError(
                        f"TShop returned HTTP {exc.response.status_code}"
                    ) from exc
                error = exc
            except TShopAccessError as exc:
                error = exc

            attempt += 1
            if attempt > self.max_retries:
                if self.browser_fallback:
                    browser_html = self._fetch_browser(source_url)
                    if browser_html:
                        return browser_html
                raise TShopAccessError(
                    "TShop could not be retrieved after retries"
                ) from error
            time.sleep(self.retry_delay_seconds)

    def _fetch_browser(self, source_url: str) -> str | None:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            logger.warning("Playwright browser fallback is not installed")
            return None

        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                page = browser.new_page()
                page.goto(source_url, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(8000)
                html = page.content()
                browser.close()
            if "Performing security verification" in html:
                return None
            return html
        except Exception as exc:
            logger.warning(
                "TShop browser fallback failed",
                extra={"source_url": source_url, "error": str(exc)},
            )
            return None

