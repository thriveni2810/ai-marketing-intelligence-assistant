# Live Website Audit Results (`RESULTS.md`)

## Selected Website & Reason for Selection
- **Target Website**: `https://streamlit.io` (normalized to `https://streamlit.io/`)
- **Reason for Selection**: Streamlit is a real, publicly accessible software product website with marketing landing pages, navigation links, product visuals, and Schema.org metadata—making it a realistic test case for a marketing team auditing product SEO and AI search readiness.
- **Audit Configuration**: `max_pages = 10`, `max_depth = 2`, `request_delay = 0.2s`
- **Audit Timestamp (UTC)**: `2026-12-10T14:02:48.854856+00:00`
- **Pages Crawled**: `10` (Failed: `0`)

---

## Overall SEO Score & Breakdown

- **Overall SEO Score**: **93.4 / 100** (**Excellent**, status: `pass`)
- **Formula Used**:
  `(Title & Meta × 0.30) + (Broken Internal Links × 0.25) + (Heading Structure × 0.15) + (Image Optimization × 0.15) + (AI Search Readiness × 0.15)`

| Metric | Weight | Raw Score | Weighted Contribution | Status | Issues Found |
|---|---:|---:|---:|---|---:|
| Title and Meta Description | 30% | 97.50 | 29.25 | `pass` | 1 |
| Broken Internal Links | 25% | 100.00 | 25.00 | `pass` | 0 |
| Heading Structure | 15% | 81.00 | 12.15 | `warning` | 11 |
| Image Optimization | 15% | 100.00 | 15.00 | `pass` | 0 |
| AI Search Readiness | 15% | 80.00 | 12.00 | `pass` | 2 |
| **Total** | **100%** | — | **93.40** | **`pass`** | **14** |

---

## Detailed Metric Findings

### 1. Title Tag and Meta Description (`97.5 / 100` — `pass`)
- **9 of 10 pages passed** both the title (`30–60` chars) and meta description (`70–160` chars) rules.
- **1 issue detected**: `https://streamlit.io/playground` has a short title (`"Playground • Streamlit"`, `22` characters, status `too_short`). All 10 meta descriptions passed (`136–158` characters).

### 2. Broken Internal Links (`100.0 / 100` — `pass`)
- Checked **21 unique internal link destinations**; all 21 returned valid HTTP responses.
- **0 confirmed broken links** (`4xx`/`5xx`) and **0 inaccessible/timeout links**.

### 3. Heading Structure (`81.0 / 100` — `warning`)
- **1 page missing an H1 tag**: `https://streamlit.io/become-a-creator` (`h1_count = 0`).
- **0 pages with multiple H1 tags** and **0 empty headings**.
- **All 10 crawled pages** triggered a structural hierarchy warning (`"First heading on the page is H4 instead of H1."`) due to an `H4` element appearing in the site header/navigation markup before the page's primary `H1`.

### 4. Image Optimization (`100.0 / 100` — `pass`)
- **29 images analyzed** across 10 pages: **29 descriptive ALT texts**, `0` missing ALT attributes, `0` empty ALT attributes, and `0` generic ALT attributes.

### 5. AI Search Readiness / Structured Data (`80.0 / 100` — `pass`)
- **8 of 10 pages** contained valid `JSON-LD` (`0` invalid JSON-LD blocks).
- **2 pages lacked structured data**: `https://streamlit.io/become-a-creator` and `https://streamlit.io/playground`.
- **Detected Schema.org Types**: `Answer`, `FAQPage`, `Offer`, `Organization`, `Question`, `SoftwareApplication`.

---

## Generated Recommendations (Actual Execution Output)

Generated completely offline from the completed crawl data by **`PythonRuleBasedRecommendationEngine`** (`source: "python_rule_based"`, `requires_api_key: false`):

1. **[High Priority | Heading Structure]** *Add a primary H1 heading to 1 page(s)* — Evidence: `Pages with 0 H1 tags: https://streamlit.io/become-a-creator.` Solution: Add one descriptive `<h1>` near the top of the main content area.
2. **[Medium Priority | Heading Structure]** *Fix heading hierarchy and empty headings on 10 page(s)* — Evidence: `Detected 0 empty heading(s) and structural jumps across 10 page(s) (e.g., https://streamlit.io/: First heading on the page is H4 instead of H1.).` Solution: Place the primary `H1` before lower-level headings and avoid skipping heading levels.
3. **[Medium Priority | AI Search Readiness]** *Evaluate and add Schema.org structured data on 2 page(s)* — Evidence: `2 of 10 page(s) lacked JSON-LD/Schema.org markup (e.g., https://streamlit.io/become-a-creator, https://streamlit.io/playground).` Solution: Add valid JSON-LD tailored to those templates.
4. **[Medium Priority | Title Tag and Meta Description]** *Adjust 1 title tag(s) outside the 30-60 character target* — Evidence: `Found 1 short (<30) and 0 long (>60) titles: https://streamlit.io/playground (22 chars, too_short).` Solution: Expand the title to 30–60 characters.

---

## Automated Testing & Export Verification

- **Pytest Suite (`pytest -v`)**: **24 passed** (0 failed) across `tests/test_ai.py`, `tests/test_api.py`, `tests/test_crawler.py`, `tests/test_scoring.py`, and `tests/test_seo.py` using mocked HTTP/DNS and `sample_data/sample.html`.
- **Key-Free Startup Verification**: Tested FastAPI (`GET /health` -> `200 OK`, `POST /api/audit` -> `200 OK`) and Streamlit (`http://127.0.0.1:8501` -> `200 OK`) with `GEMINI_API_KEY` unset.
- **JSON & CSV Export Verification**: Verified valid JSON serialization (`AuditResponse`) and CSV summary generation (`build_csv_summary`) containing overview, metric scores, page-level title/meta details, and recommendations.

---

## Crawl Warnings & Known Issues
- **Crawl Warnings / Errors**: `0` warnings and `0` errors during the 10-page crawl of `https://streamlit.io`.
- **Scope Limitation**: Bounded to `max_pages = 10` and `max_depth = 2` to complete cleanly in one request.
- **Known Issue — Header Subheading Before H1**: Sites that place an `<h4>` inside a top navigation dropdown before the main hero `<h1>` (as observed on all 10 pages of `streamlit.io`) trigger a `"First heading on the page is H4 instead of H1"` hierarchy warning.
- **Known Issue — Static HTML Only**: Client-side JavaScript-rendered content (SPAs without SSR) is not executed by `requests` + `BeautifulSoup4`.
