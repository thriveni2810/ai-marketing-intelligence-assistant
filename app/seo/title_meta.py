"""Metric 1: Title Tag and Meta Description analysis."""

from __future__ import annotations

import re
from typing import Literal, Optional

from bs4 import BeautifulSoup

from app.schemas.audit import CrawledPage, TitleMetaAnalysis, TitleMetaPageResult

TITLE_MIN_LEN = 30
TITLE_MAX_LEN = 60
META_DESC_MIN_LEN = 70
META_DESC_MAX_LEN = 160


def _clean_text(text: Optional[str]) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def _classify_length(
    text: str,
    min_len: int,
    max_len: int,
) -> Literal["pass", "missing", "too_short", "too_long"]:
    length = len(text)
    if length == 0:
        return "missing"
    if length < min_len:
        return "too_short"
    if length > max_len:
        return "too_long"
    return "pass"


def _points_for_status(status: Literal["pass", "missing", "too_short", "too_long"]) -> float:
    """Award 50 points for passing, 25 points for present-but-out-of-range, 0 for missing."""
    if status == "pass":
        return 50.0
    if status in ("too_short", "too_long"):
        return 25.0
    return 0.0


def analyze_title_and_meta(pages: list[CrawledPage]) -> TitleMetaAnalysis:
    """Analyze <title> and <meta name="description"> tags across all crawled HTML pages."""
    html_pages = [p for p in pages if p.html is not None]
    if not html_pages:
        return TitleMetaAnalysis(
            score=None,
            status="unavailable",
            pages_analyzed=0,
            explanation=(
                "Title and meta description analysis could not be performed because no HTML pages were crawled."
            ),
            unavailable_reason="No HTML pages available for analysis.",
        )

    page_results: list[TitleMetaPageResult] = []
    total_points = 0.0
    passing_pages = 0
    missing_titles = 0
    short_titles = 0
    long_titles = 0
    missing_descriptions = 0
    short_descriptions = 0
    long_descriptions = 0

    for page in html_pages:
        soup = BeautifulSoup(page.html or "", "html.parser")

        title_tag = soup.find("title")
        title_text = _clean_text(title_tag.get_text()) if title_tag else ""
        title_status = _classify_length(title_text, TITLE_MIN_LEN, TITLE_MAX_LEN)

        meta_tag = soup.find(
            "meta",
            attrs={"name": lambda val: isinstance(val, str) and val.strip().lower() == "description"},
        )
        meta_text = _clean_text(meta_tag.get("content")) if meta_tag and meta_tag.get("content") else ""
        meta_status = _classify_length(meta_text, META_DESC_MIN_LEN, META_DESC_MAX_LEN)

        if title_status == "missing":
            missing_titles += 1
        elif title_status == "too_short":
            short_titles += 1
        elif title_status == "too_long":
            long_titles += 1

        if meta_status == "missing":
            missing_descriptions += 1
        elif meta_status == "too_short":
            short_descriptions += 1
        elif meta_status == "too_long":
            long_descriptions += 1

        page_passed = title_status == "pass" and meta_status == "pass"
        if page_passed:
            passing_pages += 1

        page_points = _points_for_status(title_status) + _points_for_status(meta_status)
        total_points += page_points

        page_results.append(
            TitleMetaPageResult(
                url=page.final_url,
                title=title_text or None,
                title_length=len(title_text),
                title_status=title_status,
                meta_description=meta_text or None,
                meta_description_length=len(meta_text),
                meta_description_status=meta_status,
                overall_page_status="pass" if page_passed else "fail",
            )
        )

    pages_analyzed = len(html_pages)
    score = round(total_points / pages_analyzed, 2)
    issues_count = (
        missing_titles
        + short_titles
        + long_titles
        + missing_descriptions
        + short_descriptions
        + long_descriptions
    )

    if score >= 85.0 and issues_count == 0:
        status: Literal["pass", "warning", "fail"] = "pass"
    elif score >= 85.0:
        status = "pass"
    elif score >= 60.0:
        status = "warning"
    else:
        status = "fail"

    explanation = (
        f"Analyzed {pages_analyzed} page(s): {passing_pages} passed both title (30-60 chars) "
        f"and meta description (70-160 chars) rules. Found {issues_count} tag issue(s) "
        f"({missing_titles} missing, {short_titles} short, {long_titles} long titles; "
        f"{missing_descriptions} missing, {short_descriptions} short, {long_descriptions} long descriptions)."
    )

    return TitleMetaAnalysis(
        score=score,
        status=status,
        pages_analyzed=pages_analyzed,
        passing_pages=passing_pages,
        issues_count=issues_count,
        missing_titles=missing_titles,
        short_titles=short_titles,
        long_titles=long_titles,
        missing_descriptions=missing_descriptions,
        short_descriptions=short_descriptions,
        long_descriptions=long_descriptions,
        page_results=page_results,
        explanation=explanation,
    )
