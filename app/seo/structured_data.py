"""Metric 5: AI Search Readiness / Structured Data (JSON-LD & Schema.org) analysis."""

from __future__ import annotations

import json
from collections import Counter
from typing import Any, Literal

from bs4 import BeautifulSoup

from app.schemas.audit import (
    CrawledPage,
    StructuredDataAnalysis,
    StructuredDataPageResult,
)

HIGH_VALUE_SCHEMAS = {
    "Organization",
    "Product",
    "WebSite",
    "BreadcrumbList",
    "Article",
    "NewsArticle",
    "BlogPosting",
    "FAQPage",
    "Offer",
    "LocalBusiness",
    "SoftwareApplication",
    "Review",
    "ItemList",
}


def _extract_types_and_context(node: Any, collected_types: list[str]) -> bool:
    """Recursively inspect parsed JSON-LD for Schema.org context references and @type values."""
    has_schema_org = False

    if isinstance(node, list):
        for item in node:
            if _extract_types_and_context(item, collected_types):
                has_schema_org = True
        return has_schema_org

    if isinstance(node, dict):
        ctx = node.get("@context")
        if isinstance(ctx, str) and "schema.org" in ctx.lower():
            has_schema_org = True
        elif isinstance(ctx, list) and any(isinstance(c, str) and "schema.org" in c.lower() for c in ctx):
            has_schema_org = True
        elif isinstance(ctx, dict) and any(
            isinstance(v, str) and "schema.org" in v.lower() for v in ctx.values()
        ):
            has_schema_org = True

        type_val = node.get("@type")
        if isinstance(type_val, str) and type_val.strip():
            collected_types.append(type_val.strip())
        elif isinstance(type_val, list):
            for entry in type_val:
                if isinstance(entry, str) and entry.strip():
                    collected_types.append(entry.strip())

        for key, value in node.items():
            if key != "@context":
                if _extract_types_and_context(value, collected_types):
                    has_schema_org = True

    return has_schema_org


def analyze_structured_data(pages: list[CrawledPage]) -> StructuredDataAnalysis:
    """Analyze JSON-LD scripts and Schema.org structured data across crawled HTML pages."""
    html_pages = [p for p in pages if p.html is not None]
    if not html_pages:
        return StructuredDataAnalysis(
            score=None,
            status="unavailable",
            pages_analyzed=0,
            explanation="Structured data analysis could not be performed because no HTML pages were crawled.",
            unavailable_reason="No HTML pages available for analysis.",
        )

    page_results: list[StructuredDataPageResult] = []
    schema_counter: Counter[str] = Counter()
    pages_with_structured_data = 0
    pages_without_structured_data = 0
    pages_with_invalid_json_ld = 0
    total_score = 0.0

    for page in html_pages:
        soup = BeautifulSoup(page.html or "", "html.parser")
        json_ld_scripts = soup.find_all(
            "script",
            attrs={"type": lambda val: isinstance(val, str) and "ld+json" in val.lower()},
        )

        page_types: list[str] = []
        valid_blocks = 0
        invalid_errors: list[str] = []
        has_schema_org_ref = False

        for idx, script in enumerate(json_ld_scripts, start=1):
            raw_json = (script.string or script.get_text() or "").strip()
            if not raw_json:
                invalid_errors.append(f"JSON-LD block #{idx} is empty.")
                continue
            try:
                parsed = json.loads(raw_json)
            except json.JSONDecodeError as exc:
                invalid_errors.append(f"JSON-LD block #{idx} syntax error: {exc.msg} (line {exc.lineno}).")
                continue

            valid_blocks += 1
            block_types: list[str] = []
            if _extract_types_and_context(parsed, block_types):
                has_schema_org_ref = True
            page_types.extend(block_types)

        # Also check Schema.org microdata attributes as secondary reference
        microdata_nodes = soup.find_all(
            attrs={"itemtype": lambda val: isinstance(val, str) and "schema.org" in val.lower()}
        )
        if microdata_nodes:
            has_schema_org_ref = True
            for node in microdata_nodes:
                itemtype = str(node.get("itemtype", ""))
                schema_name = itemtype.rstrip("/").split("/")[-1]
                if schema_name:
                    page_types.append(schema_name)

        unique_page_types = list(dict.fromkeys(page_types))
        for schema_type in unique_page_types:
            schema_counter[schema_type] += 1

        has_valid_data = valid_blocks > 0 or bool(microdata_nodes)
        if has_valid_data:
            pages_with_structured_data += 1
        else:
            pages_without_structured_data += 1

        if invalid_errors:
            pages_with_invalid_json_ld += 1

        # Transparent per-page score calculation
        if valid_blocks > 0:
            page_score = 75.0
            if any(t in HIGH_VALUE_SCHEMAS for t in unique_page_types):
                page_score += 25.0
            elif unique_page_types or has_schema_org_ref:
                page_score += 15.0
        elif microdata_nodes:
            page_score = 60.0
        else:
            page_score = 0.0

        if invalid_errors:
            page_score = max(0.0, page_score - len(invalid_errors) * 30.0)

        total_score += page_score

        if has_valid_data and not invalid_errors:
            page_status: Literal["pass", "warning", "fail"] = "pass"
        elif invalid_errors and has_valid_data:
            page_status = "warning"
        else:
            page_status = "fail"

        page_results.append(
            StructuredDataPageResult(
                url=page.final_url,
                has_structured_data=has_valid_data,
                json_ld_blocks=len(json_ld_scripts),
                schema_types=unique_page_types,
                has_schema_org_ref=has_schema_org_ref,
                invalid_json_ld_count=len(invalid_errors),
                invalid_json_ld_errors=invalid_errors,
                status=page_status,
            )
        )

    pages_analyzed = len(html_pages)
    score = round(total_score / pages_analyzed, 2)
    issues_count = pages_without_structured_data + pages_with_invalid_json_ld
    detected_schema_types = sorted(schema_counter.keys())

    if score >= 75.0 and pages_with_invalid_json_ld == 0:
        status: Literal["pass", "warning", "fail"] = "pass"
    elif score >= 40.0:
        status = "warning"
    else:
        status = "fail"

    explanation = (
        f"Analyzed {pages_analyzed} page(s): {pages_with_structured_data} contained valid structured data, "
        f"{pages_without_structured_data} had none, and {pages_with_invalid_json_ld} had invalid JSON-LD syntax. "
        f"Detected schema types: {', '.join(detected_schema_types) if detected_schema_types else 'None'}. "
        "Note: Valid structured data improves machine readability for search engines and AI systems, "
        "but does not guarantee rich results or placement in AI search overviews."
    )

    return StructuredDataAnalysis(
        score=score,
        status=status,
        pages_analyzed=pages_analyzed,
        pages_with_structured_data=pages_with_structured_data,
        pages_without_structured_data=pages_without_structured_data,
        pages_with_invalid_json_ld=pages_with_invalid_json_ld,
        detected_schema_types=detected_schema_types,
        schema_type_counts=dict(schema_counter),
        issues_count=issues_count,
        page_results=page_results,
        explanation=explanation,
    )
