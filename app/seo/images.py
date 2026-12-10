"""Metric 4: Image Optimization and Accessibility (ALT attribute) analysis."""

from __future__ import annotations

import re
from typing import Literal

from bs4 import BeautifulSoup

from app.schemas.audit import CrawledPage, ImageAnalysis, ImagePageIssue

GENERIC_ALT_PATTERNS = re.compile(
    r"^(image|img|photo|picture|pic|graphic|icon|banner|logo|untitled|dsc_?\d+|img_?\d+|\S+\.(png|jpe?g|gif|webp|svg))$",
    re.IGNORECASE,
)


def _is_decorative_hint(img_tag) -> bool:
    """Return True if the image carries explicit decorative accessibility hints."""
    role = str(img_tag.get("role", "")).strip().lower()
    aria_hidden = str(img_tag.get("aria-hidden", "")).strip().lower()
    return role in ("presentation", "none") or aria_hidden == "true"


def analyze_images(pages: list[CrawledPage]) -> ImageAnalysis:
    """Analyze <img> tags and ALT text quality across all crawled HTML pages."""
    html_pages = [p for p in pages if p.html is not None]
    if not html_pages:
        return ImageAnalysis(
            score=None,
            status="unavailable",
            pages_analyzed=0,
            explanation="Image optimization analysis could not be performed because no HTML pages were crawled.",
            unavailable_reason="No HTML pages available for analysis.",
        )

    total_images = 0
    images_with_alt = 0
    images_missing_alt = 0
    images_empty_alt = 0
    images_descriptive_alt = 0
    images_non_descriptive_alt = 0
    total_points = 0.0
    issues: list[ImagePageIssue] = []

    for page in html_pages:
        soup = BeautifulSoup(page.html or "", "html.parser")
        for img in soup.find_all("img"):
            total_images += 1
            src = str(img.get("src") or img.get("data-src") or "(inline/no-src)").strip()

            if "alt" not in img.attrs or img.get("alt") is None:
                images_missing_alt += 1
                total_points += 0.0
                issues.append(
                    ImagePageIssue(
                        page_url=page.final_url,
                        image_src=src,
                        issue_type="missing_alt",
                        alt_text=None,
                        detail="Image is missing an alt attribute.",
                    )
                )
                continue

            images_with_alt += 1
            alt_text = re.sub(r"\s+", " ", str(img.get("alt"))).strip()

            if alt_text == "":
                images_empty_alt += 1
                if _is_decorative_hint(img):
                    # Valid decorative image: full credit and no error raised
                    total_points += 100.0
                else:
                    # Empty alt="" can be valid for decorative images; award partial credit & note for review
                    total_points += 75.0
                    issues.append(
                        ImagePageIssue(
                            page_url=page.final_url,
                            image_src=src,
                            issue_type="empty_alt",
                            alt_text="",
                            detail="Image has empty alt=\"\" (valid if decorative; add description if informative).",
                        )
                    )
                continue

            if len(alt_text) < 4 or GENERIC_ALT_PATTERNS.match(alt_text):
                images_non_descriptive_alt += 1
                total_points += 50.0
                issues.append(
                    ImagePageIssue(
                        page_url=page.final_url,
                        image_src=src,
                        issue_type="non_descriptive_alt",
                        alt_text=alt_text,
                        detail=f"ALT text '{alt_text}' appears generic or non-descriptive.",
                    )
                )
            else:
                images_descriptive_alt += 1
                total_points += 100.0

    pages_analyzed = len(html_pages)
    if total_images == 0:
        return ImageAnalysis(
            score=None,
            status="unavailable",
            pages_analyzed=pages_analyzed,
            total_images=0,
            explanation=(
                f"Analyzed {pages_analyzed} page(s), but no <img> tags were found. "
                "Image optimization score is marked unavailable rather than awarded 100%."
            ),
            unavailable_reason="No <img> elements found on the crawled pages.",
        )

    score = round(total_points / total_images, 2)
    # Hard issues are missing_alt and non_descriptive_alt; empty_alt is informational unless missing
    issues_count = images_missing_alt + images_non_descriptive_alt

    if score >= 85.0 and images_missing_alt == 0:
        status: Literal["pass", "warning", "fail"] = "pass"
    elif score >= 60.0:
        status = "warning"
    else:
        status = "fail"

    explanation = (
        f"Found {total_images} image(s) across {pages_analyzed} page(s): "
        f"{images_descriptive_alt} descriptive ALT, {images_empty_alt} empty ALT (decorative/review), "
        f"{images_non_descriptive_alt} non-descriptive ALT, and {images_missing_alt} missing ALT attribute."
    )

    return ImageAnalysis(
        score=score,
        status=status,
        pages_analyzed=pages_analyzed,
        total_images=total_images,
        images_with_alt=images_with_alt,
        images_missing_alt=images_missing_alt,
        images_empty_alt=images_empty_alt,
        images_descriptive_alt=images_descriptive_alt,
        images_non_descriptive_alt=images_non_descriptive_alt,
        issues_count=issues_count,
        issues=issues,
        explanation=explanation,
    )
