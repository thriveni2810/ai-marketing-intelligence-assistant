# Engineering & Product Decisions (`DECISIONS.md`)

## 1. Why an External Gemini API Was Not Made Mandatory
- Requiring a paid or personal `GEMINI_API_KEY` creates a hard setup barrier and causes failures when keys are unavailable, expired, or rate-limited.
- Making the system run completely locally (except for crawling the target website) ensures reliable evaluation in offline demos, automated CI tests, and beginner environments.

## 2. Why a Python Recommendation Engine Was Selected
- `PythonRuleBasedRecommendationEngine` (`app/ai/recommendations.py`) directly inspects the structured metrics produced by `app/seo/` and outputs deterministic, repeatable recommendations.
- Keeping it behind an abstract `BaseRecommendationEngine` interface preserves modularity so an optional LLM provider can be plugged in later without changing API routes or UI code.

## 3. Why Rule-Based Recommendations Are Appropriate for This Assignment
- Every SEO defect checked by the application (missing titles, out-of-range meta descriptions, 4xx/5xx internal links, missing/multiple H1s, missing image ALT text, invalid JSON-LD) maps cleanly to clear, actionable marketing fixes backed by exact crawler evidence.
- Rule-based logic eliminates hallucinated issues, guarantees zero invented scores, and ensures clean audits return `[]`.

## 4. Why the Five SEO Metrics Were Selected
- **Title Tag & Meta Description** and **Broken Internal Links** are mandatory assignment metrics with immediate impact on search snippets and crawlability.
- **Heading Structure (`H1–H6`)**, **Image Optimization (`ALT` text)**, and **AI Search Readiness (`JSON-LD` / `Schema.org`)** were chosen because they directly affect accessibility, visual search, and machine-readable product context.

## 5. Why the Scoring Weights Were Chosen
- **Title & Meta (30%)** and **Broken Internal Links (25%)** carry 55% of the total score because they are mandatory fundamentals with the highest user and crawler impact.
- **Heading Structure (15%)**, **Image Optimization (15%)**, and **AI Search Readiness (15%)** share the remaining 45% equally.

## 6. How Unavailable or Unverified Metrics Are Handled
- Unavailable metrics (e.g., Image Optimization when 0 `<img>` tags exist, or Broken Links if all internal destinations time out) return `score = None` (`unavailable`) instead of a silent `100`.
- `scoring.py` excludes unavailable metrics and proportionally re-normalizes the weights of evaluated metrics (`effective_weight = weight / sum_of_available_weights`), disclosing the adjustment in `formula_explanation`.
- Timed-out internal links are reported separately under `inaccessible_links` and are never misclassified as confirmed HTTP 404/500 errors.

## 7. Three Technical Decisions to Improve With More Time
1. **Headless Browser Rendering**: Add an optional Playwright fallback for JavaScript-rendered SPAs.
2. **Asynchronous Background Audits**: Queue large crawls asynchronously with progress updates instead of a single synchronous HTTP request.
3. **Expanded Asset & Speed Checks**: Inspect broken `<img>` `src` URLs, image payload sizes, XML sitemaps, and Core Web Vitals indicators.
