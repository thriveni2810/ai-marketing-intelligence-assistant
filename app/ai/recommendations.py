"""Gemini AI recommendation engine with deterministic Python fallback."""

from __future__ import annotations

import json
import logging
from typing import Any, Optional

from pydantic import BaseModel, Field, ValidationError

from app.config import Settings, get_settings
from app.schemas.audit import (
    BrokenLinksAnalysis,
    HeadingAnalysis,
    ImageAnalysis,
    RecommendationItem,
    RecommendationsResult,
    ScoringBreakdown,
    StructuredDataAnalysis,
    TitleMetaAnalysis,
)

logger = logging.getLogger(__name__)

PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}
PLACEHOLDER_KEYS = {"", "your_api_key_here", "replace_me", "none", "null"}


class _GeminiRecommendationsPayload(BaseModel):
    """Wrapper schema for validating structured JSON returned by Gemini."""

    recommendations: list[RecommendationItem] = Field(default_factory=list)


def _sort_recommendations(items: list[RecommendationItem]) -> list[RecommendationItem]:
    """Ensure High priority appears first, then Medium, then Low."""
    return sorted(items, key=lambda item: PRIORITY_ORDER.get(item.priority, 3))


def _build_audit_facts_payload(
    website_url: str,
    pages_crawled: int,
    scoring: ScoringBreakdown,
    title_meta: TitleMetaAnalysis,
    broken_links: BrokenLinksAnalysis,
    headings: HeadingAnalysis,
    images: ImageAnalysis,
    structured_data: StructuredDataAnalysis,
) -> dict[str, Any]:
    """Build a compact, strictly factual summary of Python audit results for the LLM."""
    return {
        "website_url": website_url,
        "pages_crawled": pages_crawled,
        "overall_seo_score": scoring.overall_score,
        "score_interpretation": scoring.interpretation,
        "unavailable_metrics": scoring.unavailable_metrics,
        "title_and_meta": {
            "score": title_meta.score,
            "pages_analyzed": title_meta.pages_analyzed,
            "passing_pages": title_meta.passing_pages,
            "missing_titles": title_meta.missing_titles,
            "short_titles": title_meta.short_titles,
            "long_titles": title_meta.long_titles,
            "missing_descriptions": title_meta.missing_descriptions,
            "short_descriptions": title_meta.short_descriptions,
            "long_descriptions": title_meta.long_descriptions,
            "sample_failing_pages": [
                {
                    "url": p.url,
                    "title_status": p.title_status,
                    "title_length": p.title_length,
                    "meta_description_status": p.meta_description_status,
                    "meta_description_length": p.meta_description_length,
                }
                for p in title_meta.page_results
                if p.overall_page_status == "fail"
            ][:10],
        },
        "broken_internal_links": {
            "score": broken_links.score,
            "total_checked": broken_links.total_internal_links_checked,
            "broken_count": broken_links.broken_links_count,
            "inaccessible_count": broken_links.inaccessible_links_count,
            "sample_broken": [item.model_dump() for item in broken_links.broken_links[:10]],
            "sample_inaccessible": [item.model_dump() for item in broken_links.inaccessible_links[:5]],
        },
        "heading_structure": {
            "score": headings.score,
            "pages_missing_h1": headings.pages_missing_h1,
            "pages_multiple_h1": headings.pages_multiple_h1,
            "total_empty_headings": headings.total_empty_headings,
            "pages_with_hierarchy_issues": headings.pages_with_hierarchy_issues,
            "sample_issues": [
                {"url": p.url, "h1_count": p.h1_count, "issues": p.hierarchy_issues}
                for p in headings.page_results
                if p.hierarchy_issues
            ][:10],
        },
        "image_optimization": {
            "score": images.score,
            "total_images": images.total_images,
            "images_missing_alt": images.images_missing_alt,
            "images_empty_alt": images.images_empty_alt,
            "images_descriptive_alt": images.images_descriptive_alt,
            "images_non_descriptive_alt": images.images_non_descriptive_alt,
            "sample_issues": [item.model_dump() for item in images.issues[:10]],
        },
        "ai_search_readiness": {
            "score": structured_data.score,
            "pages_with_structured_data": structured_data.pages_with_structured_data,
            "pages_without_structured_data": structured_data.pages_without_structured_data,
            "pages_with_invalid_json_ld": structured_data.pages_with_invalid_json_ld,
            "detected_schema_types": structured_data.detected_schema_types,
            "sample_invalid_pages": [
                {"url": p.url, "errors": p.invalid_json_ld_errors}
                for p in structured_data.page_results
                if p.invalid_json_ld_errors
            ][:5],
        },
    }


def generate_rule_based_recommendations(
    website_url: str,
    title_meta: TitleMetaAnalysis,
    broken_links: BrokenLinksAnalysis,
    headings: HeadingAnalysis,
    images: ImageAnalysis,
    structured_data: StructuredDataAnalysis,
) -> list[RecommendationItem]:
    """Generate deterministic prioritized recommendations from actual audit findings."""
    items: list[RecommendationItem] = []

    # 1. Broken internal links (High priority)
    if broken_links.broken_links_count > 0:
        sample = broken_links.broken_links[0]
        items.append(
            RecommendationItem(
                priority="High",
                issue=f"Fix {broken_links.broken_links_count} broken internal link reference(s)",
                evidence=(
                    f"Example: {sample.source_page} links to {sample.destination_url} "
                    f"which returned HTTP {sample.status_code}."
                ),
                why_it_matters=(
                    "Broken internal links frustrate visitors, waste search engine crawl budget, "
                    "and prevent link equity from reaching key product or marketing pages."
                ),
                recommended_action=(
                    "Update or remove the broken href targets on the listed source pages, or set up "
                    "301 redirects to the correct live destination URLs."
                ),
                expected_benefit="Restores smooth user navigation and improves crawl efficiency.",
                timeframe="This week (1-2 days)",
            )
        )

    # 2. Missing titles or meta descriptions (High) / length issues (Medium)
    missing_tm_count = title_meta.missing_titles + title_meta.missing_descriptions
    length_tm_count = (
        title_meta.short_titles
        + title_meta.long_titles
        + title_meta.short_descriptions
        + title_meta.long_descriptions
    )
    if missing_tm_count > 0:
        affected = [
            p.url
            for p in title_meta.page_results
            if p.title_status == "missing" or p.meta_description_status == "missing"
        ][:3]
        items.append(
            RecommendationItem(
                priority="High",
                issue="Add missing HTML title tags and/or meta descriptions",
                evidence=(
                    f"Found {title_meta.missing_titles} page(s) missing a <title> and "
                    f"{title_meta.missing_descriptions} page(s) missing a meta description "
                    f"(e.g., {', '.join(affected)})."
                ),
                why_it_matters=(
                    "Title tags and meta descriptions directly shape how pages appear in search "
                    "results and heavily influence organic click-through rates."
                ),
                recommended_action=(
                    "Write unique, descriptive <title> tags (30-60 characters) and compelling "
                    "meta descriptions (70-160 characters) for every missing page."
                ),
                expected_benefit="Improves search snippet relevance and organic click-through rate.",
                timeframe="This week (1-3 days)",
            )
        )
    elif length_tm_count > 0:
        affected = [p.url for p in title_meta.page_results if p.overall_page_status == "fail"][:3]
        items.append(
            RecommendationItem(
                priority="Medium",
                issue="Optimize title tag and meta description lengths",
                evidence=(
                    f"Detected {title_meta.short_titles} short and {title_meta.long_titles} long titles; "
                    f"{title_meta.short_descriptions} short and {title_meta.long_descriptions} long "
                    f"meta descriptions (e.g., {', '.join(affected)})."
                ),
                why_it_matters=(
                    "Titles over 60 chars or descriptions over 160 chars risk truncation in search "
                    "results, while very short tags underuse space to communicate value."
                ),
                recommended_action=(
                    "Edit titles to stay within 30-60 characters and meta descriptions within "
                    "70-160 characters on the flagged pages."
                ),
                expected_benefit="Prevents snippet truncation and improves SERP readability.",
                timeframe="This week (2-4 days)",
            )
        )

    # 3. Heading structure issues
    if headings.pages_missing_h1 > 0 or headings.pages_multiple_h1 > 0:
        affected = [
            p.url for p in headings.page_results if p.h1_count == 0 or p.h1_count > 1
        ][:3]
        items.append(
            RecommendationItem(
                priority="High" if headings.pages_missing_h1 > 0 else "Medium",
                issue="Standardize H1 heading tags across pages",
                evidence=(
                    f"{headings.pages_missing_h1} page(s) lack an H1 and {headings.pages_multiple_h1} "
                    f"page(s) have multiple H1 tags (e.g., {', '.join(affected)})."
                ),
                why_it_matters=(
                    "A single clear H1 helps both visitors and search engines immediately identify "
                    "each page's primary topic."
                ),
                recommended_action=(
                    "Ensure every page has exactly one descriptive H1 tag and demote secondary "
                    "section headers to H2/H3."
                ),
                expected_benefit="Clarifies topical hierarchy for search engines and screen readers.",
                timeframe="This week (2-3 days)",
            )
        )
    elif headings.pages_with_hierarchy_issues > 0 or headings.total_empty_headings > 0:
        items.append(
            RecommendationItem(
                priority="Low",
                issue="Clean up heading hierarchy skips and empty headings",
                evidence=(
                    f"Found {headings.pages_with_hierarchy_issues} page(s) with heading hierarchy "
                    f"issues and {headings.total_empty_headings} empty heading tag(s)."
                ),
                why_it_matters=(
                    "Sequential heading levels (H1 -> H2 -> H3) without empty tags improve content "
                    "scannability and assistive-technology navigation."
                ),
                recommended_action=(
                    "Remove empty heading elements and adjust skipped levels so headings step down cleanly."
                ),
                expected_benefit="Improves accessibility and content structure clarity.",
                timeframe="Next week",
            )
        )

    # 4. Invalid JSON-LD or missing structured data
    if structured_data.pages_with_invalid_json_ld > 0:
        bad_pages = [p.url for p in structured_data.page_results if p.invalid_json_ld_errors][:3]
        items.append(
            RecommendationItem(
                priority="High",
                issue="Repair invalid JSON-LD structured data syntax",
                evidence=(
                    f"{structured_data.pages_with_invalid_json_ld} page(s) contain malformed JSON-LD "
                    f"scripts (e.g., {', '.join(bad_pages)})."
                ),
                why_it_matters=(
                    "Invalid JSON-LD cannot be parsed by search engines or AI crawlers, negating the "
                    "benefit of structured metadata."
                ),
                recommended_action=(
                    "Fix JSON syntax errors (trailing commas, unescaped quotes) and validate the "
                    "updated scripts with a JSON-LD validator."
                ),
                expected_benefit="Ensures machines can reliably parse your page entities and attributes.",
                timeframe="This week (1-2 days)",
            )
        )
    elif structured_data.pages_without_structured_data > 0:
        items.append(
            RecommendationItem(
                priority="Medium",
                issue="Add Schema.org JSON-LD structured data to key pages",
                evidence=(
                    f"{structured_data.pages_without_structured_data} of {structured_data.pages_analyzed} "
                    f"crawled page(s) had no detected JSON-LD or Schema.org markup "
                    f"(detected types so far: {', '.join(structured_data.detected_schema_types) or 'None'})."
                ),
                why_it_matters=(
                    "Machine-readable Schema.org markup (Organization, WebSite, Product, BreadcrumbList) "
                    "helps search engines and AI systems accurately interpret brand and product details."
                ),
                recommended_action=(
                    "Implement valid JSON-LD markup appropriate for each template (e.g., Organization "
                    "and WebSite on the homepage, Product or Article on detail pages)."
                ),
                expected_benefit="Improves machine understanding of brand, offerings, and page context.",
                timeframe="This week (3-5 days)",
            )
        )

    # 5. Image optimization
    if images.score is not None and images.images_missing_alt > 0:
        sample_img = next((i for i in images.issues if i.issue_type == "missing_alt"), None)
        evidence_str = (
            f"{images.images_missing_alt} of {images.total_images} image(s) are missing an alt attribute"
            + (f" (e.g., {sample_img.image_src} on {sample_img.page_url})." if sample_img else ".")
        )
        items.append(
            RecommendationItem(
                priority="Medium",
                issue="Add descriptive ALT attributes to images missing ALT text",
                evidence=evidence_str,
                why_it_matters=(
                    "ALT attributes make visual content accessible to screen readers and give search "
                    "engines context about product and marketing imagery."
                ),
                recommended_action=(
                    "Add concise, descriptive alt text to informative images and explicit alt=\"\" "
                    "to purely decorative icons or spacers."
                ),
                expected_benefit="Improves accessibility compliance and image search visibility.",
                timeframe="This week (2-4 days)",
            )
        )
    elif images.score is not None and images.images_non_descriptive_alt > 0:
        items.append(
            RecommendationItem(
                priority="Low",
                issue="Replace generic image ALT text with descriptive labels",
                evidence=(
                    f"Detected {images.images_non_descriptive_alt} image(s) using generic or "
                    "filename-like ALT text."
                ),
                why_it_matters=(
                    "Placeholder ALT text such as 'image' or filenames adds no semantic value for "
                    "screen readers or image indexing."
                ),
                recommended_action="Rewrite generic ALT labels to describe what the image depicts.",
                expected_benefit="Strengthens page accessibility and image topical relevance.",
                timeframe="Next week",
            )
        )

    # 6. Inaccessible internal links (timeouts/network)
    if broken_links.inaccessible_links_count > 0:
        sample_inacc = broken_links.inaccessible_links[0]
        items.append(
            RecommendationItem(
                priority="Medium",
                issue="Investigate internal links that timed out or failed to respond",
                evidence=(
                    f"{broken_links.inaccessible_links_count} internal link reference(s) could not be "
                    f"verified (e.g., {sample_inacc.destination_url}: {sample_inacc.error_description})."
                ),
                why_it_matters=(
                    "Slow or unreachable internal URLs degrade user experience and may indicate server "
                    "bottlenecks or misconfigured links."
                ),
                recommended_action=(
                    "Manually test the flagged URLs and verify server response times and DNS/SSL health."
                ),
                expected_benefit="Prevents visitor drop-offs caused by slow or unreachable pages.",
                timeframe="This week",
            )
        )

    if not items:
        items.append(
            RecommendationItem(
                priority="Low",
                issue="Maintain current SEO hygiene and monitor new pages",
                evidence=(
                    f"Audit of {website_url} found 0 broken internal links, passing title/meta tags, "
                    "clean heading hierarchy, and valid structured data."
                ),
                why_it_matters=(
                    "Regular audits ensure new product pages and campaigns preserve strong technical SEO."
                ),
                recommended_action=(
                    "Schedule periodic crawls after publishing new landing pages or site updates."
                ),
                expected_benefit="Sustains high search readiness and prevents technical regressions.",
                timeframe="Monthly maintenance",
            )
        )

    return _sort_recommendations(items)


def _build_gemini_prompt(facts: dict[str, Any]) -> str:
    """Create a strict, grounded prompt for Gemini based only on real Python findings."""
    facts_json = json.dumps(facts, indent=2)
    return (
        "You are a senior technical SEO strategist advising a marketing manager.\n"
        "Below are the REAL, Python-computed SEO audit findings for a website.\n\n"
        "STRICT RULES:\n"
        "1. Base every recommendation ONLY on the provided JSON facts and evidence.\n"
        "2. NEVER recalculate, modify, or question the SEO scores.\n"
        "3. NEVER invent issues, URLs, or metrics that are not present in the facts.\n"
        "4. Do NOT claim guaranteed placement in ChatGPT, Perplexity, Google AI Overviews, or Google rich results.\n"
        "5. Provide 3 to 7 concise, prioritized recommendations (High, Medium, or Low) a marketing team can act on this week.\n"
        "6. Return valid JSON matching the schema with a top-level 'recommendations' list.\n\n"
        f"AUDIT FACTS:\n{facts_json}\n"
    )


def generate_recommendations(
    website_url: str,
    pages_crawled: int,
    scoring: ScoringBreakdown,
    title_meta: TitleMetaAnalysis,
    broken_links: BrokenLinksAnalysis,
    headings: HeadingAnalysis,
    images: ImageAnalysis,
    structured_data: StructuredDataAnalysis,
    settings: Optional[Settings] = None,
) -> RecommendationsResult:
    """Generate prioritized SEO recommendations using Gemini, falling back to Python rules."""
    resolved_settings = settings or get_settings()
    api_key = (resolved_settings.gemini_api_key or "").strip()

    fallback_items = generate_rule_based_recommendations(
        website_url=website_url,
        title_meta=title_meta,
        broken_links=broken_links,
        headings=headings,
        images=images,
        structured_data=structured_data,
    )

    if api_key.lower() in PLACEHOLDER_KEYS:
        return RecommendationsResult(
            source="rule_based_fallback",
            model_used=None,
            fallback_reason="GEMINI_API_KEY is not configured; generated deterministic rule-based recommendations.",
            recommendations=fallback_items,
        )

    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        logger.warning("google-genai package unavailable: %s", exc)
        return RecommendationsResult(
            source="rule_based_fallback",
            model_used=None,
            fallback_reason="google-genai SDK is not installed; using deterministic fallback.",
            recommendations=fallback_items,
        )

    facts = _build_audit_facts_payload(
        website_url=website_url,
        pages_crawled=pages_crawled,
        scoring=scoring,
        title_meta=title_meta,
        broken_links=broken_links,
        headings=headings,
        images=images,
        structured_data=structured_data,
    )
    prompt = _build_gemini_prompt(facts)

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=resolved_settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                response_mime_type="application/json",
                response_schema=_GeminiRecommendationsPayload,
            ),
        )
        raw_text = (response.text or "").strip()
        if not raw_text:
            raise ValueError("Gemini returned an empty response.")

        parsed_payload = _GeminiRecommendationsPayload.model_validate_json(raw_text)
        if not parsed_payload.recommendations:
            raise ValueError("Gemini returned an empty recommendations list.")

        sorted_items = _sort_recommendations(parsed_payload.recommendations[:7])
        return RecommendationsResult(
            source="gemini",
            model_used=resolved_settings.gemini_model,
            fallback_reason=None,
            recommendations=sorted_items,
        )
    except (ValidationError, ValueError, json.JSONDecodeError) as exc:
        logger.warning("Gemini response validation failed, falling back to Python rules: %s", exc)
        return RecommendationsResult(
            source="rule_based_fallback",
            model_used=resolved_settings.gemini_model,
            fallback_reason=f"Gemini response validation failed ({exc}); used deterministic fallback.",
            recommendations=fallback_items,
        )
    except Exception as exc:
        # Handle API quota errors (429), network errors, or invalid key errors gracefully
        logger.warning("Gemini API call failed, falling back to Python rules: %s", exc)
        return RecommendationsResult(
            source="rule_based_fallback",
            model_used=resolved_settings.gemini_model,
            fallback_reason=f"Gemini API unavailable ({type(exc).__name__}); used deterministic fallback.",
            recommendations=fallback_items,
        )
