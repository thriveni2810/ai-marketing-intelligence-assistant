# Project Limitations & Future Improvements (`LIMITATIONS.md`)

## Current Limitations

1. **No External LLM Used**: The current implementation does not call Google Gemini or any external generative LLM API.
2. **Predefined Python Rules for Recommendations**: Recommendations in `app/ai/recommendations.py` are generated dynamically from real audit findings using deterministic Python rules rather than open-ended natural-language reasoning.
3. **Limited Contextual Nuance**: Rule-based recommendations cannot rewrite marketing copy or analyze brand tone the way a generative LLM could.
4. **Network & Website Access Constraints**: Live crawling depends on internet connectivity and target site policies (`robots.txt`, rate limiting, firewalls, or bot-blocking responses).
5. **Static HTML Crawling Only**: The crawler uses `requests` and `BeautifulSoup4` on initial HTTP HTML responses; content injected purely via client-side JavaScript (SPAs without server-side rendering) may not be captured.
6. **Crawl Budget Bounds**: Results reflect only the pages successfully fetched within configured limits (`max_pages=30`, `max_depth=3`, `timeout=10s`, and up to 50 extra unvisited internal link checks).
7. **Structured Data Is Not a Rich-Result Guarantee**: Detecting valid Schema.org JSON-LD confirms syntactic validity and `@type` presence, but does **not** guarantee Google rich results or placement in AI search overviews.
8. **Indicative Audit Score Only**: The `0–100` score is a transparent technical SEO health indicator calculated by this tool—it is not an official Google search ranking score or traffic guarantee.

---

## Possible Future Improvements

1. **Optional Gemini / LLM Integration**: Implement a secondary `BaseRecommendationEngine` subclass that optionally enriches rule-based findings with natural-language copywriting suggestions when a user supplies an API key.
2. **JavaScript-Rendered Page Crawling**: Add optional Playwright/Chromium rendering for client-side React, Vue, or Angular websites.
3. **More Advanced SEO Checks**: Add XML `sitemap.xml` discovery, canonical consistency audits, broken `<img>` URL checks, image byte-size/format analysis, and response latency metrics.
4. **Improved Reporting & Historical Comparisons**: Persist past audits in SQLite to track SEO score trends over time and export visual PDF executive summaries.
