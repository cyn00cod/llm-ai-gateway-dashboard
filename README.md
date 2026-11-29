# LLM Gateway - SWE30009 Software Testing & Reliability Project

A web-based dashboard for calculating LLM model usage costs across eight AI models. The application supports usage-based billing, a 50% Batch API discount, and 6% Sales and Service Tax (SST).

This project also includes data-driven Selenium functional testing using CSV test cases, with cross-platform automation through GitHub Actions and automated HTML test reporting.

[![Selenium Tests (Ubuntu)](https://github.com/cyn00cod/llm-ai-gateway-dashboard/actions/workflows/test-ubuntu.yml/badge.svg)](https://github.com/cyn00cod/llm-ai-gateway-dashboard/actions/workflows/test-ubuntu.yml)

[![Selenium Tests (Windows)](https://github.com/cyn00cod/llm-ai-gateway-dashboard/actions/workflows/test-windows.yml/badge.svg)](https://github.com/cyn00cod/llm-ai-gateway-dashboard/actions/workflows/test-windows.yml)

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
