# AI Marketing Intelligence Assistant

## 🎥 Project Demonstration

**Watch the complete 6-minute project demonstration:**

[▶ Watch AI Marketing Intelligence Assistant on YouTube](https://youtu.be/w6Fbwv0vkd0)

The demonstration covers:
- Live website crawling and SEO auditing.
- Overall SEO score and five SEO metrics.
- Automatic prioritized recommendations.
- Detailed audit findings.
- JSON and CSV report downloads.
- Project architecture and automated testing.

---

## 1. Project Overview

**AI Marketing Intelligence Assistant** is a full-stack technical SEO auditing and marketing intelligence web application built with **Python, FastAPI, Streamlit, and Plotly**.

The application works locally without any Gemini API key, external LLM, or paid AI subscription. Internet access is only needed when crawling a live external website; all SEO analysis, scoring, and prioritized recommendations are computed deterministically in Python.

## 2. Project Objectives

The application enables a marketing team or product owner to:

1. Enter a public product website URL and launch an automated crawl.
2. Safely crawl internal pages while respecting `robots.txt` and SSRF security protections.
3. Evaluate five core technical and content SEO metrics with page-level transparency.
4. Calculate a weighted `0–100` overall SEO score in Python.
5. Receive prioritized, evidence-backed action items from a built-in Python rule-based recommendation engine.
6. Export complete audit results as **JSON** and **CSV** reports.

## 3. Features

- **SSRF-Safe Breadth-First Crawler:** Validates HTTP/HTTPS URLs, resolves relative links, strips fragments, normalizes URLs, deduplicates visited URLs, follows redirects safely, respects `robots.txt` and crawl-delay settings, and blocks localhost, private, loopback, and link-local IP addresses.
- **Five Deterministic SEO Analyzers:** Evaluates Title and Meta tags, Broken Internal Links, Heading Structure (`H1–H6`), Image Optimization (`ALT` attributes), and AI Search Readiness (`JSON-LD` / `Schema.org`).
- **Transparent Weighted Scoring:** Computes a `0–100` score with proportional weight normalization when a metric cannot be evaluated.
- **Built-in Python Recommendation Engine:** Generates High, Medium, and Low priority recommendations directly from detected audit defects.
- **Interactive Streamlit Dashboard and REST API:** Includes Swagger UI at `/docs`, health endpoint at `/health`, Plotly gauge visualization, expandable page-level tables, and JSON/CSV downloads.

## 4. Technology Stack

| Component | Technologies |
|---|---|
| Backend | Python 3.11+, FastAPI, Uvicorn, Pydantic |
| Frontend | Streamlit, Plotly, Pandas |
| Web Crawling | Requests, BeautifulSoup4 |
| URL and Security | urllib.parse, urllib.robotparser, ipaddress, socket |
| Recommendation Engine | Python Rule-Based Engine |
| Testing | pytest, FastAPI TestClient, httpx |
| Version Control | Git and GitHub |

## 5. System Architecture

```text
Streamlit Dashboard
(frontend/dashboard.py)
          |
          | HTTP POST /api/audit
          v
FastAPI API Layer
(app/api/routes.py)
          |
          v
Audit Service Orchestrator
(app/services/audit_service.py)
          |
          +----> Website Crawler (app/crawler/)
          |       SSRF checks, robots.txt, BFS crawl
          |
          +----> Five SEO Analyzers (app/seo/)
          |       Python-based metric analysis
          |
          +----> Scoring Engine (app/seo/scoring.py)
          |       Weighted 0-100 score calculation
          |
          +----> Recommendation Engine
                  (app/ai/recommendations.py)
                  Python-based prioritization
```

## 6. Five SEO Metrics and Their Purposes

### 1. Title Tag and Meta Description – 30%

File: `app/seo/title_meta.py`

- Evaluates page titles and meta descriptions.
- Checks whether title and description lengths fall within configured ranges.
- Helps improve search-result presentation and organic click-through potential.

**Scoring:**
- 50 points per passing tag.
- 25 points if present but outside the configured range.
- 0 points if missing.
- Scores are averaged across pages.

### 2. Broken Internal Links – 25%

File: `app/seo/broken_links.py`

- Checks internal website links.
- Identifies confirmed HTTP 4xx and 5xx responses.
- Tracks timeouts and network errors separately as inaccessible links.

**Scoring:**
- 100 when there are no broken or inaccessible links.
- Reduced based on healthy destination ratio and per-broken-link penalties.

### 3. Heading Structure – 15%

File: `app/seo/headings.py`

- Checks heading organization from H1 to H6.
- Identifies missing H1 headings, multiple H1 headings, skipped levels, and empty headings.
- Supports content organization and accessibility.

**Scoring:**
- Starts at 100 points per page.
- 40-point deduction for a missing H1.
- 25-point deduction for multiple H1 headings.
- 15-point deduction for skipped levels or a non-H1 first heading.
- 10-point deduction for empty headings.

### 4. Image Optimization – 15%

File: `app/seo/images.py`

- Checks image ALT attributes.
- Identifies missing, generic, and empty ALT text.
- Supports accessibility and image understanding.

**Scoring:**
- 100 points for descriptive ALT text or explicitly decorative images.
- 75 points for unannotated empty ALT text.
- 50 points for generic ALT text.
- 0 points for missing ALT attributes.

### 5. AI Search Readiness / Structured Data – 15%

File: `app/seo/structured_data.py`

- Checks JSON-LD structured data.
- Identifies Schema.org types such as Organization, Product, WebSite, BreadcrumbList, and Article.
- Helps search engines and other systems interpret structured website information.

**Scoring:**
- 75 base points.
- 25 bonus points for recognized Schema.org types.
- 30-point deduction per invalid JSON-LD block.

Structured data does not guarantee rich search results or AI overview placement.

## 7. SEO Scoring Methodology

The overall SEO score is calculated using the following weighted formula:

\[
\begin{aligned}
\text{Overall Score} ={}&
(\text{Title/Meta}\times0.30)\\
&+(\text{Broken Links}\times0.25)\\
&+(\text{Headings}\times0.15)\\
&+(\text{Images}\times0.15)\\
&+(\text{AI Readiness}\times0.15)
\end{aligned}
\]

**Score Interpretation:**

| Score | Classification |
|---|---|
| 90–100 | Excellent |
| 75–89 | Good |
| 50–74 | Needs Improvement |
| 0–49 | Poor |

**Unavailable Metrics:**

If a metric cannot be evaluated, it returns `score = None` rather than silently receiving 100. Its weight is proportionally redistributed across the remaining evaluated metrics.

## 8. Python-Based Recommendation Engine

The recommendation engine is implemented in:

`app/ai/recommendations.py`

It uses `PythonRuleBasedRecommendationEngine` instead of Gemini or an external LLM.

The engine analyzes audit findings such as:

- Missing or out-of-range titles and descriptions.
- Broken or inaccessible internal links.
- Missing or multiple H1 headings.
- Heading hierarchy problems and empty headings.
- Missing or generic image ALT text.
- Invalid JSON-LD.
- Missing structured data.

Each recommendation can contain:

- Priority: High, Medium, or Low.
- SEO metric.
- Detected issue.
- Audit evidence.
- Why the issue matters.
- Recommended action.
- Expected benefit.
- Suggested timeframe.

The `BaseRecommendationEngine` interface supports future integration of an optional LLM provider without requiring changes to the existing API and frontend architecture.

## 9. Installation Instructions

Clone the repository:

```bash
git clone <your-repo-url>
cd ai-marketing-intelligence-assistant
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the environment:

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux:**

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## 10. Environment Setup

**No API key is required.**

The application runs with default settings and does not require a Gemini API key or paid AI subscription.

Optionally, copy `.env.example` to `.env` to customize crawler limits or logging.

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

## 11. Startup Instructions

### Start FastAPI Backend – Terminal 1

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend URLs:

- Swagger API Documentation: http://127.0.0.1:8000/docs
- Health Check: http://127.0.0.1:8000/health

### Start Streamlit Frontend – Terminal 2

```bash
streamlit run frontend/dashboard.py
```

Dashboard URL:

http://localhost:8501

## 12. API Endpoint Documentation

### GET /health

Returns service health without requiring credentials.

Example response:

```json
{
  "status": "healthy",
  "service": "AI Marketing Intelligence Assistant",
  "recommendation_engine": "python_rule_based",
  "external_api_key_required": false
}
```

### POST /api/audit

Performs a website SEO audit.

Example request:

```json
{
  "url": "https://example.com",
  "max_pages": 30,
  "max_depth": 3,
  "request_delay": 0.25
}
```

**Possible Responses:**

| Status Code | Description |
|---|---|
| 200 OK | Full AuditResponse JSON |
| 400 Bad Request | Invalid URL or SSRF-blocked address |
| 422 Unprocessable Entity | Missing or invalid request fields |
| 502 Bad Gateway | Unreachable target website |
| 504 Gateway Timeout | Request timeout |

## 13. Automated Testing Instructions

Run the automated test suite:

```bash
pytest -v
```

**Latest recorded test result:**

```text
24 passed, 0 failed
```

The tests cover:

- API endpoints.
- URL validation.
- Crawler security.
- SEO analysis.
- Scoring calculations.
- Recommendation generation.

Tests use local HTML fixtures and mocked HTTP/DNS responses.

## 14. JSON and CSV Export Instructions

After running an audit in the Streamlit dashboard, scroll to **Export Audit Report**.

- **Download JSON Report:** Downloads the full structured SEO audit report.
- **Download CSV Summary:** Downloads a summary containing overview metrics, metric scores, page-level title/meta findings, broken links, and prioritized recommendations.

## 15. Example Application Workflow

1. Start the FastAPI backend and Streamlit frontend.
2. Enter a public website URL, such as `https://streamlit.io`.
3. Click **Run SEO Audit**.
4. Review the overall Plotly score gauge and five SEO metric cards.
5. Expand page-level audit findings.
6. Review recommendations grouped by High, Medium, and Low priority.
7. Download the JSON or CSV audit report.

## 16. Project Limitations and Future Improvements

Current limitations and planned improvements are documented in [LIMITATIONS.md](LIMITATIONS.md).

Planned enhancements include:

1. Integrate Playwright for JavaScript-rendered websites.
2. Add asynchronous background audits with progress updates.
3. Expand image, sitemap, and website performance checks.
4. Add historical audit storage using SQLite.
5. Improve heading hierarchy detection.
6. Support optional Gemini or other LLM-based recommendation providers.

---

## Live Website Audit Results

A live audit was performed on:

**Target:** https://streamlit.io

| Audit Result | Value |
|---|---:|
| Pages Crawled | 10 |
| Failed Pages | 0 |
| Overall SEO Score | 93.4/100 |
| SEO Classification | Excellent |
| Recommendations Generated | 4 |
| Automated Tests Passed | 24 |

See [RESULT.md](RESULT.md) for the detailed audit report.

## Technical Design Decisions

See [DECISIONS.md](DECISIONS.md) for the reasoning behind the recommendation engine, scoring weights, local runtime architecture, and technical improvements.

## AI Usage and Development Log

See [AI_USAGE.md](AI_USAGE.md) for details about AI-assisted development, debugging, independent validation, and testing.

---

## Author


**Project:** AI Marketing Intelligence Assistant

**Technology:** Python | FastAPI | Streamlit | Plotly | BeautifulSoup | Pytest

**Demo:** https://youtu.be/w6Fbwv0vkd0