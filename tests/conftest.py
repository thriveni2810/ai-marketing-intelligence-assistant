"""Shared fixtures and HTTP/DNS mocking helpers for repeatable offline tests."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

import pytest
import requests

from app.schemas.audit import CrawledPage


@dataclass
class MockResponse:
    """Lightweight requests.Response stand-in for deterministic unit tests."""

    status_code: int
    text: str = ""
    headers: dict[str, str] | None = None
    reason: str = "OK"
    encoding: str | None = "utf-8"
    apparent_encoding: str = "utf-8"

    def __post_init__(self) -> None:
        if self.headers is None:
            self.headers = {"Content-Type": "text/html; charset=utf-8"}


class FakeSession:
    """Drop-in replacement for requests.Session driven by a route map."""

    def __init__(self, routes: dict[str, MockResponse | Exception | Callable[[], MockResponse]]) -> None:
        self.routes = routes
        self.headers: dict[str, str] = {}
        self.request_log: list[tuple[str, str]] = []

    def request(
        self,
        method: str,
        url: str,
        timeout: int = 10,
        allow_redirects: bool = False,
    ) -> MockResponse:
        self.request_log.append((method, url))
        if url not in self.routes:
            return MockResponse(status_code=404, text="Not Found", reason="Not Found")

        entry = self.routes[url]
        if isinstance(entry, Exception):
            raise entry
        if callable(entry):
            return entry()
        return entry


@pytest.fixture
def mock_public_dns(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stub DNS resolution to return a deterministic public IP for test domains."""
    monkeypatch.setattr(
        "app.crawler.url_utils.resolve_hostname_ips",
        lambda hostname, port: ["93.184.216.34"],
    )


def make_page(
    url: str = "https://example.com/",
    html: str = "<html><body></body></html>",
    status_code: int = 200,
    internal_links: Optional[list[str]] = None,
    external_links: Optional[list[str]] = None,
) -> CrawledPage:
    """Helper to construct a CrawledPage fixture cleanly."""
    return CrawledPage(
        url=url,
        final_url=url,
        status_code=status_code,
        depth=0,
        content_type="text/html; charset=utf-8",
        html=html,
        internal_links=internal_links or [],
        external_links=external_links or [],
    )
