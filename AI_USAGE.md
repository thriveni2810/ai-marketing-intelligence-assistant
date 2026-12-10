# AI Usage & Validation Log (`AI_USAGE.md`)

> **Note for Student/Owner Review**: Items marked **[Confirm Personally]** reflect your personal confirmation during final assignment review (such as adding your own Gemini API key and recording the demo video).

## 1. AI Tools Used and Purpose
- **AI Coding Assistant (Antigravity / Gemini)**: Used to scaffold the modular FastAPI + Streamlit architecture, implement the crawler, write the five SEO metric analyzers, build the unit/API test suite, and draft documentation.
- **Google Gemini API (`google-genai`)**: Integrated into `app/ai/recommendations.py` strictly as an interpretation layer to turn verified Python audit JSON into prioritized marketing recommendations (never to compute SEO scores).

## 2. Specific AI Issues / Bugs Caught and Fixed
1. **Mocking `from google.genai import types` in `tests/test_ai.py`**:
   - *Problem*: Initial AI-generated tests mocked `sys.modules["google.genai"]` and `sys.modules["google.genai.types"]` using `SimpleNamespace`, but forgot to attach `.types` as an attribute on the `fake_genai` module object.
   - *How Noticed*: Running `pytest` immediately failed 2 of 3 tests in `test_ai.py` with `cannot import name 'types' from '<unknown module name>'`, causing silent fallback instead of testing the Gemini success and exception paths.
   - *How Fixed*: Updated `tests/test_ai.py` to set `fake_genai = SimpleNamespace(Client=..., types=fake_types)`, after which both tests verified the real `gemini` and exception-fallback branches.
2. **HTML Character Encoding Fallback in `app/crawler/crawler.py`**:
   - *Problem*: Initial crawler implementation read `response.text` directly without checking whether `requests` defaulted to `ISO-8859-1` on responses omitting `charset=` in `Content-Type`.
   - *How Noticed*: During live execution against `https://streamlit.io` and inspection of the JSON output, we noticed potential encoding sensitivity when `Content-Type` omits `charset` and PowerShell/HTTP clients handle non-ASCII characters (like `•`).
   - *How Fixed*: Added an explicit check in `app/crawler/crawler.py` to fall back to `response.apparent_encoding` (or `"utf-8"`) when `charset=` is absent and `response.encoding` defaults to `iso-8859-1`/`latin-1`, and re-ran both `pytest` and the live audit.

## 3. Component Independently Checked Without AI Reliance
- **Weighted SEO Scoring & Audit Math Verification (`app/seo/scoring.py`)**: Independently verified by hand-calculating expected scores for `sample_data/sample.html`, `tests/test_scoring.py`, and the live `https://streamlit.io` run (`97.5×0.30 + 100×0.25 + 81×0.15 + 100×0.15 + 80×0.15 = 93.40`) to confirm Python arithmetic matched the reported overall score exactly.
- **[Confirm Personally]**: Review `app/seo/scoring.py` and `app/crawler/url_utils.py` line-by-line before your technical interview so you can explain every rule without notes.

## 4. What Would Be Improved With One Additional Day
1. **Live Gemini Key Validation**: Run the audit end-to-end with a personal `GEMINI_API_KEY` in `.env` and log sample Gemini-phrased recommendations alongside the deterministic fallback.
2. **Playwright / JS-Rendered Fallback**: Support modern client-side rendered product sites whose `<title>` or JSON-LD tags are injected dynamically via JavaScript.
3. **Interactive Visual Inspection in Browser**: Capture screenshots from the live Streamlit dashboard for inclusion in the final project presentation.
