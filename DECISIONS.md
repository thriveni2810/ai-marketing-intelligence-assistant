# Technical Design Decisions

## 1. Why an External Gemini API Was Not Made Mandatory

- Requiring a paid or personal `GEMINI_API_KEY` creates a setup barrier and may cause failures when keys are unavailable, expired, or rate-limited.
- Running the system locally, except for crawling the target website, ensures reliable evaluation in offline demonstrations, automated CI tests, and beginner environments.

## 2. Why a Python Recommendation Engine Was Selected

- `PythonRuleBasedRecommendationEngine` (`app/ai/recommendations.py`) directly analyzes structured metrics produced by `app/seo/` and generates deterministic, repeatable recommendations.
- Keeping it behind a `BaseRecommendationEngine` interface preserves modularity, allowing an optional LLM provider to be integrated later without changing API routes or UI code.

## 3. Why Rule-Based Recommendations Are Appropriate

- Each SEO issue detected by the application, such as missing titles, invalid meta descriptions, broken internal links, heading problems, missing image ALT text, and invalid JSON-LD, can be mapped to actionable recommendations supported by audit evidence.
- Rule-based logic avoids fabricated findings and makes recommendations predictable and explainable.
- Clean audits return an empty recommendation list (`[]`) when no actionable issues are detected.

## 4. Why the Five SEO Metrics Were Selected

- **Title Tag and Meta Description:** Important for search-result presentation.
- **Broken Internal Links:** Important for website navigation and crawlability.
- **Heading Structure (H1–H6):** Helps organize page content and improve accessibility.
- **Image Optimization (ALT Text):** Supports accessibility and image understanding.
- **AI Search Readiness (JSON-LD / Schema.org):** Helps search engines and other systems understand structured website information.

## 5. Why the Scoring Weights Were Chosen

- **Title and Meta (30%)** and **Broken Internal Links (25%)** receive 55% of the total weight because they represent important SEO fundamentals.
- **Heading Structure (15%)**, **Image Optimization (15%)**, and **AI Search Readiness (15%)** share the remaining 45%.

## 6. How Unavailable or Unverified Metrics Are Handled

- Unavailable metrics return `score = None` rather than automatically receiving a perfect score of 100.
- The scoring module excludes unavailable metrics and proportionally redistributes the weights among the available metrics.
- The adjusted weighting is disclosed through `formula_explanation`.
- Timed-out internal links are reported separately under `inaccessible_links` and are not incorrectly classified as confirmed HTTP 404 or 500 errors.

## 7. Three Technical Decisions to Improve With More Time

1. **Headless Browser Rendering:** Add an optional Playwright integration for JavaScript-rendered single-page applications.
2. **Asynchronous Background Audits:** Support background crawl jobs with progress updates instead of relying only on a synchronous HTTP request.
3. **Expanded Asset and Speed Checks:** Inspect broken image source URLs, image sizes, XML sitemaps, and Core Web Vitals indicators.