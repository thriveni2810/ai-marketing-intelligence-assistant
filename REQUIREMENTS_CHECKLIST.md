# Assignment Requirements Checklist (`REQUIREMENTS_CHECKLIST.md`)

Status legend:
- **Fully Implemented**: Built, integrated, and verified via tests or live execution.
- **Partially Implemented**: Core capability works locally via a simplified/offline design; optional external extension not active.
- **Not Implemented**: Excluded intentionally (e.g., live external Gemini API calls without an API key).
- **Manually Pending**: Requires personal action by the student prior to submission.

| Requirement | Implementation Summary | File / Module | Verification Method | Status |
|---|---|---|---|---|
| Website URL validation & SSRF protection | Validates HTTP/HTTPS, blocks localhost/private/link-local IPs, revalidates DNS & redirects | `app/crawler/url_utils.py`, `app/crawler/crawler.py` | `pytest` (`test_crawler.py`, `test_api.py`) | **Fully Implemented** |
| Internal BFS website crawler | Deduplicates normalized URLs, handles relative/absolute links, respects `robots.txt`, configurable limits | `app/crawler/crawler.py`, `app/crawler/robots.py` | `pytest` + live crawl on `https://streamlit.io` | **Fully Implemented** |
| Metric 1: Title Tag & Meta Description | Evaluates `30–60` title and `70–160` meta rules with page-level reporting | `app/seo/title_meta.py` | `pytest` + live `https://streamlit.io` audit | **Fully Implemented** |
| Metric 2: Broken Internal Links | Detects `4xx`/`5xx` internal links, excludes external links, caches checks, separates timeouts | `app/seo/broken_links.py` | `pytest` + live `https://streamlit.io` audit | **Fully Implemented** |
| Metric 3: Heading Structure | Checks missing/multiple H1s, empty headings, and skipped hierarchy levels | `app/seo/headings.py` | `pytest` + live `https://streamlit.io` audit | **Fully Implemented** |
| Metric 4: Image Optimization | Detects missing ALT, non-descriptive ALT, and handles decorative `alt=""` appropriately | `app/seo/images.py` | `pytest` + live `https://streamlit.io` audit | **Fully Implemented** |
| Metric 5: AI Search Readiness | Validates `JSON-LD` syntax, extracts `Schema.org` types, avoids unsupported ranking claims | `app/seo/structured_data.py` | `pytest` + live `https://streamlit.io` audit | **Fully Implemented** |
| Weighted Overall SEO Score (0–100) | Fixed `30/25/15/15/15` weights in Python, handles unavailable metrics transparently | `app/seo/scoring.py` | `pytest` (`test_scoring.py`) + live audit | **Fully Implemented** |
| Python Rule-Based Recommendation Engine | Generates High/Medium/Low recommendations from 11+ real issue types without API keys; returns `[]` on clean audits | `app/ai/recommendations.py` | `pytest` (`test_ai.py`) + live `https://streamlit.io` audit | **Fully Implemented** |
| Live Google Gemini LLM Integration | External `google-genai` API calls removed because no `GEMINI_API_KEY` is available; modular `BaseRecommendationEngine` hook retained for future use | `app/ai/recommendations.py` | Code inspection & key-free verification | **Not Implemented** *(Optional Future Enhancement; replaced by Python engine)* |
| JavaScript SPA Rendering | Static HTML crawling via `requests` + `BeautifulSoup4` only | `app/crawler/crawler.py` | Code inspection & `LIMITATIONS.md` | **Partially Implemented** *(Static HTML only)* |
| FastAPI Backend (`GET /health`, `POST /api/audit`) | Pydantic validation, Swagger UI, structured 400/422/502/504 errors, works with zero API keys | `app/main.py`, `app/api/routes.py`, `app/services/audit_service.py` | `TestClient` + live Uvicorn verification | **Fully Implemented** |
| Streamlit Dashboard + Plotly + JSON/CSV Export | Header, Plotly gauge, 5 KPI cards, expandable details, priority-grouped recommendations, JSON & CSV downloads | `frontend/dashboard.py` | Live Streamlit HTTP 200 probe + `build_csv_summary` test | **Fully Implemented** |
| Automated Test Suite (15+ tests) | 24 repeatable offline tests using mocked HTTP/DNS and local HTML fixtures | `tests/*.py`, `sample_data/sample.html` | `pytest -v` (`24 passed`) | **Fully Implemented** |
| Project Documentation & Live Results | `README.md`, `RESULTS.md`, `DECISIONS.md`, `AI_USAGE.md`, `LIMITATIONS.md`, `DEMO_SCRIPT.md`, `REQUIREMENTS_CHECKLIST.md` | Project root | Documentation consistency audit | **Fully Implemented** |
| Git Repository & Clean Commits | Staged commits, `.gitignore` excluding `.env`, no API keys committed | `.git/`, `.gitignore`, `.env.example` | `git log --oneline` & `git status` | **Fully Implemented** |
| Demo Video Recording & Personal Review | Record 2–5 minute screen demo using `DEMO_SCRIPT.md`; confirm `[Confirm Personally]` note in `AI_USAGE.md` | `DEMO_SCRIPT.md`, `AI_USAGE.md` | Student execution | **Manually Pending** |
