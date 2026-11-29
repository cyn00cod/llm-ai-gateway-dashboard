# LLM Gateway - SWE30009 Software Testing & Reliability Project

Data-driven Selenium test automation for the **LLM Gateway** - an LLM AI
Gateway Dashboard (8 models, 6% SST, batch API 50% discount) - extended into an
industry-style CI pipeline with cross-platform testing and automated HTML
reporting.

[![Selenium Tests (Ubuntu)](https://github.com/YOUR-GITHUB-USERNAME/YOUR-REPO-NAME/actions/workflows/test-ubuntu.yml/badge.svg)](https://github.com/YOUR-GITHUB-USERNAME/YOUR-REPO-NAME/actions/workflows/test-ubuntu.yml)
[![Selenium Tests (Windows)](https://github.com/YOUR-GITHUB-USERNAME/YOUR-REPO-NAME/actions/workflows/test-windows.yml/badge.svg)](https://github.com/YOUR-GITHUB-USERNAME/YOUR-REPO-NAME/actions/workflows/test-windows.yml)

> **Setup:** replace `YOUR-GITHUB-USERNAME` and `YOUR-REPO-NAME` above with your
> actual GitHub username and repository name so the status badges render.

## Repository structure

```
├── webapp/                  # LLM Gateway dashboard (HTML + CSS + JS)
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── tests/
│   ├── test_script.py       # CSV-driven Selenium test suite (Core Task 2)
│   ├── test_cases.csv       # 10 test cases + expected totals (Core Task 2)
│   ├── generate_report.py   # HTML test report generator (Extension Task 3)
│   ├── screenshots/         # per-test screenshots + test_report.json (created on run)
│   └── report/              # generated test-report.html (created on run)
├── .github/workflows/
│   ├── test-ubuntu.yml      # CI pipeline, ubuntu-latest (Extension Task 1)
│   └── test-windows.yml     # CI pipeline, windows-latest (Extension Task 2)
└── requirements.txt         # Python dependencies for the test suite
```

## Running locally

1. Serve the dashboard (any static server works, e.g. XAMPP or Python):

   ```
   python -m http.server 8000 --directory webapp
   ```

2. Install the test dependencies and run the suite:

   ```
   pip install -r requirements.txt
   cd tests
   python test_script.py
   ```

   Optional environment variables: `APP_URL` (default `http://localhost:8000/`),
   `HEADLESS=1`, `CHROME_BINARY`, `CHROMEDRIVER`, `CSV_FILE`.

3. Every test case writes `TCxx_PASS.png` / `TCxx_FAIL.png` to `tests/screenshots/`,
   and the run writes `test_report.json`. Render the HTML report with:

   ```
   python generate_report.py
   ```

## Running in CI (GitHub Actions)

Both workflows are **manual-trigger** (`workflow_dispatch`) with a **30-minute
timeout**. Open the *Actions* tab → choose *Selenium Tests (Ubuntu)* or
*Selenium Tests (Windows)* → *Run workflow*. Each run uploads the generated
HTML test report and screenshots as downloadable artifacts.
