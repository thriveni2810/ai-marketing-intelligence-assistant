"""robots.txt fetching and parsing with SSRF protection."""

from __future__ import annotations

import logging
from typing import Callable, Optional
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests

from app.crawler.url_utils import SSRFSecurityError, validate_url_ssrf

logger = logging.getLogger(__name__)


class RobotsChecker:
    """Checks robots.txt rules for a target website using an injected or default HTTP fetcher."""

    def __init__(self, user_agent: str, timeout_seconds: int = 10) -> None:
        self.user_agent = user_agent
        self.timeout_seconds = timeout_seconds
        self._parser = RobotFileParser()
        self._loaded = False
        self._allow_all = True
        self.crawl_delay_seconds: Optional[float] = None
        self.warning: Optional[str] = None

    def load(
        self,
        base_url: str,
        fetch_fn: Optional[Callable[[str], requests.Response]] = None,
    ) -> None:
        """Fetch and parse /robots.txt for the given base URL."""
        parsed = urlparse(base_url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        self._parser.set_url(robots_url)

        try:
            validate_url_ssrf(robots_url)
            if fetch_fn is not None:
                response = fetch_fn(robots_url)
            else:
                response = requests.get(
                    robots_url,
                    headers={"User-Agent": self.user_agent},
                    timeout=self.timeout_seconds,
                    allow_redirects=False,
                )
        except SSRFSecurityError as exc:
            self.warning = f"robots.txt check blocked by security policy: {exc}"
            self._allow_all = False
            self._loaded = True
            return
        except requests.RequestException as exc:
            self.warning = f"Could not fetch robots.txt ({exc}); proceeding cautiously."
            self._allow_all = True
            self._loaded = True
            return

        if response.status_code == 200:
            lines = response.text.splitlines()
            self._parser.parse(lines)
            self._allow_all = False
            self._loaded = True
            delay = self._parser.crawl_delay(self.user_agent)
            if delay is not None:
                try:
                    self.crawl_delay_seconds = min(float(delay), 5.0)
                except (TypeError, ValueError):
                    self.crawl_delay_seconds = None
        elif response.status_code in (401, 403):
            self.warning = (
                f"robots.txt returned HTTP {response.status_code}; treating site as disallowed by policy."
            )
            self._allow_all = False
            self._parser.parse(["User-agent: *", "Disallow: /"])
            self._loaded = True
        else:
            if response.status_code != 404:
                self.warning = (
                    f"robots.txt returned HTTP {response.status_code}; assuming crawling is allowed."
                )
            self._allow_all = True
            self._loaded = True

    def can_fetch(self, url: str) -> bool:
        """Return True if robots.txt permits crawling the given URL."""
        if not self._loaded or self._allow_all:
            return True
        return self._parser.can_fetch(self.user_agent, url)
