# Design Decisions

## 1. Recommendation Engine: Rule-Based Instead of LLM

The project brief suggests using an LLM to convert SEO audit findings into actionable recommendations. I chose a deterministic Python rule-based recommendation engine (`app/ai/recommendations.py`) instead.

**Reasons:**
- No external AI API key or paid subscription is required.
- Recommendations are based on actual audit findings, reducing unsupported suggestions.
- Outputs are consistent and easy to test.
- The `BaseRecommendationEngine` abstraction allows an LLM-based engine to be added in the future.

**Trade-off:** The rule-based engine cannot generate customized marketing content or understand brand tone like an LLM, but it provides reliable, evidence-based recommendations. All metric values and the overall score come from the crawler, not from any model.

## 2. Key Assumptions

- The crawler uses Requests and BeautifulSoup, so JavaScript-rendered content is not captured.
- The crawler is designed to respect `robots.txt` and block private or loopback addresses for SSRF protection.
- Crawling is limited to 30 pages and depth 3 by default. The streamlit.io audit used 10 pages and depth 2.
- Timeouts are reported separately as inaccessible links; only HTTP 4xx/5xx responses are treated as broken links.

## 3. Unclear or Missing in the Brief, and How I Resolved It

- **Scoring formula:** Not defined, so I selected the weights explained in Section 4.
- **LLM step:** Treated as a recommendation approach rather than a dependency for calculating SEO metrics, as explained in Section 1.
- **Internal link:** Not explicitly defined, so I treated links belonging to the same website as the audited URL as internal.

## 4. Metric Selection and Scoring

The five SEO metrics are:

1. Title and Meta Description – 30%
2. Broken Internal Links – 25%
3. Heading Structure – 15%
4. Image ALT Text Optimization – 15%
5. AI Search Readiness (JSON-LD / Schema.org) – 15%

The two mandatory metrics carry the most weight. If a metric cannot be evaluated, its weight is excluded and the remaining weights are proportionally rescaled.

I selected the three additional metrics because heading structure improves content organization, ALT text supports accessibility, and structured data helps search engines and other automated systems interpret webpage content.

## 5. Three Choices I Would Most Revisit

1. **Rule engine instead of an LLM:** Add an optional LLM engine for customized content and copy suggestions.
2. **Static HTML crawling only:** Integrate Playwright to support JavaScript-heavy websites.
3. **Synchronous audits:** Move to background jobs with progress updates for long-running crawls.