"""Pydantic data models for the AI Marketing Intelligence Assistant."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


class AuditRequest(BaseModel):
    """Request payload for starting an SEO audit."""

    url: str = Field(..., description="Public HTTP or HTTPS website URL to audit.")
    max_pages: int = Field(default=30, ge=1, le=100, description="Maximum number of internal pages to crawl.")
    max_depth: int = Field(default=3, ge=0, le=10, description="Maximum crawl depth starting from the seed URL.")
    request_delay: float = Field(
        default=0.25,
        ge=0.0,
        le=5.0,
        description="Delay in seconds between consecutive HTTP requests.",
    )

    @field_validator("url")
    @classmethod
    def validate_url_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Website URL must not be empty.")
        return cleaned


class CrawledPage(BaseModel):
    """Represents a single crawled page and its extracted crawl metadata."""

    url: str
    final_url: str
    status_code: Optional[int] = None
    depth: int = 0
    content_type: Optional[str] = None
    html: Optional[str] = None
    canonical_url: Optional[str] = None
    internal_links: list[str] = Field(default_factory=list)
    external_links: list[str] = Field(default_factory=list)
    redirect_chain: list[str] = Field(default_factory=list)
    error: Optional[str] = None
    error_type: Optional[str] = None  # e.g., "http_error", "timeout", "connection_error", "ssrf_blocked"
    fetch_time_ms: float = 0.0


class TitleMetaPageResult(BaseModel):
    """Page-level title tag and meta description evaluation."""

    url: str
    title: Optional[str] = None
    title_length: int = 0
    title_status: Literal["pass", "missing", "too_short", "too_long"]
    meta_description: Optional[str] = None
    meta_description_length: int = 0
    meta_description_status: Literal["pass", "missing", "too_short", "too_long"]
    overall_page_status: Literal["pass", "fail"]


class TitleMetaAnalysis(BaseModel):
    """Aggregate Title Tag and Meta Description metric results."""

    score: Optional[float] = None
    status: Literal["pass", "warning", "fail", "unavailable"]
    pages_analyzed: int = 0
    passing_pages: int = 0
    issues_count: int = 0
    missing_titles: int = 0
    short_titles: int = 0
    long_titles: int = 0
    missing_descriptions: int = 0
    short_descriptions: int = 0
    long_descriptions: int = 0
    page_results: list[TitleMetaPageResult] = Field(default_factory=list)
    explanation: str
    unavailable_reason: Optional[str] = None


class BrokenLinkItem(BaseModel):
    """A confirmed broken internal link returning HTTP 4xx or 5xx."""

    source_page: str
    destination_url: str
    status_code: int
    error_description: str


class InaccessibleLinkItem(BaseModel):
    """An internal link whose destination could not be reached (timeout/network/SSRF)."""

    source_page: str
    destination_url: str
    error_description: str


class BrokenLinksAnalysis(BaseModel):
    """Aggregate Broken Internal Links metric results."""

    score: Optional[float] = None
    status: Literal["pass", "warning", "fail", "unavailable"]
    total_internal_links_checked: int = 0
    broken_links_count: int = 0
    inaccessible_links_count: int = 0
    broken_links: list[BrokenLinkItem] = Field(default_factory=list)
    inaccessible_links: list[InaccessibleLinkItem] = Field(default_factory=list)
    explanation: str
    unavailable_reason: Optional[str] = None


class HeadingPageResult(BaseModel):
    """Page-level H1-H6 heading structure evaluation."""

    url: str
    h1_count: int = 0
    h1_texts: list[str] = Field(default_factory=list)
    heading_counts: dict[str, int] = Field(default_factory=dict)
    empty_headings_count: int = 0
    hierarchy_issues: list[str] = Field(default_factory=list)
    status: Literal["pass", "warning", "fail"]


class HeadingAnalysis(BaseModel):
    """Aggregate Heading Structure metric results."""

    score: Optional[float] = None
    status: Literal["pass", "warning", "fail", "unavailable"]
    pages_analyzed: int = 0
    pages_missing_h1: int = 0
    pages_multiple_h1: int = 0
    total_empty_headings: int = 0
    pages_with_hierarchy_issues: int = 0
    issues_count: int = 0
    page_results: list[HeadingPageResult] = Field(default_factory=list)
    explanation: str
    unavailable_reason: Optional[str] = None


class ImagePageIssue(BaseModel):
    """An image accessibility/optimization finding on a crawled page."""

    page_url: str
    image_src: str
    issue_type: Literal["missing_alt", "empty_alt", "non_descriptive_alt"]
    alt_text: Optional[str] = None
    detail: str


class ImageAnalysis(BaseModel):
    """Aggregate Image Optimization metric results."""

    score: Optional[float] = None
    status: Literal["pass", "warning", "fail", "unavailable"]
    pages_analyzed: int = 0
    total_images: int = 0
    images_with_alt: int = 0
    images_missing_alt: int = 0
    images_empty_alt: int = 0
    images_descriptive_alt: int = 0
    images_non_descriptive_alt: int = 0
    issues_count: int = 0
    issues: list[ImagePageIssue] = Field(default_factory=list)
    explanation: str
    unavailable_reason: Optional[str] = None


class StructuredDataPageResult(BaseModel):
    """Page-level JSON-LD / Schema.org structured data findings."""

    url: str
    has_structured_data: bool = False
    json_ld_blocks: int = 0
    schema_types: list[str] = Field(default_factory=list)
    has_schema_org_ref: bool = False
    invalid_json_ld_count: int = 0
    invalid_json_ld_errors: list[str] = Field(default_factory=list)
    status: Literal["pass", "warning", "fail"]


class StructuredDataAnalysis(BaseModel):
    """Aggregate AI Search Readiness / Structured Data metric results."""

    score: Optional[float] = None
    status: Literal["pass", "warning", "fail", "unavailable"]
    pages_analyzed: int = 0
    pages_with_structured_data: int = 0
    pages_without_structured_data: int = 0
    pages_with_invalid_json_ld: int = 0
    detected_schema_types: list[str] = Field(default_factory=list)
    schema_type_counts: dict[str, int] = Field(default_factory=dict)
    issues_count: int = 0
    page_results: list[StructuredDataPageResult] = Field(default_factory=list)
    explanation: str
    unavailable_reason: Optional[str] = None


class MetricSummary(BaseModel):
    """Summary card representation of a single SEO metric."""

    key: str
    name: str
    weight: float
    raw_score: Optional[float] = None
    effective_weight: float
    weighted_contribution: Optional[float] = None
    status: Literal["pass", "warning", "fail", "unavailable"]
    issues_count: int = 0
    short_explanation: str
    is_available: bool = True


class ScoringBreakdown(BaseModel):
    """Transparent breakdown of the overall 0-100 SEO score."""

    overall_score: float
    interpretation: Literal["Excellent", "Good", "Needs Improvement", "Poor"]
    overall_status: Literal["pass", "warning", "fail"]
    formula_explanation: str
    unavailable_metrics: list[str] = Field(default_factory=list)
    metrics: list[MetricSummary] = Field(default_factory=list)


class RecommendationItem(BaseModel):
    """Single prioritized SEO recommendation grounded in crawler findings."""

    priority: Literal["High", "Medium", "Low"]
    seo_metric: str
    issue: str
    evidence: str
    why_it_matters: str
    recommended_action: str
    expected_benefit: str
    timeframe: str


class RecommendationsResult(BaseModel):
    """Container for recommendations generated by the built-in Python engine."""

    source: str = "python_rule_based"
    engine_description: str = (
        "Powered by the built-in Python recommendation engine. No external API key required."
    )
    requires_api_key: bool = False
    recommendations: list[RecommendationItem] = Field(default_factory=list)


class AuditResponse(BaseModel):
    """Complete structured SEO audit response returned by POST /api/audit."""

    website_url: str
    normalized_url: str
    audit_timestamp: str
    pages_crawled: int
    pages_failed: int
    overall_seo_score: float
    score_interpretation: Literal["Excellent", "Good", "Needs Improvement", "Poor"]
    overall_status: Literal["pass", "warning", "fail"]
    scoring_breakdown: ScoringBreakdown
    title_and_meta: TitleMetaAnalysis
    broken_internal_links: BrokenLinksAnalysis
    heading_structure: HeadingAnalysis
    image_optimization: ImageAnalysis
    ai_search_readiness: StructuredDataAnalysis
    recommendations: RecommendationsResult
    crawled_urls: list[str] = Field(default_factory=list)
    crawl_warnings: list[str] = Field(default_factory=list)
    crawl_errors: list[str] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    """Structured error response for failed API requests."""

    error: str
    detail: str
    status_code: int
