# Engineering & Product Decisions (`DECISIONS.md`)

## 1. Key Assumptions
- **Static HTML Crawling**: The crawler fetches server-returned HTML via `requests` + `BeautifulSoup4` rather than running a headless browser (Playwright/Selenium), assuming target sites serve core metadata and links in initial HTML.
- **Same-Host Scope (with `www.` Canonical Support)**: Internal links must match the effective root host (`scheme + netloc`). If the seed URL redirects from apex to `www.` (or vice versa), the crawler updates the effective root host to avoid misclassifying internal links as external.
- **Stateless Execution**: Audits run synchronously per API request and export JSON/CSV directly, without requiring a database.

## 2. Resolving Assignment Ambiguities
- **Title/Meta Scoring**: Rather than binary 0/100 per page, each page earns 50 pts for a passing `<title>` (30–60 chars) and 50 pts for a passing `<meta name="description">` (70–160 chars), with 25 pts partial credit for tags that exist outside the ideal range and 0 pts for missing tags.
- **Unvisited Internal Links**: Internal links found on crawled pages that were not fetched as HTML pages (e.g., at `max_depth` or non-HTML assets) receive a cached `HEAD` (fallback `GET`) status check (capped at 50 extra checks) so broken links are caught without exceeding `max_pages`.
- **Empty `alt=""` Images**: Explicit `alt=""` with `role="presentation"` or `aria-hidden="true"` receives full credit (100 pts); unannotated `alt=""` receives 75 pts and an informational note rather than being flagged as a hard error.
- **Timeouts vs. Broken Links**: Links that time out or fail DNS/network checks are isolated into `inaccessible_links` and are never reported as HTTP 404/500.

## 3. Why the Three Optional SEO Metrics Were Selected
1. **Heading Structure (H1–H6)**: Directly impacts content scannability, screen-reader accessibility, and topical hierarchy for search engines.
2. **Image Optimization (ALT Text)**: Product websites rely heavily on imagery; ALT text improves accessibility compliance and image search visibility.
3. **AI Search Readiness / Structured Data (JSON-LD)**: Schema.org entities (`Organization`, `Product`, `WebSite`, `BreadcrumbList`, `Article`) give search engines and AI systems unambiguous machine-readable context.

## 4. Why the Scoring Weights Were Selected
- **Title & Meta (30%)** and **Broken Internal Links (25%)** carry 55% combined weight because they are mandatory assignment metrics with the most direct impact on SERP click-through rate and crawlability.
- **Heading Structure (15%)**, **Image Optimization (15%)**, and **AI Search Readiness (15%)** share the remaining 45% equally so structural accessibility and machine readability meaningfully influence the overall score without overshadowing core fundamentals.

## 5. Handling Unavailable Metrics
- Unavailable metrics (e.g., Image Optimization when 0 `<img>` tags exist, or Broken Links when all destinations time out) return `score = None` and `status = "unavailable"`.
- They are **never** silently awarded 100. Instead, `scoring.py` excludes unavailable metrics and proportionally re-normalizes the weights of evaluated metrics (`effective_weight = base_weight / sum_of_available_weights`), transparently disclosing this in `formula_explanation`.

## 6. Three Decisions to Revisit With More Time
1. **Headless Browser Fallback**: Add optional Playwright rendering for JavaScript-heavy single-page applications (SPAs).
2. **Asynchronous Job Queue**: Move long crawls to background tasks (e.g., Celery/Redis or FastAPI background jobs with polling) to support >100 pages cleanly.
3. **Image Payload & Core Web Vitals Checks**: Measure image file sizes, broken `<img>` `src` URLs, and response latency headers alongside ALT text.
