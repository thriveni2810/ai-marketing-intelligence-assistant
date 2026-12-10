"""Tests for all five SEO metric analyzers."""

from __future__ import annotations

from app.crawler.crawler import CrawlResult, LinkCheckResult
from app.seo.broken_links import analyze_broken_links
from app.seo.headings import analyze_headings
from app.seo.images import analyze_images
from app.seo.structured_data import analyze_structured_data
from app.seo.title_meta import analyze_title_and_meta
from tests.conftest import make_page


def test_title_and_meta_character_counts_and_missing_title() -> None:
    good_title = "Acme Analytics - Cloud Marketing Platform"  # 41 chars (pass)
    good_desc = (
        "Acme Analytics helps marketing teams measure campaign attribution, organic SEO readiness, "
        "and conversion performance accurately."
    )  # 128 chars (pass)

    pages = [
        make_page(
            url="https://example.com/",
            html=f"<html><head><title>{good_title}</title><meta name='description' content='{good_desc}'></head></html>",
        ),
        make_page(
            url="https://example.com/short",
            html="<html><head><title>Short</title><meta name='description' content='Too short'></head></html>",
        ),
        make_page(
            url="https://example.com/missing",
            html="<html><head></head><body>No tags</body></html>",
        ),
    ]

    result = analyze_title_and_meta(pages)
    assert result.pages_analyzed == 3
    assert result.passing_pages == 1
    assert result.missing_titles == 1
    assert result.short_titles == 1
    assert result.missing_descriptions == 1
    assert result.short_descriptions == 1

    # Page 1: 100, Page 2: 25+25=50, Page 3: 0 -> average = 50.0
    assert result.score == 50.0
    assert result.page_results[0].title_length == len(good_title)
    assert result.page_results[0].meta_description_length == len(good_desc)
    assert result.page_results[0].overall_page_status == "pass"
    assert result.page_results[2].title_status == "missing"


def test_broken_internal_links_detection_and_external_exclusion() -> None:
    page = make_page(
        url="https://example.com/",
        internal_links=["https://example.com/ok", "https://example.com/missing", "https://example.com/slow"],
        external_links=["https://external.example.org/404-page"],
    )
    crawl_result = CrawlResult(
        seed_url="https://example.com/",
        normalized_url="https://example.com/",
        effective_root_url="https://example.com/",
        pages=[page],
        internal_link_edges=[
            ("https://example.com/", "https://example.com/ok"),
            ("https://example.com/", "https://example.com/missing"),
            ("https://example.com/", "https://example.com/slow"),
        ],
        link_check_cache={
            "https://example.com/ok": LinkCheckResult("https://example.com/ok", "https://example.com/ok", 200),
            "https://example.com/missing": LinkCheckResult(
                "https://example.com/missing", "https://example.com/missing", 404, "HTTP 404 Not Found", "http_error"
            ),
            "https://example.com/slow": LinkCheckResult(
                "https://example.com/slow", "https://example.com/slow", None, "Request timed out", "timeout"
            ),
            # Even if external were in cache, internal_link_edges never includes external links
            "https://external.example.org/404-page": LinkCheckResult(
                "https://external.example.org/404-page", "https://external.example.org/404-page", 404, "HTTP 404", "http_error"
            ),
        },
    )

    analysis = analyze_broken_links(crawl_result)
    assert analysis.broken_links_count == 1
    assert analysis.broken_links[0].destination_url == "https://example.com/missing"
    assert analysis.broken_links[0].status_code == 404
    # Timeout must be reported as inaccessible, NOT confirmed 404/500
    assert analysis.inaccessible_links_count == 1
    assert analysis.inaccessible_links[0].destination_url == "https://example.com/slow"
    assert analysis.status in ("warning", "fail")


def test_heading_structure_and_multiple_h1_detection() -> None:
    pages = [
        make_page(
            url="https://example.com/",
            html="<html><body><h1>Main Heading</h1><h2>Section</h2><h3>Detail</h3></body></html>",
        ),
        make_page(
            url="https://example.com/multi",
            html="<html><body><h1>First</h1><h1>Second</h1><h3>Skipped H2</h3><h4></h4></body></html>",
        ),
        make_page(
            url="https://example.com/no-h1",
            html="<html><body><h2>Subheading Only</h2></body></html>",
        ),
    ]

    result = analyze_headings(pages)
    assert result.pages_analyzed == 3
    assert result.pages_missing_h1 == 1
    assert result.pages_multiple_h1 == 1
    assert result.total_empty_headings == 1
    assert result.pages_with_hierarchy_issues == 2
    assert result.page_results[0].status == "pass"
    assert result.page_results[1].h1_count == 2
    assert result.page_results[2].h1_count == 0


def test_image_missing_alt_and_empty_alt_handling() -> None:
    pages = [
        make_page(
            url="https://example.com/",
            html="""
            <html><body>
              <img src="/hero.png" alt="Marketing dashboard analytics preview" />
              <img src="/spacer.gif" alt="" role="presentation" />
              <img src="/accent.svg" alt="" />
              <img src="/product.jpg" />
            </body></html>
            """,
        )
    ]

    result = analyze_images(pages)
    assert result.total_images == 4
    assert result.images_with_alt == 3
    assert result.images_missing_alt == 1
    assert result.images_empty_alt == 2
    assert result.images_descriptive_alt == 1
    # Only the missing_alt is a hard issue; decorative empty alt with role='presentation' gets 100 pts,
    # unannotated empty alt gets 75 pts (not treated as missing_alt error), missing alt gets 0 pts.
    # (100 + 100 + 75 + 0) / 4 = 68.75
    assert result.score == 68.75
    assert result.issues_count == 1


def test_structured_data_valid_and_invalid_json_ld() -> None:
    pages = [
        make_page(
            url="https://example.com/",
            html="""
            <html><head>
              <script type="application/ld+json">
                {"@context": "https://schema.org", "@type": "Organization", "name": "Acme"}
              </script>
            </head></html>
            """,
        ),
        make_page(
            url="https://example.com/bad-schema",
            html="""
            <html><head>
              <script type="application/ld+json">
                {"@context": "https://schema.org", "@type": "Product", INVALID_JSON}
              </script>
            </head></html>
            """,
        ),
    ]

    result = analyze_structured_data(pages)
    assert result.pages_analyzed == 2
    assert result.pages_with_structured_data == 1
    assert result.pages_without_structured_data == 1
    assert result.pages_with_invalid_json_ld == 1
    assert "Organization" in result.detected_schema_types
    # Page 1: 100 pts, Page 2: 0 pts -> avg = 50.0
    assert result.score == 50.0
