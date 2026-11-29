#!/usr/bin/env python3
"""
Extension Task 3 - Automated Test Report Generation.

Reads test_report.json (written by test_script.py after every run) and renders
a self-contained HTML test report with:
  - colour-coded summary cards (total / passed / failed / crashed + pass rate)
  - a detailed per-test-case table with expected vs actual values and reasons
  - an inline SVG bar chart of per-test-case execution times
  - pass/fail colour coding throughout

The GitHub Actions workflows upload this report with actions/upload-artifact.
"""

import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.environ.get("REPORT_JSON", os.path.join(HERE, "screenshots", "test_report.json"))
OUT_PATH = os.environ.get("REPORT_HTML", os.path.join(HERE, "report", "test-report.html"))


def bar_chart_svg(results, width=760, row_h=30):
    """Inline SVG bar chart of per-test-case durations (no external JS needed)."""
    rows = [(r["test_case"], r["duration_sec"], r["status"]) for r in results]
    label_w, value_w = 90, 70
    plot_w = width - label_w - value_w
    max_t = max([t for _, t, _ in rows] + [0.1])
    height = 46 + row_h * len(rows) + 10
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
             f'viewBox="0 0 {width} {height}" role="img" aria-label="Execution time per test case">']
    parts.append(f'<text x="{label_w}" y="24" font-size="13" fill="#475069" '
                 f'font-family="Segoe UI, Arial, sans-serif">Execution time per test case (seconds)</text>')
    y = 40
    for name, t, status in rows:
        color = "#16a34a" if status == "PASS" else "#dc2626"
        bw = max(2, round((t / max_t) * (plot_w - 10)))
        parts.append(f'<text x="{label_w - 10}" y="{y + 15}" font-size="12" text-anchor="end" '
                     f'fill="#1c2333" font-family="Consolas, monospace">{name}</text>')
        parts.append(f'<rect x="{label_w}" y="{y + 3}" width="{bw}" height="18" rx="4" fill="{color}"/>')
        parts.append(f'<text x="{label_w + bw + 8}" y="{y + 16}" font-size="12" fill="#475069" '
                     f'font-family="Consolas, monospace">{t:.2f}s</text>')
        y += row_h
    parts.append("</svg>")
    return "".join(parts)


def render(data):
    results = data["results"]
    total, passed = data["total"], data["passed"]
    failed, crashed = data["failed"], data["crashed"]
    rate = 100.0 * passed / total if total else 0.0
    status_color = "#16a34a" if rate == 100 else ("#d97706" if failed + crashed == 0 else "#dc2626")

    rows_html = []
    for r in results:
        color = {"PASS": "#16a34a", "FAIL": "#dc2626"}.get(r["status"], "#d97706")
        bg = {"PASS": "#f0fdf4", "FAIL": "#fef2f2"}.get(r["status"], "#fffbeb")
        reason = ""
        if r["status"] == "FAIL":
            reason = f"Expected {r['expected']} but the application showed {r['actual']}."
        elif r["status"] == "CRASH":
            reason = f"Unhandled exception while driving the page: {r['error']}"
        reason_cell = f'<td class="reason">{reason}</td>' if reason else '<td class="reason">-</td>'
        rows_html.append(
            f'<tr style="background:{bg}">'
            f'<td class="mono">{r["test_case"]}</td>'
            f'<td class="mono">{r["expected"]}</td>'
            f'<td class="mono">{r["actual"] or "-"}</td>'
            f'<td>{r["duration_sec"]:.2f}s</td>'
            f'<td><span class="chip" style="background:{color}">{r["status"]}</span></td>'
            f'{reason_cell}</tr>'
        )

    card = lambda label, value, color: (
        f'<div class="card"><div class="card-num" style="color:{color}">{value}</div>'
        f'<div class="card-label">{label}</div></div>')

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>LLM Gateway - Selenium Test Report</title>
<style>
  body {{ font-family: "Segoe UI", system-ui, Arial, sans-serif; background:#f3f5fb; color:#1c2333; margin:0; padding:32px; }}
  .wrap {{ max-width: 900px; margin: 0 auto; }}
  h1 {{ font-size: 24px; margin-bottom: 2px; }}
  .sub {{ color:#5b6478; font-size:14px; margin-bottom:22px; }}
  .banner {{ border-left:6px solid {status_color}; background:#fff; border-radius:10px; padding:16px 20px;
             box-shadow:0 6px 18px rgba(28,35,51,.08); margin-bottom:22px; }}
  .banner b {{ color:{status_color}; }}
  .cards {{ display:flex; gap:14px; flex-wrap:wrap; margin-bottom:22px; }}
  .card {{ background:#fff; border-radius:12px; padding:14px 22px; min-width:120px; box-shadow:0 6px 18px rgba(28,35,51,.08); }}
  .card-num {{ font-size:26px; font-weight:800; }}
  .card-label {{ font-size:12px; color:#5b6478; text-transform:uppercase; letter-spacing:.5px; }}
  section {{ background:#fff; border-radius:12px; padding:18px 22px; box-shadow:0 6px 18px rgba(28,35,51,.08); margin-bottom:22px; }}
  h2 {{ font-size:16px; margin-bottom:12px; }}
  table {{ width:100%; border-collapse:collapse; font-size:14px; }}
  th {{ text-align:left; background:#f1f4fb; color:#5b6478; text-transform:uppercase; font-size:11.5px;
        letter-spacing:.4px; padding:8px 10px; }}
  td {{ padding:9px 10px; border-bottom:1px solid #e3e7f2; }}
  td.mono {{ font-family:Consolas, monospace; }}
  td.reason {{ color:#5b6478; font-size:13px; }}
  .chip {{ color:#fff; font-size:11.5px; font-weight:700; border-radius:999px; padding:3px 10px; }}
  .chart {{ overflow-x:auto; }}
  footer {{ color:#5b6478; font-size:12px; text-align:center; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>LLM Gateway - Selenium Test Report</h1>
  <div class="sub">Generated automatically by generate_report.py - {data['generated_at']} - target: {data['app_url']}</div>

  <div class="banner">Overall result: <b>{"ALL {n} TESTS PASSED".format(n=total) if failed + crashed == 0 else "TESTS REQUIRE ATTENTION"}</b>
  - pass rate {rate:.0f}% ({passed}/{total}).</div>

  <div class="cards">
    {card("Total tests", total, "#1c2333")}
    {card("Passed", passed, "#16a34a")}
    {card("Failed", failed, "#dc2626")}
    {card("Crashed", crashed, "#d97706")}
  </div>

  <section class="chart">{bar_chart_svg(results)}</section>

  <section>
    <h2>Detailed results</h2>
    <table>
      <thead><tr><th>Test case</th><th>Expected (USD)</th><th>Actual (USD)</th><th>Time</th><th>Status</th><th>Failure reason</th></tr></thead>
      <tbody>{''.join(rows_html)}</tbody>
    </table>
  </section>

  <footer>Artifacts uploaded automatically by the GitHub Actions workflow (actions/upload-artifact).</footer>
</div>
</body>
</html>"""
    return html


def main():
    with open(JSON_PATH, encoding="utf-8") as f:
        data = json.load(f)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(render(data))
    print(f"HTML test report written to {OUT_PATH}")


if __name__ == "__main__":
    main()
