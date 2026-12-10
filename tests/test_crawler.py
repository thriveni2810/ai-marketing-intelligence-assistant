"""Tests for URL validation, normalization, SSRF security, and website crawler."""

from __future__ import annotations

import pytest
import requests

from app.crawler.crawler import CrawlTimeoutError, WebsiteCrawler
from app.crawler.url_utils import (
    SSRFSecurityError,
    URLValidationError,
    is_internal_url,
    normalize_url,
    validate_and_normalize_url,
    validate_url_ssrf,
)
from tests.conftest import FakeSession, MockResponse


def test_valid_url_acceptance() -> None:
    assert validate_and_normalize_url("https://example.com") == "https://example.com/"
    assert validate_and_normalize_url("http://shop.example.org/products/") == "http://shop.example.org/products"


def test_invalid_url_rejection() -> None:
    for bad in ["", "   ", "example.com", "ftp://example.com", "javascript:alert(1)", "https://exa mple.com"]:
        with pytest.raises(URLValidationError):
            validate_and_normalize_url(bad)


def test_url_normalization_and_excluded_schemes() -> None:
    assert normalize_url("mailto:hello@example.com", "https://example.com/") is None
    assert normalize_url("tel:+15551234", "https://example.com/") is None
    assert normalize_url("javascript:void(0)", "https://example.com/") is None
    assert normalize_url("#section-2", "https://example.com/about") is None

    assert (
        normalize_url("/features/?b=2&a=1#top", "https://example.com/pricing")
        == "https://example.com/features?a=1&b=2"
    )
    assert is_internal_url("https://example.com/docs", "https://example.com/") is True
    assert is_internal_url("https://other.com/docs", "https://example.com/") is False


def test_ssrf_blocks_localhost_private_and_link_local_ips(monkeypatch: pytest.MonkeyPatch) -> None:
    for unsafe_url in [
        "http://localhost/admin",
        "http://127.0.0.1:8000/health",
        "http://10.0.0.5/",
        "http://192.168.1.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]/",
    ]:
        with pytest.raises(SSRFSecurityError):
            validate_url_ssrf(unsafe_url)

    # Also block domains whose DNS resolves to a private IP
    monkeypatch.setattr(
        "app.crawler.url_utils.resolve_hostname_ips",
        lambda hostname, port: ["10.20.30.40"],
    )
    with pytest.raises(SSRFSecurityError):
        validate_url_ssrf("https://internal-alias.example.com/")


def test_crawler_deduplication_redirects_robots_and_canonical(mock_public_dns) -> None:
    routes = {
        "https://example.com/robots.txt": MockResponse(
            200,
            text="User-agent: *\nDisallow: /private\n",
            headers={"Content-Type": "text/plain"},
        ),
        "https://example.com/": MockResponse(
            200,
            text="""
            <html>
              <head>
                <title>Acme Marketing Platform - Grow Faster</title>
                <link rel="canonical" href="https://example.com/" />
              </head>
              <body>
                <a href="/about/">About</a>
                <a href="/about#team">About Team Fragment</a>
                <a href="/private/secret">Private</a>
                <a href="/old-pricing">Old Pricing</a>
                <a href="/missing-page">Broken Page</a>
                <a href="https://external-site.org/broken">External</a>
                <a href="mailto:sales@example.com">Email</a>
              </body>
            </html>
            """,
        ),
        "https://example.com/about": MockResponse(
            200,
            text="<html><head><title>About Acme Marketing Platform Today</title></head><body><h1>About</h1><a href='/'>Home</a></body></html>",
        ),
        "https://example.com/old-pricing": MockResponse(
            301,
            headers={"Location": "/pricing"},
        ),
        "https://example.com/pricing": MockResponse(
            200,
            text="<html><head><title>Pricing Plans - Acme Platform</title></head><body><h1>Pricing</h1></body></html>",
        ),
        "https://example.com/missing-page": MockResponse(404, text="Not Found", reason="Not Found"),
    }

    session = FakeSession(routes)
    crawler = WebsiteCrawler(max_pages=20, max_depth=3, request_delay=0.0, session=session)
    result = crawler.crawl("https://example.com/")

    crawled_urls = [p.final_url for p in result.pages]
    assert "https://example.com/" in crawled_urls
    assert "https://example.com/about" in crawled_urls
    assert "https://example.com/pricing" in crawled_urls
    # /private/secret must be blocked by robots.txt
    assert "https://example.com/private/secret" not in crawled_urls
    # /about should only be requested once via GET despite /about/ and /about#team
    about_gets = [u for m, u in session.request_log if m == "GET" and u == "https://example.com/about"]
    assert len(about_gets) == 1
    assert result.pages[0].canonical_url == "https://example.com/"
    assert "https://external-site.org/broken" in result.pages[0].external_links


def test_crawler_revalidates_redirect_to_private_ip(mock_public_dns) -> None:
    routes = {
        "https://example.com/robots.txt": MockResponse(404),
        "https://example.com/": MockResponse(302, headers={"Location": "http://127.0.0.1/secret"}),
    }
    crawler = WebsiteCrawler(max_pages=5, max_depth=1, request_delay=0.0, session=FakeSession(routes))
    with pytest.raises(SSRFSecurityError):
        crawler.crawl("https://example.com/")


def test_crawler_seed_timeout_raises_crawl_timeout(mock_public_dns) -> None:
    routes = {
        "https://example.com/robots.txt": MockResponse(404),
        "https://example.com/": requests.Timeout("timed out"),
    }
    crawler = WebsiteCrawler(max_pages=5, max_depth=1, request_delay=0.0, session=FakeSession(routes))
    with pytest.raises(CrawlTimeoutError):
        crawler.crawl("https://example.com/")
