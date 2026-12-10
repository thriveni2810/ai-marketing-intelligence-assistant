# AI Usage & Development Log

### 1. AI Tools Used During Development
An AI coding assistant was used to support project planning, modular folder structure design, FastAPI route development, web crawler utilities, SEO analyzers, Streamlit UI components, automated testing, debugging, and documentation.

### 2. AI Assistance Across Development Phases
- **Planning:** Designed modular components for crawling, SEO analysis, recommendations, schemas, services, and frontend.
- **Code Generation:** Assisted with URL validation, SSRF protection, BeautifulSoup parsing, Pydantic schemas, and Plotly visualizations.
- **Debugging:** Helped resolve test mocking issues, character encoding problems, and improvements to the local recommendation engine.
- **Documentation:** Assisted in preparing README, design decisions, limitations, test results, and demo documentation.

### 3. Runtime Architecture
- No Gemini API key, external LLM, or paid AI subscription is required.
- SEO findings and the overall score (0–100) are calculated using Python-based analysis.
- Recommendations are generated locally using `PythonRuleBasedRecommendationEngine` in `app/ai/recommendations.py`.
- No external AI API calls are required during runtime.

### 4. AI Mistakes and Issues Identified
- **Incomplete Google GenAI Mock:** An earlier test setup missed the `google.genai.types` module, causing an import error. The mock was corrected, and the external dependency was removed after switching to the local recommendation engine.
- **Character Encoding:** Missing or unusual charset headers could affect HTML extraction. Encoding fallback handling was added to improve crawler reliability.

### 5. Independently Checked Component
**SEO Scoring and Recommendation Validation**
- Independently checked the weighted SEO score calculation.
- Verified that individual SEO metrics contribute correctly to the overall score.
- Confirmed that clean audit results return an empty recommendation list (`[]`).
- Checked that recommendations are generated only when relevant SEO issues are detected.

### 6. Testing and Validation
- Executed `pytest -v` successfully.
- All **24 automated tests passed**.
- Tested API endpoints, URL validation, crawler security, SEO analysis, scoring calculations, and recommendation generation.

### 7. Future Enhancements
1. Add Playwright support for JavaScript-rendered websites.
2. Introduce a pluggable recommendation engine supporting local or cloud-based LLMs.
3. Implement SQLite storage for historical SEO audits and performance comparisons.