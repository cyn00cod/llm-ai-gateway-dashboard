#!/usr/bin/env python3
"""
SWE30009 Software Testing and Reliability - Project
Data-driven Selenium test suite for the LLM Gateway web application.

The script:
  a) reads all test cases from test_cases.csv (CSV-driven, no hardcoded data)
  b) launches a Chrome browser instance
  c) navigates to the web application page on localhost
  d) feeds each test case into the web application and clicks "Calculate Bill"
  e) compares the actual total bill against the expected total from the CSV
  f) displays the pass/fail status of the current test case in the console
  g) repeats until every test case has been executed, then prints a summary

Each test case also produces a screenshot of the web application named
TCxx_PASS.png / TCxx_FAIL.png / TCxx_CRASH.png so that every result can be
traced back to its test case. Results are additionally written to
test_report.json, which is consumed by the automated HTML report generator
(Extension Task 3).
"""

import csv
import json
import os
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# ---------------------------------------------------------------------------
# Configuration (can be overridden through environment variables, which the
# GitHub Actions workflows use to run the same script unchanged in CI)
# ---------------------------------------------------------------------------
APP_URL = os.environ.get("APP_URL", "http://localhost:8000/")   # web app base URL
CSV_FILE = os.environ.get("CSV_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_cases.csv"))
HEADLESS = os.environ.get("HEADLESS", "0") == "1"

# Local run: Chrome for Testing + chromedriver binaries
CHROME_BINARY = os.environ.get("CHROME_BINARY", "")   # e.g. chrome-win64/chrome.exe
CHROMEDRIVER = os.environ.get("CHROMEDRIVER", "")     # e.g. chromedriver-win64/chromedriver.exe


def build_driver():
    """Create a Chrome WebDriver instance using the tutorial configuration."""
    options = Options()
    if CHROME_BINARY:
        options.binary_location = CHROME_BINARY
    if HEADLESS:
        options.add_argument("--headless=new")
        options.add_argument("--window-size=1440,1000")
        options.add_argument("--hide-scrollbars")

    # Cleaner, more robust browser behaviour
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-popup-blocking")
    options.add_argument("--disable-notifications")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--no-first-run")

    service = Service(CHROMEDRIVER) if CHROMEDRIVER else Service()
    driver = webdriver.Chrome(service=service, options=options)
    driver.set_window_size(1440, 1000)
    return driver


def run_test_case(driver, case, usage_cols, index):
    """Execute one CSV test case against the web application. Returns a result dict."""
    tc_id = case["test_case"]
    result = {"test_case": tc_id, "expected": case["expected_total_usd"],
              "actual": "", "status": "", "duration_sec": 0.0, "error": ""}
    start = time.perf_counter()
    print("\n" + "=" * 62)
    print(f" RUNNING TEST CASE #{index}: {tc_id}")
    print("=" * 62)

    try:
        # Navigate to the dashboard and wait until the model grid is ready
        driver.get(APP_URL)
        WebDriverWait(driver, 10).until(
            EC.visibility_of_element_located((By.ID, "calculateBtn")))

        # Feed the usage values into the eight model input fields
        for i in range(8):
            field = driver.find_element(By.ID, f"usage{i}")
            field.clear()
            value = case[usage_cols[i]].strip()
            if value != "":
                field.send_keys(value)
            time.sleep(0.15)

        # Tick the Batch API checkbox of every model that has usage, when the
        # CSV row requests the 50% batch discount (one checkbox per model row)
        if case["batch_api"].strip() == "1":
            for i in range(8):
                value = case[usage_cols[i]].strip()
                if value not in ("", "0"):
                    checkbox = driver.find_element(By.ID, f"batch{i}")
                    if not checkbox.is_selected():
                        checkbox.click()
            time.sleep(0.2)

        # Click "Calculate Bill" and wait for the summary to appear
        driver.find_element(By.ID, "calculateBtn").click()
        WebDriverWait(driver, 10).until(
            EC.visibility_of_element_located((By.ID, "totalVal")))

        # Compare the actual total bill against the expected total
        actual = driver.find_element(By.ID, "totalVal").text.strip().replace("$", "")
        expected = case["expected_total_usd"].strip()
        result["actual"] = actual
        print(f" Expected total : {expected}")
        print(f" Actual total   : {actual}")

        if actual == expected:
            result["status"] = "PASS"
            print(f" RESULT: PASS - {tc_id} bill matches the expected value")
        else:
            result["status"] = "FAIL"
            print(f" RESULT: FAIL - {tc_id} expected {expected} but got {actual}")

    except Exception as err:  # robust error handling: a crash must not stop the suite
        result["status"] = "CRASH"
        result["error"] = str(err).split("\n")[0][:160]
        print(f" RESULT: CRASH - {tc_id} raised: {result['error']}")

    result["duration_sec"] = round(time.perf_counter() - start, 2)

    # Screenshot of the final bill, traceable to the test case ID
    shot = os.path.join(OUT_DIR, f"{tc_id}_{result['status']}.png")
    try:
        driver.execute_script(
            "document.getElementById('summaryPanel').scrollIntoView({block:'start'});")
        time.sleep(0.4)
        driver.save_screenshot(shot)
        result["screenshot"] = os.path.basename(shot)
        print(f" Screenshot saved: {result['screenshot']}")
    except Exception:
        result["screenshot"] = ""

    return result


def main():
    # Load every test case from the CSV file
    with open(CSV_FILE, newline="", encoding="utf-8") as f:
        cases = list(csv.DictReader(f))

    # Resolve the eight usage columns (e.g. u1_gpt51 ... u8_llama4) in model order
    usage_cols = sorted([c for c in cases[0].keys() if c[:1] == "u" and c[1].isdigit()],
                        key=lambda c: int(c[1:c.index("_")]))
    print(f"Loaded {len(cases)} test cases from {os.path.basename(CSV_FILE)}")
    print(f"Target web application: {APP_URL}")

    driver = build_driver()
    results = []
    try:
        for i, case in enumerate(cases, start=1):
            results.append(run_test_case(driver, case, usage_cols, i))
    finally:
        driver.quit()

    # ------------------------------------------------------------------
    # Final summary of the whole run
    # ------------------------------------------------------------------
    passed = sum(r["status"] == "PASS" for r in results)
    failed = sum(r["status"] == "FAIL" for r in results)
    crashed = sum(r["status"] == "CRASH" for r in results)

    print("\n" + "=" * 62)
    print(" TEST SUITE SUMMARY")
    print("=" * 62)
    print(f" {'Test Case':<10}{'Expected':>12}{'Actual':>12}{'Time (s)':>10}   Status")
    print(" " + "-" * 58)
    for r in results:
        print(f" {r['test_case']:<10}{r['expected']:>12}{r['actual']:>12}{r['duration_sec']:>10}   {r['status']}")
    print(" " + "-" * 58)
    print(f" Total: {len(results)} | PASS: {passed} | FAIL: {failed} | CRASH: {crashed}")
    print(f" Pass rate: {passed}/{len(results)}")

    # Structured results for the automated HTML report (Extension Task 3)
    report = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
              "app_url": APP_URL,
              "results": results,
              "total": len(results), "passed": passed,
              "failed": failed, "crashed": crashed}
    with open(os.path.join(OUT_DIR, "test_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f" JSON results written to {OUT_DIR}/test_report.json")

    return 0 if failed == 0 and crashed == 0 else 1


if __name__ == "__main__":
    OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screenshots")
    os.makedirs(OUT_DIR, exist_ok=True)
    raise SystemExit(main())
