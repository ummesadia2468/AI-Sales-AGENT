"""Robots-aware crawler for public Texitech company pages."""

from __future__ import annotations

import hashlib
import logging
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


@dataclass
class TexitechCrawlerResult:
    source_url: str
    title: str
    content: str
    retrieved_at: datetime
    content_hash: str
    document_type: str


@dataclass
class TexitechCrawlerReport:
    indexed: list[TexitechCrawlerResult]
    inaccessible: list[dict[str, str]]
    sitemap_urls: int


@dataclass
class TexitechCrawler:
    start_url: str = "https://www.texitech.com/"
    user_agent: str = "TexitechAISalesBot/0.1"
    timeout_seconds: float = 20
    max_pages: int = 30
    respect_robots: bool = True

    def _robots_allows(self, url: str) -> bool:
        if not self.respect_robots:
            return True
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        try:
            response = httpx.get(
                robots_url,
                headers={"User-Agent": self.user_agent},
                timeout=self.timeout_seconds,
                follow_redirects=True,
            )
            response.raise_for_status()
        except Exception as exc:
            logger.warning(
                "Could not verify Texitech robots.txt",
                extra={"error": str(exc)},
            )
            return False
        parser = RobotFileParser()
        parser.parse(response.text.splitlines())
        return parser.can_fetch(self.user_agent, url)

    def crawl(self) -> TexitechCrawlerReport:
        if not self._robots_allows(self.start_url):
            return TexitechCrawlerReport(
                indexed=[],
                inaccessible=[{
                    "source_url": self.start_url,
                    "reason": "Blocked by robots.txt",
                }],
                sitemap_urls=0,
            )

        urls = self._discover_urls()
        indexed: list[TexitechCrawlerResult] = []
        inaccessible: list[dict[str, str]] = []
        for url in urls[:self.max_pages]:
            if not self._robots_allows(url):
                inaccessible.append({
                    "source_url": url,
                    "reason": "Blocked by robots.txt",
                })
                continue
            try:
                response = httpx.get(
                    url,
                    headers={"User-Agent": self.user_agent},
                    timeout=self.timeout_seconds,
                    follow_redirects=True,
                )
                response.raise_for_status()
                if "Performing security verification" in response.text:
                    inaccessible.append({
                        "source_url": url,
                        "reason": "Cloudflare security verification",
                    })
                    continue
                result = self._extract(url, response.text)
                if result is not None:
                    indexed.append(result)
            except Exception as exc:
                inaccessible.append({
                    "source_url": url,
                    "reason": f"{type(exc).__name__}: {str(exc)}",
                })

        return TexitechCrawlerReport(
            indexed=indexed,
            inaccessible=inaccessible,
            sitemap_urls=len(urls),
        )

    def _discover_urls(self) -> list[str]:
        roots = [
            self.start_url,
            "https://www.texitech.com/page-sitemap.xml",
            "https://www.texitech.com/portfolio-sitemap.xml",
        ]
        discovered: list[str] = []
        seen: set[str] = set()
        for root in roots:
            if root == self.start_url:
                urls = [root]
            else:
                urls = self._sitemap_urls(root)
            for url in urls:
                normalized = url.rstrip("/")
                if (
                    urlparse(url).netloc in ("www.texitech.com", "texitech.com")
                    and normalized not in seen
                    and not self._excluded_url(url)
                ):
                    seen.add(normalized)
                    discovered.append(url)
        return self._rank_urls(discovered)

    def _sitemap_urls(self, sitemap_url: str) -> list[str]:
        try:
            response = httpx.get(
                sitemap_url,
                headers={"User-Agent": self.user_agent},
                timeout=self.timeout_seconds,
                follow_redirects=True,
            )
            response.raise_for_status()
            root = ET.fromstring(response.text)
        except Exception as exc:
            logger.warning(
                "Could not read Texitech sitemap",
                extra={"sitemap_url": sitemap_url, "error": str(exc)},
            )
            return []

        urls: list[str] = []
        for element in root.iter():
            if element.tag.endswith("loc") and element.text:
                url = element.text.strip()
                if url.startswith("http"):
                    urls.append(url)
        return urls

    @staticmethod
    def _excluded_url(url: str) -> bool:
        lower = url.casefold()
        excluded = (
            "/wp-admin/",
            "/wp-content/",
            "/cart/",
            "/checkout/",
            "/account/",
            "/product/",
            "/shop/",
            "/job/",
        )
        return any(path in lower for path in excluded)

    def _rank_urls(self, urls: list[str]) -> list[str]:
        priority_terms = (
            "about",
            "service",
            "solution",
            "document",
            "cloud",
            "contact",
            "customer",
            "portfolio",
            "m-files",
            "scanning",
            "printing",
            "communication",
            "nas",
        )
        return sorted(
            urls,
            key=lambda url: (
                url.rstrip("/") != self.start_url.rstrip("/"),
                not any(term in url.casefold() for term in priority_terms),
                url,
            ),
        )

    def _extract(
        self,
        source_url: str,
        html: str,
    ) -> TexitechCrawlerResult | None:
        soup = BeautifulSoup(html, "html.parser")
        for element in soup.select(
            "script, style, nav, header, footer, form, "
            "iframe, noscript"
        ):
            element.decompose()

        title_element = soup.find("h1") or soup.find("title")
        title = (
            title_element.get_text(" ", strip=True)
            if title_element
            else "Texitech"
        )
        main = (
            soup.select_one("main")
            or soup.select_one("article")
            or soup.select_one(".entry-content")
            or soup.body
        )
        if main is None:
            return None
        content = " ".join(
            text.strip()
            for text in main.stripped_strings
            if text and len(text.strip()) > 1
        )
        content = " ".join(content.split())
        if len(content) < 40:
            return None

        document_type = "portfolio" if "/portfolio/" in source_url else "company"
        if any(
            term in source_url.casefold()
            for term in (
                "service",
                "solution",
                "document",
                "cloud",
                "scanning",
                "printing",
            )
        ):
            document_type = "solution"

        retrieved_at = datetime.now(UTC)
        content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        return TexitechCrawlerResult(
            source_url=source_url,
            title=title,
            content=content,
            retrieved_at=retrieved_at,
            content_hash=content_hash,
            document_type=document_type,
        )

