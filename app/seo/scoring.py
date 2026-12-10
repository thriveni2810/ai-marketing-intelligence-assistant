"""Overall weighted SEO score calculation with transparent unavailable-metric handling."""

from __future__ import annotations

from typing import Literal

from app.schemas.audit import (
    BrokenLinksAnalysis,
    HeadingAnalysis,
    ImageAnalysis,
    MetricSummary,
    ScoringBreakdown,
    StructuredDataAnalysis,
    TitleMetaAnalysis,
)

METRIC_WEIGHTS: dict[str, float] = {
    "title_and_meta": 0.30,
    "broken_internal_links": 0.25,
    "heading_structure": 0.15,
    "image_optimization": 0.15,
    "ai_search_readiness": 0.15,
}


def interpret_score(score: float) -> tuple[
    Literal["Excellent", "Good", "Needs Improvement", "Poor"],
    Literal["pass", "warning", "fail"],
]:
    """Map a 0-100 overall score to its official label and status."""
    if score >= 90.0:
        return "Excellent", "pass"
    if score >= 75.0:
        return "Good", "pass"
    if score >= 50.0:
        return "Needs Improvement", "warning"
    return "Poor", "fail"


def calculate_overall_score(
    title_and_meta: TitleMetaAnalysis,
    broken_internal_links: BrokenLinksAnalysis,
    heading_structure: HeadingAnalysis,
    image_optimization: ImageAnalysis,
    ai_search_readiness: StructuredDataAnalysis,
) -> ScoringBreakdown:
    """Compute the weighted 0-100 overall SEO score from the five Python-calculated metrics.

    If any metric is marked unavailable (score is None), it is NOT silently awarded 100.
    Instead, its weight is transparently redistributed proportionally across the evaluated
    metrics so the final score remains calibrated on the 0-100 scale.
    """
    metric_specs = [
        ("title_and_meta", "Title and Meta Description", title_and_meta),
        ("broken_internal_links", "Broken Internal Links", broken_internal_links),
        ("heading_structure", "Heading Structure", heading_structure),
        ("image_optimization", "Image Optimization", image_optimization),
        ("ai_search_readiness", "AI Search Readiness", ai_search_readiness),
    ]

    available_weight_sum = sum(
        METRIC_WEIGHTS[key] for key, _, analysis in metric_specs if analysis.score is not None
    )

    summaries: list[MetricSummary] = []
    unavailable_metrics: list[str] = []
    overall_score = 0.0

    for key, display_name, analysis in metric_specs:
        base_weight = METRIC_WEIGHTS[key]
        is_available = analysis.score is not None

        if is_available and available_weight_sum > 0:
            effective_weight = round(base_weight / available_weight_sum, 4)
            weighted_contribution = round(float(analysis.score) * effective_weight, 2)
            overall_score += float(analysis.score) * (base_weight / available_weight_sum)
        else:
            effective_weight = 0.0
            weighted_contribution = None
            unavailable_metrics.append(display_name)

        if key == "broken_internal_links":
            issues_count = analysis.broken_links_count + analysis.inaccessible_links_count
        else:
            issues_count = analysis.issues_count

        summaries.append(
            MetricSummary(
                key=key,
                name=display_name,
                weight=base_weight,
                raw_score=analysis.score,
                effective_weight=effective_weight,
                weighted_contribution=weighted_contribution,
                status=analysis.status,
                issues_count=issues_count,
                short_explanation=analysis.explanation,
                is_available=is_available,
            )
        )

    overall_score = round(min(100.0, max(0.0, overall_score)), 2) if available_weight_sum > 0 else 0.0
    interpretation, overall_status = interpret_score(overall_score)

    if not unavailable_metrics:
        formula_explanation = (
            "Overall SEO Score = (Title & Meta x 0.30) + (Broken Internal Links x 0.25) + "
            "(Heading Structure x 0.15) + (Image Optimization x 0.15) + (AI Search Readiness x 0.15)."
        )
    elif available_weight_sum > 0:
        formula_explanation = (
            f"Unavailable metric(s): {', '.join(unavailable_metrics)}. "
            "No missing metric was awarded a default 100 score; instead, the remaining evaluated "
            f"metrics were normalized across {round(available_weight_sum * 100)}% of base weight."
        )
    else:
        formula_explanation = (
            "None of the five metrics could be evaluated from the crawl; overall score set to 0.0."
        )

    return ScoringBreakdown(
        overall_score=overall_score,
        interpretation=interpretation,
        overall_status=overall_status,
        formula_explanation=formula_explanation,
        unavailable_metrics=unavailable_metrics,
        metrics=summaries,
    )
