"""Tests for FastAPI endpoints (/health and /api/audit)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.crawler.crawler import CrawlResult, CrawlTimeoutError, LinkCheckResult
from app.main import app
from frontend.dashboard import build_csv_summary
from tests.conftest import make_page

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["service"] == "AI Marketing Intelligence Assistant"
    assert body["recommendation_engine"] == "python_rule_based"
    assert body["external_api_key_required"] is False


def test_audit_missing_url_returns_422() -> None:
    response = client.post("/api/audit", json={})
    assert response.status_code == 422


def test_audit_invalid_url_returns_400() -> None:
    response = client.post("/api/audit", json={"url": "not-a-valid-url"})
    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "invalid_url"


def test_audit_blocks_localhost_ssrf_returns_400() -> None:
    response = client.post("/api/audit", json={"url": "http://127.0.0.1:8000/health"})
    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "blocked_url"


def test_audit_success_with_mocked_crawler(monkeypatch: pytest.MonkeyPatch) -> None:
    sample_html = """
    <html>
      <head>
        <title>Acme Cloud - Product Marketing Intelligence</title>
        <meta name="description" content="Acme Cloud provides automated marketing intelligence, campaign analytics, and technical SEO audits for teams." />
        <script type="application/ld+json">
          {"@context": "https://schema.org", "@type": "WebSite", "name": "Acme Cloud"}
        </script>
      </head>
      <body>
        <h1>Acme Cloud Marketing Platform</h1>
        <h2>Features</h2>
        <img src="/logo.png" alt="Acme Cloud company logo" />
        <a href="/pricing">Pricing</a>
      </body>
    </html>
    """
    pricing_html = """
    <html>
      <head>
        <title>Acme Cloud Pricing - Flexible Team Plans</title>
        <meta name="description" content="Explore transparent monthly and annual pricing tiers for Acme Cloud marketing analytics and SEO monitoring." />
      </head>
      <body>
        <h1>Simple Transparent Pricing</h1>
        <img src="/badge.svg" alt="" role="presentation" />
      </body>
    </html>
    """

    mock_result = CrawlResult(
        seed_url="https://example.com",
        normalized_url="https://example.com/",
        effective_root_url="https://example.com/",
        pages=[
            make_page("https://example.com/", sample_html, internal_links=["https://example.com/pricing"]),
            make_page("https://example.com/pricing", pricing_html),
        ],
        internal_link_edges=[("https://example.com/", "https://example.com/pricing")],
        link_check_cache={
            "https://example.com/": LinkCheckResult("https://example.com/", "https://example.com/", 200),
            "https://example.com/pricing": LinkCheckResult(
                "https://example.com/pricing", "https://example.com/pricing", 200
            ),
        },
        crawled_urls=["https://example.com/", "https://example.com/pricing"],
    )

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr("app.crawler.crawler.WebsiteCrawler.crawl", lambda self, url: mock_result)

    response = client.post("/api/audit", json={"url": "https://example.com"})
    assert response.status_code == 200
    body = response.json()
    assert body["pages_crawled"] == 2
    assert body["overall_seo_score"] > 0
    assert body["title_and_meta"]["pages_analyzed"] == 2
    assert body["broken_internal_links"]["broken_links_count"] == 0
    assert body["recommendations"]["source"] == "python_rule_based"
    assert body["recommendations"]["requires_api_key"] is False
    assert body["recommendations"]["recommendations"]
    assert body["recommendations"]["recommendations"][0]["seo_metric"] == "AI Search Readiness"

    csv_output = build_csv_summary(body)
    assert "Overall SEO Score" in csv_output
    assert "https://example.com/" in csv_output


def test_audit_timeout_returns_504(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise_timeout(self, url: str):
        raise CrawlTimeoutError("Timed out after 10s")

    monkeypatch.setattr("app.crawler.crawler.WebsiteCrawler.crawl", _raise_timeout)
    response = client.post("/api/audit", json={"url": "https://example.com"})
    assert response.status_code == 504
    assert response.json()["error"] == "crawl_timeout"


def test_sample_html_fixture_end_to_end(monkeypatch: pytest.MonkeyPatch) -> None:
    sample_path = Path(__file__).resolve().parent.parent / "sample_data" / "sample.html"
    sample_html = sample_path.read_text(encoding="utf-8")

    mock_result = CrawlResult(
        seed_url="https://example.com",
        normalized_url="https://example.com/",
        effective_root_url="https://example.com/",
        pages=[make_page("https://example.com/", sample_html)],
        internal_link_edges=[],
        link_check_cache={
            "https://example.com/": LinkCheckResult("https://example.com/", "https://example.com/", 200)
        },
        crawled_urls=["https://example.com/"],
    )
    monkeypatch.setattr("app.crawler.crawler.WebsiteCrawler.crawl", lambda self, url: mock_result)

    response = client.post("/api/audit", json={"url": "https://example.com"})
    assert response.status_code == 200
    body = response.json()
    assert body["overall_seo_score"] == 100.0
    assert "Organization" in body["ai_search_readiness"]["detected_schema_types"]
    assert body["recommendations"]["recommendations"] == []
