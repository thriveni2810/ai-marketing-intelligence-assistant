# AI Marketing Intelligence Assistant

## 1. Project Overview

**AI Marketing Intelligence Assistant** is a full-stack technical SEO auditing and marketing intelligence web application built with **Python**, **FastAPI**, **Streamlit**, and **Plotly**.

The application works **100% locally without any Gemini API key, external LLM, or paid AI subscription**. Internet access is only needed when crawling a live external website; all SEO analysis, scoring, and prioritized recommendations are computed deterministically in Python.

## 2. Project Objectives

Enable a marketing team or product owner to:
1. Enter a public product website URL and launch an automated crawl.
2. Safely crawl internal pages while respecting `robots.txt` and SSRF security protections.
3. Evaluate five core technical and content SEO metrics with page-level transparency.
4. Calculate a weighted `0–100` overall SEO score in Python.
5. Receive prioritized, evidence-backed weekly action items from a built-in Python rule-based recommendation engine.
6. Export complete audit results as **JSON** and **CSV** reports.

## 3. Features

- **SSRF-Safe Breadth-First Crawler**: Validates `http://`/`https://` URLs, resolves relative links, strips fragments, normalizes trailing slashes and query parameters, deduplicates visited URLs, follows redirects safely (revalidating every hop), honors `robots.txt` and `crawl-delay`, and blocks localhost, private, loopback, and link-local IPs.
- **Five Deterministic SEO Analyzers**: Evaluates Title/Meta tags, Broken Internal Links, Heading Structure (`H1–H6`), Image Optimization (`ALT` attributes), and AI Search Readiness (`JSON-LD` / `Schema.org`).
- **Transparent Weighted Scoring**: Computes a `0–100` score with proportional weight normalization when any metric cannot be evaluated.
- **Built-in Python Recommendation Engine**: Generates High, Medium, and Low priority recommendations directly from detected audit defects (and produces zero fabricated issues on clean audits).
- **Interactive Streamlit Dashboard & REST API**: Swagger UI at `/docs`, health endpoint at `/health`, Plotly gauge visualization, expandable page-level tables, and JSON/CSV downloads.

## 4. Technology Stack

- **Backend**: Python 3.11+ (tested on Python 3.12.10), FastAPI, Uvicorn, Pydantic
- **Frontend**: Streamlit, Plotly, Pandas
- **Web Crawling & Parsing**: `requests`, `beautifulsoup4`, `urllib.parse`, `urllib.robotparser`, `ipaddress`, `socket`
- **Recommendation Engine**: Modular Python rule engine (`BaseRecommendationEngine` / `PythonRuleBasedRecommendationEngine`)
- **Testing & Version Control**: `pytest`, `fastapi.testclient`, `httpx`, Git

## 5. System Architecture

```text
Streamlit Dashboard (frontend/dashboard.py)
        │  HTTP POST /api/audit
        ▼
FastAPI API Layer (app/api/routes.py)
        │
        ▼
Audit Service Orchestrator (app/services/audit_service.py)
   ├──► Website Crawler (app/crawler/)                    ──► SSRF checks, robots.txt, BFS crawl
   ├──► Five SEO Analyzers (app/seo/)                     ──► Pure Python metric analysis
   ├──► Scoring Engine (app/seo/scoring.py)               ──► Weighted 0–100 score calculation
   └──► Recommendation Engine (app/ai/recommendations.py) ──► Python rule-based prioritization
```

## 6. Five SEO Metrics and Their Purposes

1. **Title Tag and Meta Description (Weight: 30%)** — `app/seo/title_meta.py`
   - *Purpose*: Titles (`30–60` chars) and meta descriptions (`70–160` chars) shape search snippets and strongly influence organic click-through rate (CTR).
   - *Scoring*: `50` pts per passing tag (`25` pts if present outside range, `0` pts if missing), averaged across pages.
2. **Broken Internal Links (Weight: 25%)** — `app/seo/broken_links.py`
   - *Purpose*: Confirmed HTTP `4xx`/`5xx` internal links harm visitor trust, waste crawl budget, and break site navigation. External links are excluded; timeouts/network errors are tracked separately as inaccessible links.
   - *Scoring*: `100` when 0 broken/inaccessible links exist; reduced by healthy destination ratio and a per-broken-link penalty otherwise.
3. **Heading Structure (Weight: 15%)** — `app/seo/headings.py`
   - *Purpose*: One clear `H1` and logical `H1–H6` nesting improve content scannability, screen-reader accessibility, and topical clarity.
   - *Scoring*: Starts at `100` per page (`-40` missing H1, `-25` multiple H1s, `-15` skipped levels/non-H1 first heading, `-10` empty headings).
4. **Image Optimization (Weight: 15%)** — `app/seo/images.py`
   - *Purpose*: Descriptive `alt` attributes support visually impaired users and help search engines understand product visuals. Explicit decorative `alt=""` is not penalized as a missing-ALT error.
   - *Scoring*: `100` pts descriptive `alt` or decorative `alt=""` with presentation hints, `75` pts unannotated `alt=""`, `50` pts generic `alt`, `0` pts missing `alt`.
5. **AI Search Readiness / Structured Data (Weight: 15%)** — `app/seo/structured_data.py`
   - *Purpose*: Valid `Schema.org` `JSON-LD` (`Organization`, `Product`, `WebSite`, `BreadcrumbList`, `Article`, etc.) helps search engines and AI systems parse entities accurately (without guaranteeing rich results or AI overview placement).
   - *Scoring*: `75` base + `25` bonus for recognized Schema.org types (`-30` per invalid JSON-LD block).

## 7. SEO Scoring Methodology

$$\text{Overall Score} = (\text{Title/Meta} \times 0.30) + (\text{Broken Links} \times 0.25) + (\text{Headings} \times 0.15) + (\text{Images} \times 0.15) + (\text{AI Readiness} \times 0.15)$$

- **Score Interpretation**: `90–100` **Excellent** | `75–89` **Good** | `50–74` **Needs Improvement** | `0–49` **Poor**
- **Unavailable Metrics**: If a metric cannot be evaluated (e.g., `0` `<img>` elements on crawled pages), it returns `score = None` (`unavailable`), is never silently awarded `100`, and its weight is proportionally redistributed across the remaining evaluated metrics.

## 8. Python-Based Recommendation Engine

The recommendation engine in `app/ai/recommendations.py` does **not** use Gemini or any external LLM. Instead, `PythonRuleBasedRecommendationEngine` inspects the completed Python audit results across 11+ defect categories (missing/out-of-range titles and descriptions, broken/inaccessible internal links, missing/multiple H1s, heading hierarchy jumps/empty headings, missing/generic image ALT text, invalid JSON-LD, and missing structured data).

Each recommendation contains `priority` (`High`, `Medium`, `Low`), `seo_metric`, `issue`, exact crawler `evidence`, `why_it_matters`, `recommended_action`, `expected_benefit`, and `timeframe`. Recommendations are sorted by severity and issue count, and zero recommendations are emitted when no issues exist. An abstract `BaseRecommendationEngine` interface allows an optional LLM provider to be added in the future.

## 9. Installation Instructions

```bash
git clone <your-repo-url>
cd ai-marketing-intelligence-assistant
python -m venv .venv
```

Activate the virtual environment:
- **Windows PowerShell**: `.\.venv\Scripts\Activate.ps1`
- **macOS/Linux**: `source .venv/bin/activate`

Install dependencies:
```bash
pip install -r requirements.txt
```

## 10. Environment Setup

**No API key is required.** The application starts and runs with default settings out of the box. Optionally copy `.env.example` to `.env` to customize crawler limits or logging:

```powershell
Copy-Item .env.example .env
```

## 11. Startup Instructions

**Start FastAPI Backend (Terminal 1):**
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
- Swagger API Docs: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/health`

**Start Streamlit Frontend (Terminal 2):**
```bash
streamlit run frontend/dashboard.py
```
- Dashboard URL: `http://localhost:8501`

## 12. API Endpoint Documentation

### `GET /health`
Returns service health without requiring credentials:
```json
{
  "status": "healthy",
  "service": "AI Marketing Intelligence Assistant",
  "recommendation_engine": "python_rule_based",
  "external_api_key_required": false
}
```

### `POST /api/audit`
Request body:
```json
{
  "url": "https://example.com",
  "max_pages": 30,
  "max_depth": 3,
  "request_delay": 0.25
}
```
Responses:
- `200 OK`: Full `AuditResponse` JSON (scores, metrics, page details, recommendations, warnings/errors).
- `400 Bad Request`: Invalid URL or SSRF-blocked local/private address.
- `422 Unprocessable Entity`: Missing or invalid request fields.
- `502 Bad Gateway` / `504 Gateway Timeout`: Unreachable target website or timeout.

## 13. Automated Testing Instructions

All 24 tests run offline using local HTML fixtures (`sample_data/sample.html`) and mocked HTTP/DNS responses:
```bash
pytest -v
```

## 14. JSON and CSV Export Instructions

After running an audit in the Streamlit dashboard, scroll to **Export Audit Report**:
- Click **Download JSON Report** to save the full structured `seo_audit_report.json`.
- Click **Download CSV Summary** to save `seo_audit_summary.csv` containing overview metrics, metric scores, page-level title/meta findings, broken links, and prioritized recommendations.

## 15. Example Application Workflow

1. Start Uvicorn (`uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`) and Streamlit (`streamlit run frontend/dashboard.py`).
2. Enter a product URL (e.g., `https://streamlit.io`) and click **Run SEO Audit**.
3. Review the overall Plotly score gauge, five metric KPI cards, and expandable page-level tables.
4. Read the **AI-Assisted SEO Recommendations** grouped by High, Medium, and Low priority.
5. Export the JSON or CSV report for your marketing team.

## 16. Project Limitations & Future Improvements

See [LIMITATIONS.md](file:///C:/Users/boddu/OneDrive/Desktop/ai-marketing-intelligence-assistant/LIMITATIONS.md) for the complete list of current technical limitations (static HTML crawling, rule-based recommendation scope, no rich-result guarantee) and planned future improvements (optional Gemini/LLM integration, headless JS rendering, expanded SEO checks, and historical audit tracking).
