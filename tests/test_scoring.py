"""Tests for overall weighted SEO scoring and unavailable metric handling."""

from __future__ import annotations

from app.schemas.audit import (
    BrokenLinksAnalysis,
    HeadingAnalysis,
    ImageAnalysis,
    StructuredDataAnalysis,
    TitleMetaAnalysis,
)
from app.seo.scoring import calculate_overall_score


def test_overall_seo_score_weighted_calculation() -> None:
    tm = TitleMetaAnalysis(score=80.0, status="warning", pages_analyzed=1, explanation="ok")
    bl = BrokenLinksAnalysis(score=100.0, status="pass", total_internal_links_checked=4, explanation="ok")
    hd = HeadingAnalysis(score=60.0, status="fail", pages_analyzed=1, explanation="ok")
    im = ImageAnalysis(score=80.0, status="warning", pages_analyzed=1, total_images=2, explanation="ok")
    sd = StructuredDataAnalysis(score=100.0, status="pass", pages_analyzed=1, explanation="ok")

    breakdown = calculate_overall_score(tm, bl, hd, im, sd)
    # 80*0.30 + 100*0.25 + 60*0.15 + 80*0.15 + 100*0.15 = 24 + 25 + 9 + 12 + 15 = 85.0
    assert breakdown.overall_score == 85.0
    assert breakdown.interpretation == "Good"
    assert breakdown.overall_status == "pass"
    assert breakdown.unavailable_metrics == []


def test_missing_metric_is_not_awarded_100_and_weights_rebalance() -> None:
    tm = TitleMetaAnalysis(score=80.0, status="warning", pages_analyzed=1, explanation="ok")
    bl = BrokenLinksAnalysis(score=80.0, status="warning", total_internal_links_checked=2, explanation="ok")
    hd = HeadingAnalysis(score=80.0, status="warning", pages_analyzed=1, explanation="ok")
    # Image metric unavailable (0 images on page)
    im = ImageAnalysis(
        score=None,
        status="unavailable",
        pages_analyzed=1,
        total_images=0,
        explanation="No images found",
        unavailable_reason="No images",
    )
    sd = StructuredDataAnalysis(score=80.0, status="pass", pages_analyzed=1, explanation="ok")

    breakdown = calculate_overall_score(tm, bl, hd, im, sd)
    assert breakdown.unavailable_metrics == ["Image Optimization"]
    # Available metrics all scored 80.0 across 85% base weight -> normalized weighted score = 80.0
    assert breakdown.overall_score == 80.0
    image_summary = next(m for m in breakdown.metrics if m.key == "image_optimization")
    assert image_summary.raw_score is None
    assert image_summary.is_available is False
    assert image_summary.effective_weight == 0.0
