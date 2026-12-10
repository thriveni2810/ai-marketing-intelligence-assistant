"""Metric 3: Heading Structure (H1-H6) analysis."""

from __future__ import annotations

import re
from typing import Literal

from bs4 import BeautifulSoup

from app.schemas.audit import CrawledPage, HeadingAnalysis, HeadingPageResult

HEADING_TAGS = ["h1", "h2", "h3", "h4", "h5", "h6"]


def analyze_headings(pages: list[CrawledPage]) -> HeadingAnalysis:
    """Analyze H1-H6 heading structure and hierarchy across all crawled HTML pages."""
    html_pages = [p for p in pages if p.html is not None]
    if not html_pages:
        return HeadingAnalysis(
            score=None,
            status="unavailable",
            pages_analyzed=0,
            explanation="Heading structure analysis could not be performed because no HTML pages were crawled.",
            unavailable_reason="No HTML pages available for analysis.",
        )

    page_results: list[HeadingPageResult] = []
    total_score = 0.0
    pages_missing_h1 = 0
    pages_multiple_h1 = 0
    total_empty_headings = 0
    pages_with_hierarchy_issues = 0

    for page in html_pages:
        soup = BeautifulSoup(page.html or "", "html.parser")
        heading_elements = soup.find_all(HEADING_TAGS)

        heading_counts: dict[str, int] = {tag: 0 for tag in HEADING_TAGS}
        h1_texts: list[str] = []
        empty_headings_count = 0
        hierarchy_issues: list[str] = []
        levels_sequence: list[int] = []

        for elem in heading_elements:
            tag_name = elem.name.lower()
            level = int(tag_name[1])
            heading_counts[tag_name] += 1
            levels_sequence.append(level)

            text = re.sub(r"\s+", " ", elem.get_text()).strip()
            if not text:
                empty_headings_count += 1
            elif tag_name == "h1":
                h1_texts.append(text)

        h1_count = heading_counts["h1"]
        if h1_count == 0:
            pages_missing_h1 += 1
            hierarchy_issues.append("Missing H1 heading tag.")
        elif h1_count > 1:
            pages_multiple_h1 += 1
            hierarchy_issues.append(f"Multiple H1 heading tags found ({h1_count}).")

        if empty_headings_count > 0:
            total_empty_headings += empty_headings_count
            hierarchy_issues.append(f"Found {empty_headings_count} empty heading tag(s).")

        # Check heading order and skipped levels (e.g., H1 -> H3 without H2)
        if levels_sequence:
            if levels_sequence[0] != 1:
                hierarchy_issues.append(
                    f"First heading on the page is H{levels_sequence[0]} instead of H1."
                )
            skipped_pairs: list[str] = []
            for prev_lvl, curr_lvl in zip(levels_sequence, levels_sequence[1:]):
                if curr_lvl - prev_lvl > 1:
                    skipped_pairs.append(f"H{prev_lvl} -> H{curr_lvl}")
            if skipped_pairs:
                hierarchy_issues.append(
                    f"Skipped heading hierarchy level(s): {', '.join(skipped_pairs[:5])}."
                )

        if hierarchy_issues:
            pages_with_hierarchy_issues += 1

        # Transparent per-page scoring formula (start at 100)
        page_score = 100.0
        if h1_count == 0:
            page_score -= 40.0
        elif h1_count > 1:
            page_score -= 25.0

        # Check structural hierarchy issues beyond H1 count and empty tags
        structural_jumps = sum(
            1
            for issue in hierarchy_issues
            if issue.startswith("First heading") or issue.startswith("Skipped heading")
        )
        if structural_jumps > 0:
            page_score -= min(structural_jumps * 15.0, 25.0)

        if empty_headings_count > 0:
            page_score -= min(empty_headings_count * 10.0, 20.0)

        page_score = max(0.0, page_score)
        total_score += page_score

        if h1_count == 1 and not hierarchy_issues:
            page_status: Literal["pass", "warning", "fail"] = "pass"
        elif h1_count == 1 and page_score >= 70.0:
            page_status = "warning"
        else:
            page_status = "fail"

        page_results.append(
            HeadingPageResult(
                url=page.final_url,
                h1_count=h1_count,
                h1_texts=h1_texts,
                heading_counts=heading_counts,
                empty_headings_count=empty_headings_count,
                hierarchy_issues=hierarchy_issues,
                status=page_status,
            )
        )

    pages_analyzed = len(html_pages)
    score = round(total_score / pages_analyzed, 2)
    issues_count = pages_missing_h1 + pages_multiple_h1 + total_empty_headings + sum(
        1 for r in page_results if any("Skipped" in msg or "First heading" in msg for msg in r.hierarchy_issues)
    )

    if score >= 85.0 and pages_missing_h1 == 0 and pages_multiple_h1 == 0:
        status: Literal["pass", "warning", "fail"] = "pass"
    elif score >= 65.0:
        status = "warning"
    else:
        status = "fail"

    explanation = (
        f"Analyzed {pages_analyzed} page(s): {pages_missing_h1} missing H1, "
        f"{pages_multiple_h1} with multiple H1s, {total_empty_headings} empty heading(s), "
        f"and {pages_with_hierarchy_issues} page(s) with heading hierarchy issues."
    )

    return HeadingAnalysis(
        score=score,
        status=status,
        pages_analyzed=pages_analyzed,
        pages_missing_h1=pages_missing_h1,
        pages_multiple_h1=pages_multiple_h1,
        total_empty_headings=total_empty_headings,
        pages_with_hierarchy_issues=pages_with_hierarchy_issues,
        issues_count=issues_count,
        page_results=page_results,
        explanation=explanation,
    )
