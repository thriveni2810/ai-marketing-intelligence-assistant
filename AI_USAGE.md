# AI Usage & Validation Log (`AI_USAGE.md`)

> **Note for Student/Owner Review**: Items marked **[Confirm Personally]** reflect your personal verification during final assignment review.

## 1. AI Tools Used and Purpose
- **AI Coding Assistant (Antigravity)**: Used during development to scaffold the modular FastAPI + Streamlit architecture, implement the crawler, write the five SEO metric analyzers, refactor the recommendation engine to run purely in Python with no external API key, and build the automated test suite.
- **Application Runtime Architecture**: At runtime, the **AI Marketing Intelligence Assistant** does **not** call Gemini or any external LLM API; recommendations are generated locally by `PythonRuleBasedRecommendationEngine` (`app/ai/recommendations.py`).

## 2. Specific AI Issues / Bugs Caught and Fixed
1. **Mocking `from google.genai import types` in an Earlier Test Revision (`tests/test_ai.py`)**:
   - *Problem*: Before switching to a 100% key-free Python recommendation engine, AI-generated tests mocked `sys.modules["google.genai"]` without setting `.types` on the fake module object.
   - *How Noticed*: Running `pytest` immediately failed 2 tests in `test_ai.py` with `cannot import name 'types'`.
   - *How Fixed*: Fixed the mock structure to pass tests, and later removed the external `google-genai` dependency completely when converting the project to run offline without any API key.
2. **HTML Character Encoding Fallback in `app/crawler/crawler.py`**:
   - *Problem*: Initial crawler implementation read `response.text` directly without checking whether `requests` defaulted to `ISO-8859-1` on responses omitting `charset=` in `Content-Type`.
   - *How Noticed*: Caught during live testing against `https://streamlit.io` while inspecting non-ASCII characters (such as `•`).
   - *How Fixed*: Added an explicit fallback in `app/crawler/crawler.py` to use `response.apparent_encoding` (or `"utf-8"`) when `charset=` is absent and `response.encoding` defaults to `iso-8859-1`/`latin-1`.

## 3. Component Independently Checked Without AI Reliance
- **Weighted SEO Scoring & Rule Engine Verification (`app/seo/scoring.py`, `app/ai/recommendations.py`)**: Independently verified by hand-calculating the `https://streamlit.io` score (`97.5×0.30 + 100×0.25 + 81×0.15 + 100×0.15 + 80×0.15 = 93.40`) and checking that clean audits produce zero fabricated recommendations (`[]`).
- **[Confirm Personally]**: Review `app/seo/scoring.py`, `app/ai/recommendations.py`, and `app/crawler/url_utils.py` line-by-line before your technical interview.

## 4. What Would Be Improved With One Additional Day
1. **Playwright / JS-Rendered Fallback**: Support modern client-side rendered product sites whose `<title>` or JSON-LD tags are injected via JavaScript.
2. **Optional Local/Pluggable LLM Adapter**: Add a pluggable `BaseRecommendationEngine` subclass for local open-weights models (e.g., Ollama) while keeping zero-key Python rules as default.
3. **Browser Screenshot Pack**: Capture screenshots of the live Streamlit dashboard for the final presentation.
