"""Streamlit dashboard for AI Marketing Intelligence Assistant."""

from __future__ import annotations

import csv
import io
import json
import os
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

DEFAULT_API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").strip() or "http://127.0.0.1:8000"

STATUS_BADGE_MAP = {
    "pass": "PASS",
    "warning": "WARNING",
    "fail": "FAIL",
    "unavailable": "UNAVAILABLE",
}

STATUS_COLOR_MAP = {
    "pass": "#16a34a",
    "warning": "#d97706",
    "fail": "#dc2626",
    "unavailable": "#64748b",
}

PRIORITY_COLOR_MAP = {
    "High": "#dc2626",
    "Medium": "#d97706",
    "Low": "#2563eb",
}


def build_gauge_chart(score: float, interpretation: str) -> go.Figure:
    """Create a clean circular gauge chart for the overall 0-100 SEO score."""
    if score >= 90:
        bar_color = "#16a34a"
    elif score >= 75:
        bar_color = "#2563eb"
    elif score >= 50:
        bar_color = "#d97706"
    else:
        bar_color = "#dc2626"

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"suffix": " / 100", "font": {"size": 34}},
            title={"text": f"<b>{interpretation}</b>", "font": {"size": 18}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1},
                "bar": {"color": bar_color},
                "bgcolor": "#f1f5f9",
                "steps": [
                    {"range": [0, 50], "color": "#fee2e2"},
                    {"range": [50, 75], "color": "#fef3c7"},
                    {"range": [75, 90], "color": "#dbeafe"},
                    {"range": [90, 100], "color": "#dcfce7"},
                ],
            },
        )
    )
    fig.update_layout(height=270, margin=dict(l=20, r=20, t=50, b=15))
    return fig


def build_csv_summary(audit_data: dict[str, Any]) -> str:
    """Generate a structured CSV summary from actual audit results."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)

    writer.writerow(["Section", "Item", "Metric / Status", "Value / Detail", "Extra"])
    writer.writerow(["Overview", "Website URL", "Normalized", audit_data["normalized_url"], ""])
    writer.writerow(["Overview", "Audit Timestamp", "UTC", audit_data["audit_timestamp"], ""])
    writer.writerow(["Overview", "Pages Crawled", "Count", audit_data["pages_crawled"], ""])
    writer.writerow(
        [
            "Overview",
            "Overall SEO Score",
            audit_data["score_interpretation"],
            audit_data["overall_seo_score"],
            audit_data["overall_status"],
        ]
    )

    for metric in audit_data["scoring_breakdown"]["metrics"]:
        score_display = metric["raw_score"] if metric["raw_score"] is not None else "Unavailable"
        writer.writerow(
            [
                "Metric Score",
                metric["name"],
                metric["status"],
                score_display,
                f"Weight: {int(metric['weight'] * 100)}% | Issues: {metric['issues_count']}",
            ]
        )

    for page in audit_data["title_and_meta"]["page_results"]:
        writer.writerow(
            [
                "Title & Meta",
                page["url"],
                page["overall_page_status"],
                f"Title ({page['title_length']} chars, {page['title_status']}): {page['title'] or 'Missing'}",
                f"Meta ({page['meta_description_length']} chars, {page['meta_description_status']}): {page['meta_description'] or 'Missing'}",
            ]
        )

    for broken in audit_data["broken_internal_links"]["broken_links"]:
        writer.writerow(
            [
                "Broken Link",
                broken["source_page"],
                f"HTTP {broken['status_code']}",
                broken["destination_url"],
                broken["error_description"],
            ]
        )

    for rec in audit_data["recommendations"]["recommendations"]:
        writer.writerow(
            [
                "Recommendation",
                f"{rec['priority']} Priority ({rec['seo_metric']})",
                rec["timeframe"],
                rec["issue"],
                rec["recommended_action"],
            ]
        )

    return buffer.getvalue()


def render_metric_card(metric: dict[str, Any]) -> None:
    """Render a clean KPI card for one of the five SEO metrics."""
    status = metric["status"]
    color = STATUS_COLOR_MAP.get(status, "#64748b")
    badge = STATUS_BADGE_MAP.get(status, status.upper())
    score_text = f"{metric['raw_score']:.1f} / 100" if metric["raw_score"] is not None else "N/A"
    weight_pct = int(round(metric["weight"] * 100))

    with st.container(border=True):
        st.markdown(f"**{metric['name']}**")
        st.markdown(
            f"<span style='font-size: 1.5rem; font-weight: 700;'>{score_text}</span> "
            f"<span style='color: {color}; font-weight: 700; font-size: 0.85rem;'>[{badge}]</span>",
            unsafe_allow_html=True,
        )
        st.caption(f"Weight: {weight_pct}% | Issues found: {metric['issues_count']}")
        st.write(metric["short_explanation"])


def render_metric_explanations() -> None:
    """Render detailed documentation of why each metric matters and how it is scored."""
    explanations = [
        {
            "title": "1. Title Tag and Meta Description (Weight: 30%)",
            "why": "Title tags and meta descriptions form the search snippet users see first, directly impacting search relevance and organic click-through rate (CTR).",
            "measured": "Extracts <title> and <meta name='description'> from every crawled HTML page and measures character counts.",
            "rules": "Good: Title 30-60 chars and Meta Description 70-160 chars (50 pts each = 100 pts/page). Out-of-range tags earn 25 pts; missing tags earn 0 pts.",
            "limits": "Character length is a proxy for pixel width; search engines may rewrite snippets dynamically.",
        },
        {
            "title": "2. Broken Internal Links (Weight: 25%)",
            "why": "Broken internal links (HTTP 4xx/5xx) hurt user trust, waste crawl budget, and block link equity across product pages.",
            "measured": "Checks unique internal link destinations discovered on crawled pages (excluding external, mailto:, tel:, and javascript: links).",
            "rules": "Good: 0 broken internal links (score 100). Confirmed 4xx/5xx links reduce score by healthy ratio and a per-broken-link penalty. Timeouts are tracked separately as inaccessible rather than 404/500.",
            "limits": "Bounded by max pages/crawl depth and robots.txt rules.",
        },
        {
            "title": "3. Heading Structure (Weight: 15%)",
            "why": "Clear H1-H6 hierarchy helps visitors scan content, supports screen-reader accessibility, and clarifies topical structure for search engines.",
            "measured": "Inspects H1-H6 counts, missing/multiple H1 tags, empty headings, and skipped heading levels (e.g., H1 -> H3).",
            "rules": "Good: Exactly one meaningful H1 and logical sequential subheadings (starts at 100; -40 missing H1, -25 multiple H1, -15 skipped levels, -10 empty headings).",
            "limits": "Visual CSS styling can sometimes mask semantic heading choices in third-party themes.",
        },
        {
            "title": "4. Image Optimization (Weight: 15%)",
            "why": "Descriptive ALT attributes improve accessibility for visually impaired users and help search engines understand product visuals.",
            "measured": "Inspects every <img> tag for missing alt attributes, explicit empty alt='', and generic/filename-like ALT text.",
            "rules": "Good: Informative images have descriptive ALT text (100 pts). Explicit empty alt='' on decorative images is NOT treated as a hard error (100 pts with decorative hints, 75 pts otherwise). Missing alt scores 0.",
            "limits": "Evaluates HTML ALT attributes only; does not inspect image byte size or compression.",
        },
        {
            "title": "5. AI Search Readiness / Structured Data (Weight: 15%)",
            "why": "Valid Schema.org JSON-LD gives search engines and AI systems unambiguous structured context about brands, products, breadcrumbs, and articles.",
            "measured": "Parses <script type='application/ld+json'> blocks for valid JSON syntax, Schema.org references, and @type entities.",
            "rules": "Good: Valid JSON-LD with relevant Schema.org types (75 base + 25 bonus for Organization, Product, WebSite, BreadcrumbList, Article, etc.). Invalid JSON-LD is penalized (-30/block).",
            "limits": "Structured data improves machine readability but never guarantees rich results or appearance in ChatGPT, Perplexity, or Google AI Overviews.",
        },
    ]

    for item in explanations:
        with st.expander(item["title"]):
            st.markdown(f"**Why it matters:** {item['why']}")
            st.markdown(f"**How it is measured:** {item['measured']}")
            st.markdown(f"**Scoring & pass/fail rules:** {item['rules']}")
            st.markdown(f"**Limitations:** {item['limits']}")


def main() -> None:
    st.set_page_config(
        page_title="AI Marketing Intelligence Assistant",
        layout="wide",
    )

    st.title("AI Marketing Intelligence Assistant")
    st.markdown(
        "A website SEO auditing and marketing intelligence tool powered by deterministic Python analysis and rule-based recommendations."
    )

    with st.sidebar:
        st.header("Audit Settings")
        api_base_url = st.text_input("FastAPI Backend URL", value=DEFAULT_API_BASE_URL).rstrip("/")
        max_pages = st.slider("Max Pages to Crawl", min_value=1, max_value=50, value=30)
        max_depth = st.slider("Max Crawl Depth", min_value=0, max_value=5, value=3)
        request_delay = st.slider(
            "Request Delay (seconds)",
            min_value=0.0,
            max_value=2.0,
            value=0.25,
            step=0.05,
        )
        st.caption(
            "All SEO scores and recommendations are computed locally in Python. No external API key required."
        )

    with st.form("audit_form"):
        col_input, col_btn = st.columns([5, 1])
        with col_input:
            target_url = st.text_input(
                "Product Website URL",
                placeholder="https://example.com",
                label_visibility="collapsed",
            )
        with col_btn:
            submitted = st.form_submit_button("Run SEO Audit", type="primary", use_container_width=True)

    if submitted:
        cleaned_url = target_url.strip()
        if not cleaned_url:
            st.error("Please enter a website URL (for example, https://example.com).")
        else:
            with st.spinner("Crawling website, analyzing 5 SEO metrics, and generating recommendations..."):
                try:
                    response = requests.post(
                        f"{api_base_url}/api/audit",
                        json={
                            "url": cleaned_url,
                            "max_pages": max_pages,
                            "max_depth": max_depth,
                            "request_delay": request_delay,
                        },
                        timeout=180,
                    )
                    if response.status_code == 200:
                        st.session_state["audit_result"] = response.json()
                    else:
                        try:
                            err_payload = response.json()
                            detail = err_payload.get("detail") or err_payload
                        except ValueError:
                            detail = response.text
                        st.error(f"Audit failed (HTTP {response.status_code}): {detail}")
                except requests.ConnectionError:
                    st.error(
                        f"Could not connect to FastAPI backend at {api_base_url}. "
                        "Make sure Uvicorn is running (uvicorn app.main:app --reload)."
                    )
                except requests.Timeout:
                    st.error("The audit request timed out. Try lowering Max Pages or checking the target URL.")
                except requests.RequestException as exc:
                    st.error(f"Request error: {exc}")

    audit_data = st.session_state.get("audit_result")
    if not audit_data:
        st.info("Enter a public product website URL above and click **Run SEO Audit** to begin.")
        with st.expander("How SEO Metrics Are Evaluated", expanded=False):
            render_metric_explanations()
        return

    # B. OVERALL SEO SCORE
    st.divider()
    st.subheader("Overall SEO Score")
    score_col, meta_col = st.columns([1.2, 1.8])
    with score_col:
        st.plotly_chart(
            build_gauge_chart(audit_data["overall_seo_score"], audit_data["score_interpretation"]),
            use_container_width=True,
        )
    with meta_col:
        st.metric("Overall Score", f"{audit_data['overall_seo_score']} / 100", audit_data["score_interpretation"])
        st.markdown(f"**Website URL:** {audit_data['normalized_url']}")
        st.markdown(f"**Pages Crawled:** {audit_data['pages_crawled']} (Failed: {audit_data['pages_failed']})")
        st.markdown(f"**Audit Timestamp (UTC):** {audit_data['audit_timestamp']}")
        st.info(audit_data["scoring_breakdown"]["formula_explanation"])

    # C. FIVE SEO METRIC CARDS
    st.subheader("Five SEO Metrics")
    metrics = audit_data["scoring_breakdown"]["metrics"]
    row1_cols = st.columns(3)
    for idx in range(3):
        with row1_cols[idx]:
            render_metric_card(metrics[idx])
    row2_cols = st.columns(2)
    for idx in range(2):
        with row2_cols[idx]:
            render_metric_card(metrics[idx + 3])

    # D. DETAILED AUDIT RESULTS
    st.subheader("Detailed Audit Results")

    with st.expander("1. Title Tag and Meta Description Details"):
        tm = audit_data["title_and_meta"]
        st.write(tm["explanation"])
        if tm["page_results"]:
            df_tm = pd.DataFrame(tm["page_results"])
            st.dataframe(df_tm, use_container_width=True)
        else:
            st.warning("No page-level title/meta results available.")

    with st.expander("2. Broken Internal Links Details"):
        bl = audit_data["broken_internal_links"]
        st.write(bl["explanation"])
        if bl["broken_links"]:
            st.markdown("**Confirmed Broken Internal Links (HTTP 4xx/5xx):**")
            st.dataframe(pd.DataFrame(bl["broken_links"]), use_container_width=True)
        else:
            st.success("Zero confirmed broken internal links found.")
        if bl["inaccessible_links"]:
            st.markdown("**Inaccessible / Unverified Internal Links (Timeouts / Network Errors):**")
            st.dataframe(pd.DataFrame(bl["inaccessible_links"]), use_container_width=True)

    with st.expander("3. Heading Structure Details"):
        hd = audit_data["heading_structure"]
        st.write(hd["explanation"])
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Pages Missing H1", hd["pages_missing_h1"])
        c2.metric("Pages Multiple H1", hd["pages_multiple_h1"])
        c3.metric("Empty Headings", hd["total_empty_headings"])
        c4.metric("Hierarchy Issues", hd["pages_with_hierarchy_issues"])
        if hd["page_results"]:
            rows = [
                {
                    "URL": p["url"],
                    "H1 Count": p["h1_count"],
                    "Empty Headings": p["empty_headings_count"],
                    "Status": p["status"],
                    "Issues": "; ".join(p["hierarchy_issues"]) if p["hierarchy_issues"] else "None",
                }
                for p in hd["page_results"]
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True)

    with st.expander("4. Image Optimization Details"):
        im = audit_data["image_optimization"]
        st.write(im["explanation"])
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Images", im["total_images"])
        c2.metric("Missing ALT", im["images_missing_alt"])
        c3.metric("Empty ALT", im["images_empty_alt"])
        c4.metric("Descriptive ALT", im["images_descriptive_alt"])
        if im["issues"]:
            st.dataframe(pd.DataFrame(im["issues"]), use_container_width=True)
        elif im["total_images"] > 0:
            st.success("All detected images have descriptive or decorative ALT attributes.")

    with st.expander("5. AI Search Readiness / Structured Data Details"):
        sd = audit_data["ai_search_readiness"]
        st.write(sd["explanation"])
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Pages Analyzed", sd["pages_analyzed"])
        c2.metric("Pages With Schema", sd["pages_with_structured_data"])
        c3.metric("Missing Schema", sd["pages_without_structured_data"])
        c4.metric("Invalid JSON-LD Pages", sd["pages_with_invalid_json_ld"])
        st.markdown(
            f"**Detected Schema Types:** {', '.join(sd['detected_schema_types']) if sd['detected_schema_types'] else 'None'}"
        )
        if sd["page_results"]:
            rows = [
                {
                    "URL": p["url"],
                    "Has Structured Data": p["has_structured_data"],
                    "JSON-LD Blocks": p["json_ld_blocks"],
                    "Schema Types": ", ".join(p["schema_types"]) if p["schema_types"] else "None",
                    "Invalid JSON-LD": p["invalid_json_ld_count"],
                    "Status": p["status"],
                }
                for p in sd["page_results"]
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True)

    if audit_data["crawl_warnings"] or audit_data["crawl_errors"]:
        with st.expander("Crawl Warnings & Errors"):
            for warning in audit_data["crawl_warnings"]:
                st.warning(warning)
            for err in audit_data["crawl_errors"]:
                st.error(err)

    # E. METRIC EXPLANATIONS
    st.subheader("Metric Explanations & Scoring Methodology")
    render_metric_explanations()

    # F. AI-ASSISTED SEO RECOMMENDATIONS (BUILT-IN PYTHON ENGINE)
    st.subheader("AI-Assisted SEO Recommendations")
    st.info("Powered by the built-in Python recommendation engine. No external API key required.")

    recs = audit_data["recommendations"]["recommendations"]
    if not recs:
        st.success("No SEO issues were detected across the audited pages—no corrective actions needed.")
    else:
        for priority_level in ("High", "Medium", "Low"):
            group = [r for r in recs if r["priority"] == priority_level]
            if not group:
                continue
            color = PRIORITY_COLOR_MAP.get(priority_level, "#334155")
            st.markdown(f"#### {priority_level} Priority ({len(group)})")
            for rec in group:
                with st.container(border=True):
                    st.markdown(
                        f"<span style='color: {color}; font-weight: 700;'>{rec['priority']} Priority</span> "
                        f"· <em>{rec['seo_metric']}</em> — <strong>{rec['issue']}</strong>",
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"**Evidence:** {rec['evidence']}")
                    st.markdown(f"**Why it matters:** {rec['why_it_matters']}")
                    st.markdown(f"**Recommended solution:** {rec['recommended_action']}")
                    st.markdown(
                        f"**Expected benefit:** {rec['expected_benefit']} | "
                        f"**Timeframe:** {rec['timeframe']}"
                    )

    # G. EXPORT
    st.subheader("Export Audit Report")
    exp_col1, exp_col2 = st.columns(2)
    with exp_col1:
        st.download_button(
            label="Download JSON Report",
            data=json.dumps(audit_data, indent=2),
            file_name="seo_audit_report.json",
            mime="application/json",
            use_container_width=True,
        )
    with exp_col2:
        st.download_button(
            label="Download CSV Summary",
            data=build_csv_summary(audit_data),
            file_name="seo_audit_summary.csv",
            mime="text/csv",
            use_container_width=True,
        )


if __name__ == "__main__":
    main()
