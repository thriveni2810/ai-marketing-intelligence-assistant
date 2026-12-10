# Demonstration Script (`DEMO_SCRIPT.md`)

**Target Duration**: 3–4 minutes  
**Note**: This is a prepared demonstration plan and narration guide for you to record your screen walkthrough.

---

## Suggested Recording Sequence

1. **0:00–0:35 — Project Introduction & Architecture**
   - *Screen*: Show project folder in IDE/terminal and Swagger UI (`http://127.0.0.1:8000/docs`).
   - *Narration*: "Hi, I'm demonstrating the **AI Marketing Intelligence Assistant**, a full-stack SEO auditing tool built with Python, FastAPI, Streamlit, and Plotly. It runs completely locally without any paid external AI API keys—the backend crawls websites safely, evaluates five SEO metrics, computes a 0–100 score, and generates prioritized recommendations via a modular Python rule engine."

2. **0:35–1:15 — Entering a Website URL & Running the Crawl**
   - *Screen*: Switch to the Streamlit dashboard (`http://localhost:8501`). Enter a live product URL (e.g., `https://streamlit.io`), point out the sidebar crawl controls (`Max Pages`, `Max Depth`, `Request Delay`), and click **Run SEO Audit**.
   - *Narration*: "When I click Run SEO Audit, Streamlit sends a `POST /api/audit` request to FastAPI. The crawler validates the URL against SSRF rules, checks `robots.txt`, normalizes URLs to avoid duplicates, and performs a breadth-first crawl."

3. **1:15–2:00 — Overall SEO Score & Five Metric Cards**
   - *Screen*: Highlight the Plotly circular gauge, score interpretation, pages crawled, audit timestamp, and the 5 metric cards.
   - *Narration*: "Here is the overall SEO score calculated deterministically in Python using fixed weights: Title & Meta 30%, Broken Internal Links 25%, Heading Structure 15%, Image Optimization 15%, and AI Search Readiness 15%."

4. **2:00–2:50 — Detailed Audit Results & Metric Explanations**
   - *Screen*: Expand detail sections (*Title Tag and Meta Description Details*, *Broken Internal Links Details*, *Heading Structure Details*, *AI Search Readiness*) and show *Metric Explanations*.
   - *Narration*: "Marketing managers can inspect page-level title lengths, meta descriptions, any confirmed 4xx/5xx internal links, heading hierarchy issues, image ALT findings, and detected Schema.org JSON-LD types."

5. **2:50–3:25 — AI-Assisted SEO Recommendations & Exports**
   - *Screen*: Scroll to *AI-Assisted SEO Recommendations* (noting the *"Powered by the built-in Python recommendation engine. No external API key required."* banner and High/Medium/Low groups) and click **Download JSON Report** / **Download CSV Summary**.
   - *Narration*: "Below, the built-in Python recommendation engine groups real findings by High, Medium, and Low priority with exact crawler evidence, business impact, and recommended solutions—never inventing issues when none exist. Teams can export the full report as JSON or CSV."

6. **3:25–3:50 — Backend API Verification & Conclusion**
   - *Screen*: Show `/health` and `/api/audit` in Swagger UI (`http://127.0.0.1:8000/docs`) and terminal running `pytest -v`.
   - *Narration*: "The API exposes `/health` and `/api/audit` with Pydantic validation and structured error responses, and all 24 automated tests pass offline using mocked HTTP and DNS fixtures. Thank you for watching."
