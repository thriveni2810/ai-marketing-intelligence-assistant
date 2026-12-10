"""Tests for the built-in Python SEO recommendation engine (no external API key required)."""

from __future__ import annotations

import pytest

from app.ai.recommendations import (
    BaseRecommendationEngine,
    PythonRuleBasedRecommendationEngine,
    generate_recommendations,
)
from app.schemas.audit import (
    BrokenLinkItem,
    BrokenLinksAnalysis,
    HeadingAnalysis,
    HeadingPageResult,
    ImageAnalysis,
    ImagePageIssue,
    StructuredDataAnalysis,
    StructuredDataPageResult,
    TitleMetaAnalysis,
    TitleMetaPageResult,
)


def test_recommendations_generated_for_all_detected_issue_types(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    tm = TitleMetaAnalysis(
        score=25.0,
        status="fail",
        pages_analyzed=2,
        missing_titles=1,
        short_titles=1,
        missing_descriptions=1,
        long_descriptions=1,
        page_results=[
            TitleMetaPageResult(
                url="https://example.com/",
                title=None,
                title_length=0,
                title_status="missing",
                meta_description=None,
                meta_description_length=0,
                meta_description_status="missing",
                overall_page_status="fail",
            ),
            TitleMetaPageResult(
                url="https://example.com/blog",
                title="Blog",
                title_length=4,
                title_status="too_short",
                meta_description="A" * 190,
                meta_description_length=190,
                meta_description_status="too_long",
                overall_page_status="fail",
            ),
        ],
        explanation="Multiple title and meta issues",
    )
    bl = BrokenLinksAnalysis(
        score=50.0,
        status="fail",
        total_internal_links_checked=4,
        broken_links_count=2,
        broken_links=[
            BrokenLinkItem(
                source_page="https://example.com/",
                destination_url="https://example.com/dead-1",
                status_code=404,
                error_description="HTTP 404 Not Found",
            ),
            BrokenLinkItem(
                source_page="https://example.com/",
                destination_url="https://example.com/dead-2",
                status_code=500,
                error_description="HTTP 500 Server Error",
            ),
        ],
        explanation="2 broken links",
    )
    hd = HeadingAnalysis(
        score=40.0,
        status="fail",
        pages_analyzed=2,
        pages_missing_h1=1,
        pages_multiple_h1=1,
        total_empty_headings=1,
        pages_with_hierarchy_issues=2,
        page_results=[
            HeadingPageResult(
                url="https://example.com/",
                h1_count=0,
                hierarchy_issues=["Missing H1 heading tag.", "Skipped heading hierarchy level(s): H2 -> H4."],
                empty_headings_count=1,
                status="fail",
            ),
            HeadingPageResult(
                url="https://example.com/blog",
                h1_count=2,
                hierarchy_issues=["Multiple H1 heading tags found (2)."],
                status="fail",
            ),
        ],
        explanation="Heading issues",
    )
    im = ImageAnalysis(
        score=50.0,
        status="fail",
        pages_analyzed=2,
        total_images=2,
        images_missing_alt=1,
        images_descriptive_alt=1,
        issues_count=1,
        issues=[
            ImagePageIssue(
                page_url="https://example.com/",
                image_src="/hero.png",
                issue_type="missing_alt",
                detail="Missing alt attribute",
            )
        ],
        explanation="1 missing alt",
    )
    sd = StructuredDataAnalysis(
        score=0.0,
        status="fail",
        pages_analyzed=2,
        pages_with_structured_data=0,
        pages_without_structured_data=2,
        pages_with_invalid_json_ld=1,
        page_results=[
            StructuredDataPageResult(
                url="https://example.com/",
                has_structured_data=False,
                json_ld_blocks=1,
                invalid_json_ld_count=1,
                invalid_json_ld_errors=["JSON-LD block #1 syntax error: Expecting value (line 2)."],
                status="fail",
            ),
            StructuredDataPageResult(
                url="https://example.com/blog",
                has_structured_data=False,
                status="fail",
            ),
        ],
        explanation="Missing and invalid JSON-LD",
    )

    result = generate_recommendations(
        website_url="https://example.com/",
        pages_crawled=2,
        title_meta=tm,
        broken_links=bl,
        headings=hd,
        images=im,
        structured_data=sd,
    )

    assert result.source == "python_rule_based"
    assert result.requires_api_key is False
    assert len(result.recommendations) >= 10

    # High-priority items must appear before Medium, and Medium before Low
    priority_ranks = [{"High": 0, "Medium": 1, "Low": 2}[r.priority] for r in result.recommendations]
    assert priority_ranks == sorted(priority_ranks)
    assert result.recommendations[0].priority == "High"

    issues_joined = " | ".join(r.issue.lower() for r in result.recommendations)
    assert "broken internal link" in issues_joined
    assert "missing html title" in issues_joined
    assert "title tag(s) outside" in issues_joined
    assert "missing meta descriptions" in issues_joined
    assert "meta description(s) outside" in issues_joined
    assert "primary h1" in issues_joined
    assert "multiple h1" in issues_joined
    assert "heading hierarchy" in issues_joined
    assert "missing alt" in issues_joined
    assert "invalid json-ld" in issues_joined
    assert "schema.org structured data" in issues_joined

    # Every recommendation must include required fields including seo_metric
    for rec in result.recommendations:
        assert rec.seo_metric
        assert rec.evidence
        assert rec.why_it_matters
        assert rec.recommended_action
        assert rec.expected_benefit
        assert rec.timeframe


def test_no_recommendations_generated_for_clean_audit() -> None:
    tm = TitleMetaAnalysis(score=100.0, status="pass", pages_analyzed=1, passing_pages=1, explanation="clean")
    bl = BrokenLinksAnalysis(score=100.0, status="pass", total_internal_links_checked=3, explanation="clean")
    hd = HeadingAnalysis(score=100.0, status="pass", pages_analyzed=1, explanation="clean")
    im = ImageAnalysis(
        score=100.0,
        status="pass",
        pages_analyzed=1,
        total_images=2,
        images_with_alt=2,
        images_descriptive_alt=2,
        explanation="clean",
    )
    sd = StructuredDataAnalysis(
        score=100.0,
        status="pass",
        pages_analyzed=1,
        pages_with_structured_data=1,
        pages_without_structured_data=0,
        detected_schema_types=["Organization"],
        explanation="clean",
    )

    result = generate_recommendations(
        website_url="https://example.com/",
        pages_crawled=1,
        title_meta=tm,
        broken_links=bl,
        headings=hd,
        images=im,
        structured_data=sd,
    )

    assert result.source == "python_rule_based"
    assert result.recommendations == []


def test_empty_audit_results_handled_cleanly() -> None:
    result = generate_recommendations(
        website_url="https://example.com/",
        pages_crawled=0,
        title_meta=TitleMetaAnalysis(score=None, status="unavailable", pages_analyzed=0, explanation="none"),
        broken_links=BrokenLinksAnalysis(score=None, status="unavailable", explanation="none"),
        headings=HeadingAnalysis(score=None, status="unavailable", pages_analyzed=0, explanation="none"),
        images=ImageAnalysis(score=None, status="unavailable", pages_analyzed=0, explanation="none"),
        structured_data=StructuredDataAnalysis(score=None, status="unavailable", pages_analyzed=0, explanation="none"),
    )

    assert result.source == "python_rule_based"
    assert result.requires_api_key is False
    assert result.recommendations == []
    assert issubclass(PythonRuleBasedRecommendationEngine, BaseRecommendationEngine)
