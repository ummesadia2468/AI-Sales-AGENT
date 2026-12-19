"""HTTP client and crawl-policy helpers."""

from dataclasses import dataclass
from urllib.robotparser import RobotFileParser

import httpx


@dataclass
class CrawlPolicy:
    user_agent: str
    timeout_seconds: float = 20
    max_pages: int = 100
    respect_robots: bool = True


def fetch_html(url: str, policy: CrawlPolicy) -> str:
    response = httpx.get(
        url,
        headers={"User-Agent": policy.user_agent},
        timeout=policy.timeout_seconds,
        follow_redirects=True,
    )
    response.raise_for_status()
    return response.text


def robots_allows(url: str, policy: CrawlPolicy) -> bool:
    if not policy.respect_robots:
        return True

    parsed = httpx.URL(url)
    robots_url = f"{parsed.scheme}://{parsed.host}/robots.txt"
    response = httpx.get(
        robots_url,
        headers={"User-Agent": policy.user_agent},
        timeout=policy.timeout_seconds,
        follow_redirects=True,
    )
    response.raise_for_status()
    parser = RobotFileParser()
    parser.parse(response.text.splitlines())
    return parser.can_fetch(policy.user_agent, url)

