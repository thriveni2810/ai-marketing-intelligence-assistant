# AI Usage & Development Log (`AI_USAGE.md`)

> **Owner Note**: Items marked **[Confirm Personally]** should be reviewed and verified by the student before final submission.

## 1. AI Tools Used During Development
- **AI Coding Assistant (Antigravity)**: Used as a development copilot to plan the modular folder structure, generate initial boilerplate for FastAPI routes, crawler utilities, five SEO analyzers, Streamlit UI components, automated `pytest` suites, and documentation drafts.

## 2. How AI Assisted Across Phases
- **Planning**: Helped map assignment specifications into separated `crawler/`, `seo/`, `ai/`, `schemas/`, `services/`, and `frontend/` packages.
- **Code Generation**: Accelerated implementation of URL normalization, SSRF IP checks, BeautifulSoup HTML parsers, Pydantic models, and Plotly gauge visualization.
- **Debugging & Refactoring**: Assisted with fixing test mocking bugs, UTF-8 decoding edge cases, and refactoring the recommendation layer into a zero-key Python rule engine.
- **Documentation**: Drafted structured `README.md`, `DECISIONS.md`, `LIMITATIONS.md`, `RESULTS.md`, and `DEMO_SCRIPT.md` files aligned with the codebase.

## 3. Runtime Architecture Clarification (No External LLM Required)
- The **final application does not require Gemini or any external LLM API** and makes zero external AI API calls at runtime.
- **All SEO findings and the 0–100 score are calculated strictly in Python** (`app/seo/`).
- **All recommendations are generated locally** by a deterministic **Python rule-based engine** (`PythonRuleBasedRecommendationEngine` in `app/ai/recommendations.py`).

## 4. Real AI Mistakes / Issues Caught and Corrected
1. **Incomplete `google.genai.types` Mock in Early `tests/test_ai.py`**:
   - *Issue*: During an earlier phase before external LLM calls were removed, AI-generated unit tests populated `sys.modules["google.genai"]` with a `SimpleNamespace` that omitted the `.types` attribute.
   - *How Identified*: Executing `pytest` immediately failed 2 tests with `cannot import name 'types'`.
   - *How Fixed*: Corrected the mock attribute structure, and subsequently removed the external `google-genai` dependency altogether when pivoting to a key-free Python engine.
2. **Missing Charset Fallback on HTTP Responses in `app/crawler/crawler.py`**:
   - *Issue*: The initial crawler read `response.text` directly without handling `requests`'s default `ISO-8859-1` fallback when servers omit `charset=` in `Content-Type`.
   - *How Identified*: Observed during live testing against `https://streamlit.io` when inspecting non-ASCII characters (e.g., `•`).
   - *How Fixed*: Added a fallback to `response.apparent_encoding` (or `"utf-8"`) before reading `response.text`, then re-ran `pytest` and the live audit.

## 5. Independently Verified Component
- **SEO Scoring Arithmetic & Clean-Audit Verification**: Independently hand-checked the weighted score math (`97.5×0.30 + 100×0.25 + 81×0.15 + 100×0.15 + 80×0.15 = 93.40`) on the `https://streamlit.io` audit and verified that clean audits (`sample_data/sample.html`) produce `0` fabricated recommendations (`[]`).
- **[Confirm Personally]**: Review `app/seo/scoring.py`, `app/ai/recommendations.py`, and `app/crawler/url_utils.py` independently so you can walk through every rule in an interview.

## 6. Improvements With One Additional Day
1. Add optional Playwright support for JavaScript-rendered single-page applications.
2. Add an optional pluggable `BaseRecommendationEngine` adapter for local or cloud LLMs when an API key is available.
3. Add historical audit comparison (SQLite storage) to track score trends over time.
