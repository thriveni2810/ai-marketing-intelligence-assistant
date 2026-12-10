# Live Website Audit Results (`RESULTS.md`)

## Selected Website & Reason for Selection
- **Target Website**: `https://streamlit.io` (normalized to `https://streamlit.io/`)
- **Reason for Selection**: Streamlit is a real, publicly accessible software product website with marketing landing pages, navigation links, product visuals, and Schema.org metadata—making it a realistic test case for a marketing team auditing product SEO and AI search readiness.
- **Audit Configuration**: `max_pages = 10`, `max_depth = 2`, `request_delay = 0.2s`
- **Audit Timestamp (UTC)**: `2026-12-10T13:57:44.145932+00:00`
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

Because `GEMINI_API_KEY` was not set in the local environment during this run, the application automatically used its **deterministic Python rule-based fallback**:

1. **[High Priority]** *Standardize H1 heading tags across pages* — Evidence: `1 page(s) lack an H1 and 0 page(s) have multiple H1 tags (e.g., https://streamlit.io/become-a-creator).` Action: Ensure every page has one descriptive H1 and demote secondary section headers to H2/H3.
2. **[Medium Priority]** *Optimize title tag and meta description lengths* — Evidence: `Detected 1 short and 0 long titles (e.g., https://streamlit.io/playground).` Action: Expand the `/playground` title to 30–60 characters.
3. **[Medium Priority]** *Add Schema.org JSON-LD structured data to key pages* — Evidence: `2 of 10 crawled page(s) had no detected JSON-LD or Schema.org markup.` Action: Add appropriate JSON-LD templates (`WebSite` / `SoftwareApplication` / `Organization`) to `/become-a-creator` and `/playground`.

---

## Crawl Warnings & Limitations Observed
- **Crawl Warnings / Errors**: `0` warnings and `0` errors during the 10-page crawl.
- **Scope Limitation**: Bounded to `max_pages = 10` and `max_depth = 2` to complete cleanly in one request; deeper blog or documentation subdomains were intentionally excluded by same-host and depth limits.
- **No Gemini Live Key**: Recommendations above came from the verified Python fallback; live Gemini phrasing requires configuring `GEMINI_API_KEY` in `.env`.
