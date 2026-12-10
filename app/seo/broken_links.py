"""Metric 2: Broken Internal Links analysis."""

from __future__ import annotations

from typing import Literal

from app.crawler.crawler import CrawlResult
from app.schemas.audit import BrokenLinkItem, BrokenLinksAnalysis, InaccessibleLinkItem


def analyze_broken_links(crawl_result: CrawlResult) -> BrokenLinksAnalysis:
    """Analyze internal link destinations for confirmed HTTP 4xx/5xx errors.

    External links are excluded. Timeouts and network errors are reported separately
    as inaccessible links rather than confirmed broken links.
    """
    if not crawl_result.pages:
        return BrokenLinksAnalysis(
            score=None,
            status="unavailable",
            total_internal_links_checked=0,
            explanation="Broken internal link analysis could not be performed because no pages were crawled.",
            unavailable_reason="No crawled pages available.",
        )

    broken_links: list[BrokenLinkItem] = []
    inaccessible_links: list[InaccessibleLinkItem] = []
    unique_checked_destinations: set[str] = set()
    verified_destinations: set[str] = set()
    broken_destinations: set[str] = set()

    for source_page, destination_url in crawl_result.internal_link_edges:
        check_result = crawl_result.link_check_cache.get(destination_url)
        if check_result is None:
            # Link was skipped (e.g. robots.txt or link-check cap)
            continue

        unique_checked_destinations.add(destination_url)

        if check_result.status_code is not None:
            verified_destinations.add(destination_url)
            if 400 <= check_result.status_code < 600:
                broken_destinations.add(destination_url)
                broken_links.append(
                    BrokenLinkItem(
                        source_page=source_page,
                        destination_url=destination_url,
                        status_code=check_result.status_code,
                        error_description=check_result.error or f"HTTP {check_result.status_code}",
                    )
                )
        else:
            # Timeout, connection error, or SSRF block: never misclassify as HTTP 404/500
            inaccessible_links.append(
                InaccessibleLinkItem(
                    source_page=source_page,
                    destination_url=destination_url,
                    error_description=check_result.error or "Destination could not be reached",
                )
            )

    total_checked = len(unique_checked_destinations)
    verified_count = len(verified_destinations)
    broken_count = len(broken_links)
    inaccessible_count = len(inaccessible_links)

    if total_checked == 0:
        return BrokenLinksAnalysis(
            score=100.0,
            status="pass",
            total_internal_links_checked=0,
            broken_links_count=0,
            inaccessible_links_count=0,
            broken_links=[],
            inaccessible_links=[],
            explanation=(
                "No internal navigation links were found across the crawled page(s); "
                "0 broken internal links detected."
            ),
        )

    if verified_count == 0 and inaccessible_count > 0:
        return BrokenLinksAnalysis(
            score=None,
            status="unavailable",
            total_internal_links_checked=total_checked,
            broken_links_count=0,
            inaccessible_links_count=inaccessible_count,
            broken_links=[],
            inaccessible_links=inaccessible_links,
            explanation=(
                f"Checked {total_checked} unique internal link destination(s), but all "
                f"{inaccessible_count} reference(s) timed out or were unreachable. "
                "Cannot confirm link health without HTTP status responses."
            ),
            unavailable_reason="All checked internal link destinations were unreachable (timeouts/network errors).",
        )

    # Calculate transparent score on verified internal destinations
    broken_unique = len(broken_destinations)
    if broken_unique == 0 and inaccessible_count == 0:
        score = 100.0
        status: Literal["pass", "warning", "fail"] = "pass"
    elif broken_unique == 0 and inaccessible_count > 0:
        # Unreachable destinations reduce confidence slightly without accusing them of 404/500
        score = max(50.0, round(100.0 - inaccessible_count * 5.0, 2))
        status = "warning"
    else:
        healthy_ratio = (verified_count - broken_unique) / verified_count
        penalty = min(broken_unique * 10.0, 40.0)
        score = max(0.0, round((healthy_ratio * 100.0) - penalty, 2))
        status = "warning" if score >= 75.0 else "fail"

    explanation = (
        f"Checked {total_checked} unique internal link destination(s) ({verified_count} returned HTTP status). "
        f"Detected {broken_count} confirmed broken link reference(s) (4xx/5xx) across {broken_unique} unique "
        f"destination(s), and {inaccessible_count} unverified/inaccessible link reference(s)."
    )

    return BrokenLinksAnalysis(
        score=score,
        status=status,
        total_internal_links_checked=total_checked,
        broken_links_count=broken_count,
        inaccessible_links_count=inaccessible_count,
        broken_links=broken_links,
        inaccessible_links=inaccessible_links,
        explanation=explanation,
    )
