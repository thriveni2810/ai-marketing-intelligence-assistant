"""Built-in Python SEO recommendation engine (works completely offline without any API key).

Kept modular behind BaseRecommendationEngine so an optional LLM provider can be
plugged in later without changing callers or API routes.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal, Optional

from app.schemas.audit import (
    BrokenLinksAnalysis,
    HeadingAnalysis,
    ImageAnalysis,
    RecommendationItem,
    RecommendationsResult,
    StructuredDataAnalysis,
    TitleMetaAnalysis,
)

PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


@dataclass(frozen=True)
class AuditFindingsBundle:
    """Typed container of completed Python SEO metric analyses."""

    website_url: str
    pages_crawled: int
    title_meta: TitleMetaAnalysis
    broken_links: BrokenLinksAnalysis
    headings: HeadingAnalysis
    images: ImageAnalysis
    structured_data: StructuredDataAnalysis


class BaseRecommendationEngine(ABC):
    """Abstract interface allowing future optional recommendation providers."""

    @abstractmethod
    def generate(self, findings: AuditFindingsBundle) -> RecommendationsResult:
        """Produce prioritized SEO recommendations strictly from verified audit findings."""


@dataclass
class _ScoredRecommendation:
    """Internal wrapper pairing a RecommendationItem with its issue volume for sorting."""

    item: RecommendationItem
    issue_volume: int


class PythonRuleBasedRecommendationEngine(BaseRecommendationEngine):
    """Deterministic Python rule engine that converts real audit findings into prioritized advice."""

    def generate(self, findings: AuditFindingsBundle) -> RecommendationsResult:
        if findings.pages_crawled <= 0:
            return RecommendationsResult(
                source="python_rule_based",
                engine_description=(
                    "Powered by the built-in Python recommendation engine. No external API key required."
                ),
                requires_api_key=False,
                recommendations=[],
            )

        candidates: list[_ScoredRecommendation] = []

        self._check_broken_links(findings.broken_links, candidates)
        self._check_title_and_meta(findings.title_meta, candidates)
        self._check_headings(findings.headings, candidates)
        self._check_images(findings.images, candidates)
        self._check_structured_data(findings.structured_data, candidates)

        # Sort High -> Medium -> Low, then by higher issue volume first
        candidates.sort(
            key=lambda entry: (
                PRIORITY_ORDER.get(entry.item.priority, 3),
                -entry.issue_volume,
            )
        )

        return RecommendationsResult(
            source="python_rule_based",
            engine_description=(
                "Powered by the built-in Python recommendation engine. No external API key required."
            ),
            requires_api_key=False,
            recommendations=[entry.item for entry in candidates],
        )

    @staticmethod
    def _check_broken_links(
        broken_links: BrokenLinksAnalysis,
        candidates: list[_ScoredRecommendation],
    ) -> None:
        if broken_links.broken_links_count > 0:
            examples = [
                f"{b.source_page} -> {b.destination_url} (HTTP {b.status_code})"
                for b in broken_links.broken_links[:3]
            ]
            candidates.append(
                _ScoredRecommendation(
                    issue_volume=broken_links.broken_links_count * 3,
                    item=RecommendationItem(
                        priority="High",
                        seo_metric="Broken Internal Links",
                        issue=f"Fix {broken_links.broken_links_count} broken internal link reference(s)",
                        evidence=f"Confirmed 4xx/5xx internal links: {'; '.join(examples)}.",
                        why_it_matters=(
                            "Broken internal links frustrate visitors, waste search crawler budget, "
                            "and stop authority from flowing to key product pages."
                        ),
                        recommended_action=(
                            "Update or remove the broken href targets on the affected source pages, "
                            "or configure 301 redirects to live destination pages."
                        ),
                        expected_benefit="Restores seamless navigation and prevents wasted crawl budget.",
                        timeframe="This week (1-2 days)",
                    ),
                )
            )

        if broken_links.inaccessible_links_count > 0:
            examples = [
                f"{i.destination_url} ({i.error_description})"
                for i in broken_links.inaccessible_links[:3]
            ]
            candidates.append(
                _ScoredRecommendation(
                    issue_volume=broken_links.inaccessible_links_count,
                    item=RecommendationItem(
                        priority="Medium",
                        seo_metric="Broken Internal Links",
                        issue=f"Investigate {broken_links.inaccessible_links_count} unreachable internal link(s)",
                        evidence=f"Timed-out or unreachable destinations: {'; '.join(examples)}.",
                        why_it_matters=(
                            "Slow or unreachable internal destinations degrade user experience and may "
                            "indicate server timeouts or misconfigured URLs."
                        ),
                        recommended_action=(
                            "Verify server health, SSL configuration, and response latency for the flagged URLs."
                        ),
                        expected_benefit="Improves site reliability and prevents visitor drop-offs.",
                        timeframe="This week (2-3 days)",
                    ),
                )
            )

    @staticmethod
    def _check_title_and_meta(
        title_meta: TitleMetaAnalysis,
        candidates: list[_ScoredRecommendation],
    ) -> None:
        if title_meta.pages_analyzed == 0:
            return

        if title_meta.missing_titles > 0:
            urls = [p.url for p in title_meta.page_results if p.title_status == "missing"][:3]
            candidates.append(
                _ScoredRecommendation(
                    issue_volume=title_meta.missing_titles * 3,
                    item=RecommendationItem(
                        priority="High",
                        seo_metric="Title Tag and Meta Description",
                        issue=f"Add missing HTML title tags on {title_meta.missing_titles} page(s)",
                        evidence=f"Pages missing a <title> tag: {', '.join(urls)}.",
                        why_it_matters=(
                            "The HTML <title> tag is one of the strongest on-page ranking signals and "
                            "acts as the clickable headline in search results."
                        ),
                        recommended_action=(
                            "Write a unique, descriptive <title> tag between 30 and 60 characters for "
                            "every flagged page."
                        ),
                        expected_benefit="Improves keyword relevance and organic click-through rates.",
                        timeframe="This week (1-2 days)",
                    ),
                )
            )

        incorrect_titles = title_meta.short_titles + title_meta.long_titles
        if incorrect_titles > 0:
            examples = [
                f"{p.url} ({p.title_length} chars, {p.title_status})"
                for p in title_meta.page_results
                if p.title_status in ("too_short", "too_long")
            ][:3]
            priority: Literal["High", "Medium", "Low"] = (
                "High" if incorrect_titles >= max(3, title_meta.pages_analyzed // 2 + 1) else "Medium"
            )
            candidates.append(
                _ScoredRecommendation(
                    issue_volume=incorrect_titles,
                    item=RecommendationItem(
                        priority=priority,
                        seo_metric="Title Tag and Meta Description",
                        issue=f"Adjust {incorrect_titles} title tag(s) outside the 30-60 character target",
                        evidence=(
                            f"Found {title_meta.short_titles} short (<30) and {title_meta.long_titles} "
                            f"long (>60) titles: {'; '.join(examples)}."
                        ),
                        why_it_matters=(
                            "Overly long titles get truncated in search snippets, while very short "
                            "titles miss opportunities to communicate product value."
                        ),
                        recommended_action=(
                            "Rewrite the flagged <title> tags to stay within 30-60 characters while "
                            "keeping primary product keywords near the front."
                        ),
                        expected_benefit="Prevents headline truncation and boosts search snippet clarity.",
                        timeframe="This week (2-3 days)",
                    ),
                )
            )

        if title_meta.missing_descriptions > 0:
            urls = [
                p.url for p in title_meta.page_results if p.meta_description_status == "missing"
            ][:3]
            priority = (
                "High" if title_meta.missing_descriptions >= max(2, title_meta.pages_analyzed // 2) else "Medium"
            )
            candidates.append(
                _ScoredRecommendation(
                    issue_volume=title_meta.missing_descriptions * 2,
                    item=RecommendationItem(
                        priority=priority,
                        seo_metric="Title Tag and Meta Description",
                        issue=f"Add missing meta descriptions on {title_meta.missing_descriptions} page(s)",
                        evidence=f"Pages missing <meta name=\"description\">: {', '.join(urls)}.",
                        why_it_matters=(
                            "Meta descriptions summarize page value in search results and directly "
                            "influence whether users click your listing."
                        ),
                        recommended_action=(
                            "Create concise, persuasive meta descriptions (70-160 characters) for "
                            "each page missing one."
                        ),
                        expected_benefit="Increases organic click-through rate from search results.",
                        timeframe="This week (1-3 days)",
                    ),
                )
            )

        incorrect_descriptions = title_meta.short_descriptions + title_meta.long_descriptions
        if incorrect_descriptions > 0:
            examples = [
                f"{p.url} ({p.meta_description_length} chars, {p.meta_description_status})"
                for p in title_meta.page_results
                if p.meta_description_status in ("too_short", "too_long")
            ][:3]
            candidates.append(
                _ScoredRecommendation(
                    issue_volume=incorrect_descriptions,
                    item=RecommendationItem(
                        priority="Medium",
                        seo_metric="Title Tag and Meta Description",
                        issue=f"Optimize {incorrect_descriptions} meta description(s) outside 70-160 characters",
                        evidence=(
                            f"Found {title_meta.short_descriptions} short (<70) and "
                            f"{title_meta.long_descriptions} long (>160) descriptions: {'; '.join(examples)}."
                        ),
                        why_it_matters=(
                            "Descriptions above 160 characters risk truncation, while descriptions under "
                            "70 characters underutilize available SERP preview space."
                        ),
                        recommended_action=(
                            "Edit the flagged meta descriptions so each falls cleanly between 70 and 160 "
                            "characters with a clear call to action."
                        ),
                        expected_benefit="Improves search snippet completeness and messaging consistency.",
                        timeframe="This week (2-4 days)",
                    ),
                )
            )

    @staticmethod
    def _check_headings(
        headings: HeadingAnalysis,
        candidates: list[_ScoredRecommendation],
    ) -> None:
        if headings.pages_analyzed == 0:
            return

        if headings.pages_missing_h1 > 0:
            urls = [p.url for p in headings.page_results if p.h1_count == 0][:3]
            candidates.append(
                _ScoredRecommendation(
                    issue_volume=headings.pages_missing_h1 * 2,
                    item=RecommendationItem(
                        priority="High",
                        seo_metric="Heading Structure",
                        issue=f"Add a primary H1 heading to {headings.pages_missing_h1} page(s)",
                        evidence=f"Pages with 0 H1 tags: {', '.join(urls)}.",
                        why_it_matters=(
                            "A clear H1 tag tells visitors, screen readers, and search engines the "
                            "primary topic of the page immediately."
                        ),
                        recommended_action=(
                            "Add exactly one descriptive <h1> heading near the top of the main content "
                            "area on each flagged page."
                        ),
                        expected_benefit="Strengthens topical focus and accessibility compliance.",
                        timeframe="This week (1-2 days)",
                    ),
                )
            )

        if headings.pages_multiple_h1 > 0:
            examples = [
                f"{p.url} ({p.h1_count} H1s)" for p in headings.page_results if p.h1_count > 1
            ][:3]
            candidates.append(
                _ScoredRecommendation(
                    issue_volume=headings.pages_multiple_h1,
                    item=RecommendationItem(
                        priority="Medium",
                        seo_metric="Heading Structure",
                        issue=f"Consolidate multiple H1 tags on {headings.pages_multiple_h1} page(s)",
                        evidence=f"Pages containing multiple H1 tags: {', '.join(examples)}.",
                        why_it_matters=(
                            "Multiple H1 tags dilute the primary page topic and can confuse assistive "
                            "technologies navigating page sections."
                        ),
                        recommended_action=(
                            "Keep one primary <h1> per page and convert secondary <h1> elements to <h2>."
                        ),
                        expected_benefit="Creates a cleaner document outline for users and crawlers.",
                        timeframe="This week (2-3 days)",
                    ),
                )
            )

        structural_pages = [
            p
            for p in headings.page_results
            if p.empty_headings_count > 0
            or any(
                issue.startswith("First heading") or issue.startswith("Skipped heading")
                for issue in p.hierarchy_issues
            )
        ]
        if structural_pages:
            examples = [
                f"{p.url}: {'; '.join(i for i in p.hierarchy_issues if not i.startswith('Missing H1') and not i.startswith('Multiple H1'))}"
                for p in structural_pages[:2]
            ]
            priority: Literal["High", "Medium", "Low"] = (
                "Medium" if len(structural_pages) >= 3 else "Low"
            )
            candidates.append(
                _ScoredRecommendation(
                    issue_volume=len(structural_pages) + headings.total_empty_headings,
                    item=RecommendationItem(
                        priority=priority,
                        seo_metric="Heading Structure",
                        issue=f"Fix heading hierarchy and empty headings on {len(structural_pages)} page(s)",
                        evidence=(
                            f"Detected {headings.total_empty_headings} empty heading(s) and structural "
                            f"jumps across {len(structural_pages)} page(s) (e.g., {' | '.join(examples)})."
                        ),
                        why_it_matters=(
                            "Sequential headings (H1 -> H2 -> H3) without empty tags help users scan "
                            "content and allow screen readers to jump cleanly between sections."
                        ),
                        recommended_action=(
                            "Remove empty heading elements, place the primary H1 before lower-level "
                            "headings, and avoid skipping heading levels."
                        ),
                        expected_benefit="Improves content readability and WCAG accessibility structure.",
                        timeframe="Next week",
                    ),
                )
            )

    @staticmethod
    def _check_images(
        images: ImageAnalysis,
        candidates: list[_ScoredRecommendation],
    ) -> None:
        if images.score is None or images.total_images == 0:
            return

        if images.images_missing_alt > 0:
            missing_samples = [
                f"{i.image_src} (on {i.page_url})"
                for i in images.issues
                if i.issue_type == "missing_alt"
            ][:3]
            missing_ratio = images.images_missing_alt / images.total_images
            priority: Literal["High", "Medium", "Low"] = (
                "High" if (images.images_missing_alt >= 5 or missing_ratio >= 0.5) else "Medium"
            )
            candidates.append(
                _ScoredRecommendation(
                    issue_volume=images.images_missing_alt,
                    item=RecommendationItem(
                        priority=priority,
                        seo_metric="Image Optimization",
                        issue=f"Add missing ALT attributes to {images.images_missing_alt} image(s)",
                        evidence=(
                            f"{images.images_missing_alt} of {images.total_images} image(s) lack an alt "
                            f"attribute (e.g., {', '.join(missing_samples)})."
                        ),
                        why_it_matters=(
                            "Missing ALT attributes block screen-reader users from understanding visual "
                            "content and remove helpful image context for search engines."
                        ),
                        recommended_action=(
                            "Add concise, descriptive alt text to informative images and explicit "
                            "alt=\"\" to purely decorative icons or spacers."
                        ),
                        expected_benefit="Improves accessibility compliance and image search visibility.",
                        timeframe="This week (2-4 days)",
                    ),
                )
            )

        if images.images_non_descriptive_alt > 0:
            generic_samples = [
                f"{i.image_src} (alt='{i.alt_text}')"
                for i in images.issues
                if i.issue_type == "non_descriptive_alt"
            ][:3]
            candidates.append(
                _ScoredRecommendation(
                    issue_volume=images.images_non_descriptive_alt,
                    item=RecommendationItem(
                        priority="Low",
                        seo_metric="Image Optimization",
                        issue=f"Improve {images.images_non_descriptive_alt} generic image ALT attribute(s)",
                        evidence=f"Images using generic/filename ALT text: {', '.join(generic_samples)}.",
                        why_it_matters=(
                            "Generic labels like 'image' or raw filenames add no descriptive meaning "
                            "for visually impaired visitors or image search indexing."
                        ),
                        recommended_action=(
                            "Replace placeholder ALT strings with specific descriptions of what each image shows."
                        ),
                        expected_benefit="Strengthens visual content relevance and accessibility.",
                        timeframe="Next week",
                    ),
                )
            )

    @staticmethod
    def _check_structured_data(
        structured_data: StructuredDataAnalysis,
        candidates: list[_ScoredRecommendation],
    ) -> None:
        if structured_data.pages_analyzed == 0:
            return

        if structured_data.pages_with_invalid_json_ld > 0:
            bad_examples = [
                f"{p.url} ({p.invalid_json_ld_errors[0]})"
                for p in structured_data.page_results
                if p.invalid_json_ld_errors
            ][:3]
            candidates.append(
                _ScoredRecommendation(
                    issue_volume=structured_data.pages_with_invalid_json_ld * 3,
                    item=RecommendationItem(
                        priority="High",
                        seo_metric="AI Search Readiness",
                        issue=f"Repair invalid JSON-LD syntax on {structured_data.pages_with_invalid_json_ld} page(s)",
                        evidence=f"Malformed JSON-LD scripts detected: {'; '.join(bad_examples)}.",
                        why_it_matters=(
                            "Syntactically invalid JSON-LD scripts cannot be parsed by search engines "
                            "or AI crawlers, causing structured metadata to be ignored."
                        ),
                        recommended_action=(
                            "Fix JSON syntax errors (such as trailing commas or unescaped quotes) and "
                            "re-validate the JSON-LD blocks."
                        ),
                        expected_benefit="Ensures machines can reliably parse page entity metadata.",
                        timeframe="This week (1-2 days)",
                    ),
                )
            )

        if structured_data.pages_without_structured_data > 0:
            missing_urls = [
                p.url for p in structured_data.page_results if not p.has_structured_data
            ][:3]
            missing_ratio = structured_data.pages_without_structured_data / structured_data.pages_analyzed
            priority: Literal["High", "Medium", "Low"] = (
                "Medium" if missing_ratio >= 0.2 else "Low"
            )
            candidates.append(
                _ScoredRecommendation(
                    issue_volume=structured_data.pages_without_structured_data,
                    item=RecommendationItem(
                        priority=priority,
                        seo_metric="AI Search Readiness",
                        issue=f"Evaluate and add Schema.org structured data on {structured_data.pages_without_structured_data} page(s)",
                        evidence=(
                            f"{structured_data.pages_without_structured_data} of "
                            f"{structured_data.pages_analyzed} page(s) lacked JSON-LD/Schema.org markup "
                            f"(e.g., {', '.join(missing_urls)}). Detected types elsewhere: "
                            f"{', '.join(structured_data.detected_schema_types) or 'None'}."
                        ),
                        why_it_matters=(
                            "Relevant Schema.org JSON-LD (such as Organization, WebSite, Product, "
                            "BreadcrumbList, or Article) helps search engines and AI systems interpret "
                            "site entities accurately, though it does not guarantee rich results."
                        ),
                        recommended_action=(
                            "Add valid JSON-LD structured data tailored to each missing page template "
                            "(e.g., Organization/WebSite on landing pages, Product or Article on detail pages)."
                        ),
                        expected_benefit="Improves machine readability of brand and product information.",
                        timeframe="This week (3-5 days)" if priority == "Medium" else "Next week",
                    ),
                )
            )


def generate_recommendations(
    website_url: str,
    pages_crawled: int,
    title_meta: TitleMetaAnalysis,
    broken_links: BrokenLinksAnalysis,
    headings: HeadingAnalysis,
    images: ImageAnalysis,
    structured_data: StructuredDataAnalysis,
    engine: Optional[BaseRecommendationEngine] = None,
) -> RecommendationsResult:
    """Generate prioritized SEO recommendations using the built-in Python engine."""
    active_engine = engine or PythonRuleBasedRecommendationEngine()
    findings = AuditFindingsBundle(
        website_url=website_url,
        pages_crawled=pages_crawled,
        title_meta=title_meta,
        broken_links=broken_links,
        headings=headings,
        images=images,
        structured_data=structured_data,
    )
    return active_engine.generate(findings)
