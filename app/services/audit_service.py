"""Business-logic orchestrator for running a complete SEO audit."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from app.ai.recommendations import generate_recommendations
from app.config import Settings, get_settings
from app.crawler.crawler import WebsiteCrawler
from app.schemas.audit import AuditRequest, AuditResponse
from app.seo.broken_links import analyze_broken_links
from app.seo.headings import analyze_headings
from app.seo.images import analyze_images
from app.seo.scoring import calculate_overall_score
from app.seo.structured_data import analyze_structured_data
from app.seo.title_meta import analyze_title_and_meta


def run_website_audit(
    request: AuditRequest,
    settings: Optional[Settings] = None,
    crawler: Optional[WebsiteCrawler] = None,
) -> AuditResponse:
    """Execute crawl, five SEO metric analyses, scoring, and AI recommendations."""
    resolved_settings = settings or get_settings()

    active_crawler = crawler or WebsiteCrawler(
        max_pages=request.max_pages,
        max_depth=request.max_depth,
        timeout_seconds=resolved_settings.crawler_timeout_seconds,
        request_delay=request.request_delay,
        user_agent=resolved_settings.user_agent,
    )

    crawl_result = active_crawler.crawl(request.url)

    title_meta = analyze_title_and_meta(crawl_result.pages)
    broken_links = analyze_broken_links(crawl_result)
    headings = analyze_headings(crawl_result.pages)
    images = analyze_images(crawl_result.pages)
    structured_data = analyze_structured_data(crawl_result.pages)

    scoring_breakdown = calculate_overall_score(
        title_and_meta=title_meta,
        broken_internal_links=broken_links,
        heading_structure=headings,
        image_optimization=images,
        ai_search_readiness=structured_data,
    )

    recommendations = generate_recommendations(
        website_url=crawl_result.effective_root_url,
        pages_crawled=len(crawl_result.pages),
        scoring=scoring_breakdown,
        title_meta=title_meta,
        broken_links=broken_links,
        headings=headings,
        images=images,
        structured_data=structured_data,
        settings=resolved_settings,
    )

    return AuditResponse(
        website_url=request.url,
        normalized_url=crawl_result.effective_root_url,
        audit_timestamp=datetime.now(timezone.utc).isoformat(),
        pages_crawled=len(crawl_result.pages),
        pages_failed=len(crawl_result.failed_pages),
        overall_seo_score=scoring_breakdown.overall_score,
        score_interpretation=scoring_breakdown.interpretation,
        overall_status=scoring_breakdown.overall_status,
        scoring_breakdown=scoring_breakdown,
        title_and_meta=title_meta,
        broken_internal_links=broken_links,
        heading_structure=headings,
        image_optimization=images,
        ai_search_readiness=structured_data,
        recommendations=recommendations,
        crawled_urls=crawl_result.crawled_urls,
        crawl_warnings=crawl_result.warnings,
        crawl_errors=crawl_result.errors,
    )
