# AI Marketing Intelligence Assistant

An AI-powered website SEO auditing and marketing intelligence application built with **Python**, **FastAPI**, **Streamlit**, **Plotly**, and the **Google Gemini API**.

## Project Objectives

A marketing manager can enter a product website URL and run an end-to-end technical SEO audit that:
1. Crawls internal website pages safely while respecting `robots.txt` and preventing SSRF attacks.
2. Evaluates five core SEO metrics with transparent, deterministic Python formulas.
3. Computes an overall 0–100 SEO score using fixed weights.
4. Displays page-level findings and interactive visualizations in a clean dashboard.
5. Uses Google Gemini (with a deterministic Python fallback when no API key is available) to translate real audit findings into prioritized weekly recommendations.
6. Exports complete reports in JSON and CSV formats.

## Features

- **Safe Internal Website Crawler**: Breadth-first crawling with URL normalization, duplicate prevention, redirect revalidation, `robots.txt` compliance, configurable crawl depth/page limits/delay, and SSRF protection (blocking localhost, private IP ranges, link-local addresses, and private DNS resolutions).
- **Five Deterministic SEO Metrics**:
  1. **Title Tag & Meta Description (30%)**: Character length checks (`30–60` for titles, `70–160` for meta descriptions) with page-level reporting.
  2. **Broken Internal Links (25%)**: Detects confirmed `4xx`/`5xx` internal links, excludes external links, caches destination checks, and separates timeouts/network errors as inaccessible links.
  3. **Heading Structure (15%)**: Inspects `H1–H6` hierarchy, missing/multiple H1s, empty headings, and skipped heading levels.
  4. **Image Optimization (15%)**: Measures missing `alt` attributes, descriptive ALT text, and distinguishes decorative empty `alt=""` from hard missing-ALT errors.
  5. **AI Search Readiness / Structured Data (15%)**: Validates `<script type="application/ld+json">` syntax and detects `Schema.org` types (`Organization`, `Product`, `WebSite`, `BreadcrumbList`, `Article`, etc.).
- **Weighted Overall SEO Score (0–100)**: Transparent formula with score interpretation (`Excellent`, `Good`, `Needs Improvement`, `Poor`) and proportional weight normalization when any metric is unavailable.
- **Gemini AI Recommendation Engine**: Uses the official `google-genai` SDK with structured JSON output (`High`, `Medium`, `Low` priority). Automatically falls back to deterministic Python rules if `GEMINI_API_KEY` is missing or the API fails.
- **FastAPI Backend + Streamlit Frontend**: Clean separation between API routes, crawling, SEO scoring, AI interpretation, and UI visualization.

## Technology Stack

- **Backend**: Python 3.11+ (tested on Python 3.12), FastAPI, Uvicorn, Pydantic
- **Frontend**: Streamlit, Plotly, Pandas
- **Crawler & HTML Parsing**: `requests`, `beautifulsoup4`, `urllib.parse`, `urllib.robotparser`
- **AI Integration**: `google-genai` (Google Gemini API)
- **Testing**: `pytest`, `fastapi.testclient`, `httpx`, mocked HTTP/DNS fixtures

## System Requirements

- Python 3.11 or higher
- `pip` package manager
- Internet connection (only required for live website crawling and optional Gemini API calls)

## Installation Instructions

1. **Navigate to the project directory**:
   ```bash
   cd ai-marketing-intelligence-assistant
   ```

2. **Create and activate a virtual environment** (recommended):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(On macOS/Linux: `python3 -m venv .venv && source .venv/bin/activate`)*

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Environment Setup & Gemini API Configuration

1. Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Open `.env` and set your Google Gemini API key (optional—the app still works using deterministic Python recommendations if omitted):
   ```env
   GEMINI_API_KEY=your_api_key_here
   GEMINI_MODEL=gemini-2.5-flash
   ```
   Never commit `.env` or hardcode API keys in source files.

## Running the Application

Start the **FastAPI backend** in terminal 1:
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
- Swagger API documentation: `http://127.0.0.1:8000/docs`
- Health check endpoint: `http://127.0.0.1:8000/health`

Start the **Streamlit frontend** in terminal 2:
```bash
streamlit run frontend/dashboard.py
```
Then open the local URL printed by Streamlit (typically `http://localhost:8501`).

## API Endpoint Examples

### `GET /health`
```bash
curl http://127.0.0.1:8000/health
```
Example response:
```json
{
  "status": "healthy",
  "service": "AI Marketing Intelligence Assistant",
  "gemini_configured": false
}
```

### `POST /api/audit`
```bash
curl -X POST http://127.0.0.1:8000/api/audit \
  -H "Content-Type: application/json" \
  -d "{\"url\": \"https://example.com\", \"max_pages\": 15, \"max_depth\": 2}"
```

## Running Automated Tests

All tests use local HTML fixtures and mocked HTTP/DNS responses (no live website or Gemini API key required):
```bash
pytest -v
```

## Architecture Explanation

```
Streamlit Dashboard (frontend/dashboard.py)
        │  HTTP POST /api/audit
        ▼
FastAPI Routes (app/api/routes.py)
        │
        ▼
Audit Service Orchestrator (app/services/audit_service.py)
   ├──► Website Crawler (app/crawler/)  ──► SSRF checks, robots.txt, BFS crawl
   ├──► 5 SEO Analyzers (app/seo/)      ──► Pure Python metric evaluation
   ├──► Scoring Engine (app/seo/scoring.py) ──► Weighted 0-100 calculation
   └──► AI Engine (app/ai/recommendations.py) ──► Gemini JSON or Python fallback
```

## Project Folder Structure

```text
ai-marketing-intelligence-assistant/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── crawler/
│   │   ├── __init__.py
│   │   ├── crawler.py
│   │   ├── robots.py
│   │   └── url_utils.py
│   ├── seo/
│   │   ├── __init__.py
│   │   ├── broken_links.py
│   │   ├── headings.py
│   │   ├── images.py
│   │   ├── scoring.py
│   │   ├── structured_data.py
│   │   └── title_meta.py
│   ├── ai/
│   │   ├── __init__.py
│   │   └── recommendations.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── audit.py
│   └── services/
│       ├── __init__.py
│       └── audit_service.py
├── frontend/
│   ├── __init__.py
│   └── dashboard.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_ai.py
│   ├── test_api.py
│   ├── test_crawler.py
│   ├── test_scoring.py
│   └── test_seo.py
├── sample_data/
│   └── sample.html
├── .env.example
├── .gitignore
├── pytest.ini
├── requirements.txt
├── README.md
├── RESULTS.md
├── DECISIONS.md
├── AI_USAGE.md
├── DEMO_SCRIPT.md
└── REQUIREMENTS_CHECKLIST.md
```

## Limitations

- Crawls static HTML returned by HTTP `GET`; pages rendered purely via client-side JavaScript (SPAs without SSR) may show limited content.
- Bounded by default `max_pages=30` and `max_depth=3` so large enterprise sites are sampled rather than exhaustively crawled.
- Image optimization inspects `alt` attributes rather than image file size, dimensions, or next-gen compression formats.
- Structured data checks JSON-LD syntax and Schema.org `@type` presence, not full Google Rich Results eligibility.
- Does not guarantee search rankings or placement in ChatGPT, Perplexity, or Google AI Overviews.
