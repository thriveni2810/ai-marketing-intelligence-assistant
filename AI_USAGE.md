# AI Usage & Development Log

## 1. AI Tools Used

- **Gemini CLI:** Used during project development for code generation, implementation support, debugging, and improving functionality.
- **Claude:** Used to review the implementation, verify code quality, and identify possible issues.
- **ChatGPT:** Used for troubleshooting, resolving technical issues, improving documentation, and understanding project implementation.

## 2. AI Mistakes and Verification

AI-generated suggestions were reviewed and tested rather than accepted blindly.

- **Case 1 – Incorrect application path:** An AI assistant suggested an incorrect path for the Streamlit dashboard. I checked the project directory and identified the correct entry point as `frontend/dashboard.py`.
- **Case 2 – Incorrect Git command:** An AI assistant suggested an incorrect file path for deleting the demo script. After checking `git status`, I identified the actual filename as `DEMO_SCRIPT.md` and corrected the command.

## 3. Work Checked Independently

I independently ran the application, performed a live website SEO audit, reviewed the generated scores and recommendations, and executed the automated test suite. All 24 tests passed.

## 4. Improvements With One More Day

- Add more test cases for different website structures.
- Improve support for JavaScript-rendered websites using Playwright.
- Improve dashboard usability and audit progress tracking.

## Conclusion

Gemini CLI supported development, while Claude helped with verification. I validated the implementation through application execution, live auditing, and automated testing.