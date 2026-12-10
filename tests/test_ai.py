"""Tests for Gemini AI recommendation engine and deterministic fallback."""

from __future__ import annotations

import json
import sys
from types import SimpleNamespace

import pytest

from app.ai.recommendations import generate_recommendations
from app.config import Settings
from app.schemas.audit import (
    BrokenLinkItem,
    BrokenLinksAnalysis,
    HeadingAnalysis,
    ImageAnalysis,
    StructuredDataAnalysis,
    TitleMetaAnalysis,
    TitleMetaPageResult,
)
from app.seo.scoring import calculate_overall_score


def _sample_analyses():
    tm = TitleMetaAnalysis(
        score=50.0,
        status="fail",
        pages_analyzed=1,
        missing_titles=1,
        page_results=[
            TitleMetaPageResult(
                url="https://example.com/",
                title=None,
                title_length=0,
                title_status="missing",
                meta_description="Valid meta description that easily passes the seventy character minimum limit for testing.",
                meta_description_length=90,
                meta_description_status="pass",
                overall_page_status="fail",
            )
        ],
        explanation="1 missing title",
    )
    bl = BrokenLinksAnalysis(
        score=50.0,
        status="fail",
        total_internal_links_checked=2,
        broken_links_count=1,
        broken_links=[
            BrokenLinkItem(
                source_page="https://example.com/",
                destination_url="https://example.com/dead",
                status_code=404,
                error_description="HTTP 404 Not Found",
            )
        ],
        explanation="1 broken link",
    )
    hd = HeadingAnalysis(score=100.0, status="pass", pages_analyzed=1, explanation="ok")
    im = ImageAnalysis(score=100.0, status="pass", pages_analyzed=1, total_images=1, explanation="ok")
    sd = StructuredDataAnalysis(
        score=0.0,
        status="fail",
        pages_analyzed=1,
        pages_without_structured_data=1,
        explanation="No structured data",
    )
    scoring = calculate_overall_score(tm, bl, hd, im, sd)
    return scoring, tm, bl, hd, im, sd


def _test_settings(api_key: str = "") -> Settings:
    return Settings(
        gemini_api_key=api_key,
        gemini_model="gemini-2.5-flash",
        crawler_max_pages=30,
        crawler_max_depth=3,
        crawler_timeout_seconds=10,
        crawler_request_delay=0.0,
        user_agent="TestBot/1.0",
        api_base_url="http://127.0.0.1:8000",
        log_level="INFO",
    )


def test_gemini_unavailable_fallback_without_api_key() -> None:
    scoring, tm, bl, hd, im, sd = _sample_analyses()
    result = generate_recommendations(
        website_url="https://example.com/",
        pages_crawled=1,
        scoring=scoring,
        title_meta=tm,
        broken_links=bl,
        headings=hd,
        images=im,
        structured_data=sd,
        settings=_test_settings(api_key=""),
    )

    assert result.source == "rule_based_fallback"
    assert len(result.recommendations) >= 2
    assert result.recommendations[0].priority == "High"
    assert any("https://example.com/dead" in r.evidence for r in result.recommendations)


def test_gemini_structured_output_success_and_sorting(monkeypatch: pytest.MonkeyPatch) -> None:
    scoring, tm, bl, hd, im, sd = _sample_analyses()

    mock_payload = {
        "recommendations": [
            {
                "priority": "Low",
                "issue": "Add Product schema",
                "evidence": "0 pages had structured data.",
                "why_it_matters": "Improves machine understanding.",
                "recommended_action": "Add JSON-LD Product markup.",
                "expected_benefit": "Better context for crawlers.",
                "timeframe": "Next week",
            },
            {
                "priority": "High",
                "issue": "Fix 404 internal link to /dead",
                "evidence": "https://example.com/ links to https://example.com/dead (404).",
                "why_it_matters": "Hurts user experience.",
                "recommended_action": "Update or remove the broken link.",
                "expected_benefit": "Restores navigation.",
                "timeframe": "This week",
            },
        ]
    }

    class FakeModels:
        def generate_content(self, **kwargs):
            return SimpleNamespace(text=json.dumps(mock_payload))

    class FakeClient:
        def __init__(self, api_key: str) -> None:
            self.models = FakeModels()

    fake_types = SimpleNamespace(GenerateContentConfig=lambda **kwargs: kwargs)
    fake_genai = SimpleNamespace(Client=FakeClient, types=fake_types)
    fake_google = SimpleNamespace(genai=fake_genai)

    monkeypatch.setitem(sys.modules, "google", fake_google)
    monkeypatch.setitem(sys.modules, "google.genai", fake_genai)
    monkeypatch.setitem(sys.modules, "google.genai.types", fake_types)

    result = generate_recommendations(
        website_url="https://example.com/",
        pages_crawled=1,
        scoring=scoring,
        title_meta=tm,
        broken_links=bl,
        headings=hd,
        images=im,
        structured_data=sd,
        settings=_test_settings(api_key="fake-test-key"),
    )

    assert result.source == "gemini"
    assert result.recommendations[0].priority == "High"
    assert result.recommendations[1].priority == "Low"


def test_gemini_api_error_triggers_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    scoring, tm, bl, hd, im, sd = _sample_analyses()

    class FailingModels:
        def generate_content(self, **kwargs):
            raise RuntimeError("429 RESOURCE_EXHAUSTED")

    class FailingClient:
        def __init__(self, api_key: str) -> None:
            self.models = FailingModels()

    fake_types = SimpleNamespace(GenerateContentConfig=lambda **kwargs: kwargs)
    fake_genai = SimpleNamespace(Client=FailingClient, types=fake_types)
    fake_google = SimpleNamespace(genai=fake_genai)

    monkeypatch.setitem(sys.modules, "google", fake_google)
    monkeypatch.setitem(sys.modules, "google.genai", fake_genai)
    monkeypatch.setitem(sys.modules, "google.genai.types", fake_types)

    result = generate_recommendations(
        website_url="https://example.com/",
        pages_crawled=1,
        scoring=scoring,
        title_meta=tm,
        broken_links=bl,
        headings=hd,
        images=im,
        structured_data=sd,
        settings=_test_settings(api_key="fake-test-key"),
    )

    assert result.source == "rule_based_fallback"
    assert "RuntimeError" in (result.fallback_reason or "")
