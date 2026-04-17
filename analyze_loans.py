from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd


SOURCE_CSV = Path(r"C:\Users\amand\Downloads\Power BI project\loan.csv")
PROJECT_DIR = Path(r"C:\Users\amand\Documents\Codex\2026-04-17-files-mentioned-by-the-user-loan\loan_analysis_dashboard_project")
OUTPUT_DIR = PROJECT_DIR / "outputs"

USE_COLS = [
    "loan_amnt",
    "funded_amnt",
    "int_rate",
    "annual_inc",
    "dti",
    "grade",
    "sub_grade",
    "home_ownership",
    "verification_status",
    "issue_d",
    "loan_status",
    "purpose",
    "addr_state",
    "term",
    "installment",
    "total_pymnt",
]

BAD_STATUSES = {
    "Charged Off",
    "Default",
    "Late (31-120 days)",
    "Late (16-30 days)",
    "Does not meet the credit policy. Status:Charged Off",
}

STATUS_PRIORITY = {
    "Current": 0,
    "Fully Paid": 1,
    "Charged Off": 2,
    "Late (31-120 days)": 3,
    "Late (16-30 days)": 4,
    "In Grace Period": 5,
    "Default": 6,
}


def clean_text(series: pd.Series, default: str = "Unknown") -> pd.Series:
    text = series.astype("string").fillna(default).str.strip()
    return text.replace({"": default, "<NA>": default})


def add_group_metrics(store: dict[str, dict[str, float]], frame: pd.DataFrame, column: str) -> None:
    grouped = frame.groupby(column, dropna=False).agg(
        loan_count=("loan_amnt", "size"),
        funded_amount=("funded_amnt", "sum"),
        total_payment=("total_pymnt", "sum"),
        interest_sum=("int_rate", "sum"),
        interest_count=("int_rate", "count"),
        bad_loans=("is_bad_loan", "sum"),
        loan_amount_sum=("loan_amnt", "sum"),
    )
    for key, row in grouped.iterrows():
        bucket = store[str(key)]
        bucket["loan_count"] += float(row["loan_count"])
        bucket["funded_amount"] += float(row["funded_amount"])
        bucket["total_payment"] += float(row["total_payment"])
        bucket["interest_sum"] += float(row["interest_sum"])
        bucket["interest_count"] += float(row["interest_count"])
        bucket["bad_loans"] += float(row["bad_loans"])
        bucket["loan_amount_sum"] += float(row["loan_amount_sum"])


def store_to_frame(store: dict[str, dict[str, float]], dimension_name: str) -> pd.DataFrame:
    rows = []
    for label, metrics in store.items():
        loans = metrics["loan_count"]
        interest_count = metrics["interest_count"]
        rows.append(
            {
                dimension_name: label,
                "loan_count": int(loans),
                "funded_amount": round(metrics["funded_amount"], 2),
                "total_payment": round(metrics["total_payment"], 2),
                "avg_interest_rate": round(metrics["interest_sum"] / interest_count, 2) if interest_count else np.nan,
                "avg_loan_amount": round(metrics["loan_amount_sum"] / loans, 2) if loans else np.nan,
                "bad_loan_count": int(metrics["bad_loans"]),
                "bad_loan_rate_pct": round((metrics["bad_loans"] / loans) * 100, 2) if loans else np.nan,
            }
        )
    return pd.DataFrame(rows)


def top_records(frame: pd.DataFrame, sort_column: str, limit: int = 10) -> list[dict[str, object]]:
    return frame.sort_values(sort_column, ascending=False).head(limit).to_dict(orient="records")


def create_dashboard_html(metrics: dict[str, object], outputs: dict[str, pd.DataFrame]) -> None:
    payload = {
        "metrics": metrics,
        "status": outputs["status"].sort_values("funded_amount", ascending=False).to_dict(orient="records"),
        "grades": outputs["grade"].sort_values("grade").to_dict(orient="records"),
        "purposes": top_records(outputs["purpose"], "funded_amount"),
        "states": top_records(outputs["state"], "funded_amount"),
        "monthly": outputs["issue_month"].sort_values("issue_month").to_dict(orient="records"),
    }
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Loan Portfolio Dashboard</title>
  <style>
    :root {{
      --bg: #f5f1e8;
      --panel: #fffdf8;
      --ink: #1f2a37;
      --muted: #5f6b7a;
      --accent: #0f766e;
      --accent-soft: #c7ece7;
      --warning: #b45309;
      --danger: #b91c1c;
      --line: #ddd5c7;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Georgia, "Times New Roman", serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, #efe3cf 0, transparent 30%),
        linear-gradient(135deg, #f7f3eb 0%, #efe7da 45%, #f8f5ee 100%);
    }}
    .wrap {{
      max-width: 1320px;
      margin: 0 auto;
      padding: 32px 20px 48px;
    }}
    .hero {{
      display: grid;
      grid-template-columns: 1.8fr 1fr;
      gap: 18px;
      margin-bottom: 18px;
    }}
    .panel {{
      background: rgba(255, 253, 248, 0.88);
      border: 1px solid var(--line);
      border-radius: 20px;
      box-shadow: 0 12px 28px rgba(88, 72, 49, 0.08);
      backdrop-filter: blur(8px);
    }}
    .hero-copy {{
      padding: 28px;
    }}
    .eyebrow {{
      display: inline-block;
      text-transform: uppercase;
      letter-spacing: 0.16em;
      font-size: 12px;
      color: var(--accent);
      margin-bottom: 12px;
    }}
    h1 {{
      margin: 0 0 12px;
      font-size: clamp(32px, 4vw, 54px);
      line-height: 0.95;
    }}
    .subtitle {{
      margin: 0;
      font-size: 18px;
      line-height: 1.5;
      color: var(--muted);
    }}
    .callout {{
      padding: 24px;
      display: grid;
      gap: 10px;
      align-content: center;
      background: linear-gradient(160deg, #0f766e, #134e4a);
      color: #f7fffd;
    }}
    .callout strong {{
      font-size: 36px;
      line-height: 1;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(12, 1fr);
      gap: 18px;
    }}
    .kpi {{
      grid-column: span 3;
      padding: 20px;
    }}
    .kpi-label {{
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.12em;
      color: var(--muted);
      margin-bottom: 8px;
    }}
    .kpi-value {{
      font-size: 34px;
      font-weight: 700;
      line-height: 1.1;
      margin-bottom: 6px;
    }}
    .kpi-note {{
      color: var(--muted);
      font-size: 14px;
    }}
    .wide {{
      grid-column: span 8;
      padding: 22px;
    }}
    .mid {{
      grid-column: span 4;
      padding: 22px;
    }}
    .half {{
      grid-column: span 6;
      padding: 22px;
    }}
    h2 {{
      margin: 0 0 16px;
      font-size: 24px;
    }}
    .chart {{
      width: 100%;
      min-height: 320px;
    }}
    .legend {{
      display: flex;
      gap: 16px;
      flex-wrap: wrap;
      color: var(--muted);
      font-size: 14px;
      margin-top: 10px;
    }}
    .legend span::before {{
      content: "";
      display: inline-block;
      width: 10px;
      height: 10px;
      border-radius: 50%;
      margin-right: 8px;
      vertical-align: middle;
    }}
    .legend .a::before {{ background: var(--accent); }}
    .legend .b::before {{ background: #d97706; }}
    .legend .c::before {{ background: var(--danger); }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }}
    th, td {{
      text-align: left;
      padding: 10px 0;
      border-bottom: 1px solid var(--line);
    }}
    th {{
      color: var(--muted);
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.1em;
    }}
    .footer-note {{
      margin-top: 18px;
      color: var(--muted);
      font-size: 13px;
    }}
    @media (max-width: 980px) {{
      .hero, .grid {{ grid-template-columns: 1fr; }}
      .kpi, .wide, .mid, .half {{ grid-column: span 1; }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <section class="hero">
      <div class="panel hero-copy">
        <div class="eyebrow">Loan Analysis Project</div>
        <h1>Lending Portfolio Performance Dashboard</h1>
        <p class="subtitle">An end-to-end credit portfolio analysis built from the full loan dataset. This dashboard highlights funding scale, portfolio mix, observed bad-loan exposure, geographic concentration, and origination trends.</p>
      </div>
      <div class="panel callout">
        <div>Most funded segment</div>
        <strong>{metrics["largest_grade"]}</strong>
        <div>{metrics["largest_grade_share"]}% of total funded amount</div>
      </div>
    </section>

    <section class="grid">
      <div class="panel kpi">
        <div class="kpi-label">Total Loans</div>
        <div class="kpi-value">{metrics["total_loans"]:,}</div>
        <div class="kpi-note">All observed originated records</div>
      </div>
      <div class="panel kpi">
        <div class="kpi-label">Total Funded</div>
        <div class="kpi-value">${metrics["total_funded_billions"]:.2f}B</div>
        <div class="kpi-note">Sum of funded amount</div>
      </div>
      <div class="panel kpi">
        <div class="kpi-label">Average Interest</div>
        <div class="kpi-value">{metrics["avg_interest_rate"]:.2f}%</div>
        <div class="kpi-note">Across non-null observations</div>
      </div>
      <div class="panel kpi">
        <div class="kpi-label">Bad Loan Rate</div>
        <div class="kpi-value">{metrics["bad_loan_rate_pct"]:.2f}%</div>
        <div class="kpi-note">Charged off, default, or late loans</div>
      </div>

      <div class="panel wide">
        <h2>Status Mix by Funded Amount</h2>
        <div id="statusChart" class="chart"></div>
        <div class="legend">
          <span class="a">Funded amount</span>
          <span class="b">Average interest rate</span>
          <span class="c">Bad-loan rate</span>
        </div>
      </div>

      <div class="panel mid">
        <h2>Portfolio Story</h2>
        <table>
          <tbody>
            <tr><th>Average Loan Size</th><td>${metrics["avg_loan_amount"]:,.0f}</td></tr>
            <tr><th>Average Annual Income</th><td>${metrics["avg_annual_income"]:,.0f}</td></tr>
            <tr><th>Average DTI</th><td>{metrics["avg_dti"]:.2f}</td></tr>
            <tr><th>Top Purpose</th><td>{metrics["top_purpose"]}</td></tr>
            <tr><th>Top State</th><td>{metrics["top_state"]}</td></tr>
            <tr><th>Months Covered</th><td>{metrics["issue_month_start"]} to {metrics["issue_month_end"]}</td></tr>
          </tbody>
        </table>
        <div class="footer-note">Bad-loan rate is an observational portfolio quality indicator, not a forward-looking default model.</div>
      </div>

      <div class="panel half">
        <h2>Grade Performance</h2>
        <div id="gradeChart" class="chart"></div>
      </div>

      <div class="panel half">
        <h2>Originations Over Time</h2>
        <div id="trendChart" class="chart"></div>
      </div>

      <div class="panel half">
        <h2>Top States by Funding</h2>
        <table id="stateTable"></table>
      </div>

      <div class="panel half">
        <h2>Top Purposes by Funding</h2>
        <table id="purposeTable"></table>
      </div>
    </section>
  </div>

  <script>
    const data = {json.dumps(payload)};

    const money = value => new Intl.NumberFormat('en-US', {{style: 'currency', currency: 'USD', maximumFractionDigits: 0}}).format(value);
    const pct = value => `${{Number(value).toFixed(2)}}%`;
    const shortMoney = value => {{
      if (value >= 1_000_000_000) return `$${{(value / 1_000_000_000).toFixed(2)}}B`;
      if (value >= 1_000_000) return `$${{(value / 1_000_000).toFixed(1)}}M`;
      return money(value);
    }};

    function svgBarChart(containerId, rows, labelKey, valueKey, secondaryKey) {{
      const container = document.getElementById(containerId);
      const width = container.clientWidth || 700;
      const height = Math.max(300, rows.length * 40 + 60);
      const maxValue = Math.max(...rows.map(r => Number(r[valueKey]) || 0), 1);
      const maxSecondary = secondaryKey ? Math.max(...rows.map(r => Number(r[secondaryKey]) || 0), 1) : 1;
      const left = 130;
      const chartWidth = width - left - 40;
      const barHeight = 20;
      const gap = 16;

      let bars = '';
      rows.forEach((row, index) => {{
        const y = 20 + index * (barHeight + gap);
        const barWidth = (Number(row[valueKey]) / maxValue) * chartWidth;
        const markerX = left + ((Number(row[secondaryKey] || 0) / maxSecondary) * chartWidth);
        bars += `
          <text x="0" y="${{y + 15}}" font-size="13" fill="#5f6b7a">${{row[labelKey]}}</text>
          <rect x="${{left}}" y="${{y}}" width="${{barWidth}}" height="${{barHeight}}" rx="10" fill="#0f766e" opacity="0.82"></rect>
          <circle cx="${{markerX}}" cy="${{y + barHeight / 2}}" r="6" fill="#b91c1c"></circle>
          <text x="${{left + barWidth + 10}}" y="${{y + 15}}" font-size="12" fill="#1f2a37">${{shortMoney(Number(row[valueKey]))}} / ${{pct(Number(row[secondaryKey] || 0))}}</text>
        `;
      }});

      container.innerHTML = `
        <svg viewBox="0 0 ${{width}} ${{height}}" width="100%" height="${{height}}" aria-label="${{containerId}}">
          ${{bars}}
        </svg>
      `;
    }}

    function svgLineChart(containerId, rows) {{
      const container = document.getElementById(containerId);
      const width = container.clientWidth || 700;
      const height = 320;
      const padding = 36;
      const innerWidth = width - padding * 2;
      const innerHeight = height - padding * 2;
      const maxFunded = Math.max(...rows.map(r => Number(r.funded_amount) || 0), 1);
      const maxBad = Math.max(...rows.map(r => Number(r.bad_loan_rate_pct) || 0), 1);

      const fundedPoints = rows.map((row, i) => {{
        const x = padding + (i * innerWidth / Math.max(rows.length - 1, 1));
        const y = padding + innerHeight - ((Number(row.funded_amount) || 0) / maxFunded) * innerHeight;
        return `${{x}},${{y}}`;
      }}).join(' ');

      const badPoints = rows.map((row, i) => {{
        const x = padding + (i * innerWidth / Math.max(rows.length - 1, 1));
        const y = padding + innerHeight - ((Number(row.bad_loan_rate_pct) || 0) / maxBad) * innerHeight;
        return `${{x}},${{y}}`;
      }}).join(' ');

      const labels = rows.filter((_, i) => i % Math.ceil(rows.length / 8) === 0 || i === rows.length - 1).map((row, i, list) => {{
        const index = rows.indexOf(row);
        const x = padding + (index * innerWidth / Math.max(rows.length - 1, 1));
        return `<text x="${{x}}" y="${{height - 10}}" text-anchor="middle" font-size="11" fill="#5f6b7a">${{row.issue_month}}</text>`;
      }}).join('');

      container.innerHTML = `
        <svg viewBox="0 0 ${{width}} ${{height}}" width="100%" height="${{height}}">
          <rect x="${{padding}}" y="${{padding}}" width="${{innerWidth}}" height="${{innerHeight}}" fill="#fffaf3" stroke="#ddd5c7"></rect>
          <polyline fill="none" stroke="#0f766e" stroke-width="3" points="${{fundedPoints}}"></polyline>
          <polyline fill="none" stroke="#d97706" stroke-width="3" points="${{badPoints}}"></polyline>
          ${{labels}}
          <text x="${{padding}}" y="18" font-size="12" fill="#0f766e">Funded amount</text>
          <text x="${{width - 120}}" y="18" font-size="12" fill="#d97706">Bad-loan rate</text>
        </svg>
      `;
    }}

    function renderTable(targetId, rows, columns) {{
      const table = document.getElementById(targetId);
      const head = `<thead><tr>${{columns.map(col => `<th>${{col.label}}</th>`).join('')}}</tr></thead>`;
      const body = `<tbody>${{rows.map(row => `<tr>${{columns.map(col => `<td>${{col.format(row[col.key])}}</td>`).join('')}}</tr>`).join('')}}</tbody>`;
      table.innerHTML = head + body;
    }}

    svgBarChart('statusChart', data.status.slice(0, 8), 'loan_status', 'funded_amount', 'bad_loan_rate_pct');
    svgBarChart('gradeChart', data.grades, 'grade', 'funded_amount', 'bad_loan_rate_pct');
    svgLineChart('trendChart', data.monthly);

    renderTable('stateTable', data.states, [
      {{ key: 'addr_state', label: 'State', format: v => v }},
      {{ key: 'funded_amount', label: 'Funded', format: v => shortMoney(Number(v)) }},
      {{ key: 'bad_loan_rate_pct', label: 'Bad Rate', format: v => pct(v) }},
    ]);

    renderTable('purposeTable', data.purposes, [
      {{ key: 'purpose', label: 'Purpose', format: v => v }},
      {{ key: 'funded_amount', label: 'Funded', format: v => shortMoney(Number(v)) }},
      {{ key: 'loan_count', label: 'Loans', format: v => Number(v).toLocaleString('en-US') }},
    ]);
  </script>
</body>
</html>
"""
    (OUTPUT_DIR / "loan_dashboard.html").write_text(html, encoding="utf-8")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    group_stores = {
        "status": defaultdict(lambda: defaultdict(float)),
        "grade": defaultdict(lambda: defaultdict(float)),
        "purpose": defaultdict(lambda: defaultdict(float)),
        "state": defaultdict(lambda: defaultdict(float)),
        "issue_month": defaultdict(lambda: defaultdict(float)),
        "term": defaultdict(lambda: defaultdict(float)),
        "home_ownership": defaultdict(lambda: defaultdict(float)),
    }

    null_counts = {column: 0 for column in USE_COLS}
    total_rows = 0
    total_funded = 0.0
    loan_amount_sum = 0.0
    interest_sum = 0.0
    interest_count = 0
    annual_income_sum = 0.0
    annual_income_count = 0
    dti_sum = 0.0
    dti_count = 0
    bad_loan_total = 0

    chunks = pd.read_csv(
        SOURCE_CSV,
        usecols=USE_COLS,
        chunksize=100_000,
        low_memory=False,
    )

    for chunk in chunks:
        total_rows += len(chunk)
        for column in USE_COLS:
            null_counts[column] += int(chunk[column].isna().sum())

        for column in ["loan_amnt", "funded_amnt", "int_rate", "annual_inc", "dti", "installment", "total_pymnt"]:
            chunk[column] = pd.to_numeric(chunk[column], errors="coerce")

        chunk["grade"] = clean_text(chunk["grade"])
        chunk["loan_status"] = clean_text(chunk["loan_status"])
        chunk["purpose"] = clean_text(chunk["purpose"])
        chunk["addr_state"] = clean_text(chunk["addr_state"])
        chunk["term"] = clean_text(chunk["term"])
        chunk["home_ownership"] = clean_text(chunk["home_ownership"])
        chunk["issue_month"] = pd.to_datetime(chunk["issue_d"], format="%b-%Y", errors="coerce").dt.strftime("%Y-%m")
        chunk["issue_month"] = clean_text(chunk["issue_month"])
        chunk["is_bad_loan"] = chunk["loan_status"].isin(BAD_STATUSES).astype(int)

        total_funded += float(chunk["funded_amnt"].sum(skipna=True))
        loan_amount_sum += float(chunk["loan_amnt"].sum(skipna=True))
        interest_sum += float(chunk["int_rate"].sum(skipna=True))
        interest_count += int(chunk["int_rate"].notna().sum())
        annual_income_sum += float(chunk["annual_inc"].sum(skipna=True))
        annual_income_count += int(chunk["annual_inc"].notna().sum())
        dti_sum += float(chunk["dti"].sum(skipna=True))
        dti_count += int(chunk["dti"].notna().sum())
        bad_loan_total += int(chunk["is_bad_loan"].sum())

        add_group_metrics(group_stores["status"], chunk, "loan_status")
        add_group_metrics(group_stores["grade"], chunk, "grade")
        add_group_metrics(group_stores["purpose"], chunk, "purpose")
        add_group_metrics(group_stores["state"], chunk, "addr_state")
        add_group_metrics(group_stores["issue_month"], chunk, "issue_month")
        add_group_metrics(group_stores["term"], chunk, "term")
        add_group_metrics(group_stores["home_ownership"], chunk, "home_ownership")

    outputs = {
        name: store_to_frame(store, dim_name)
        for name, store, dim_name in [
            ("status", group_stores["status"], "loan_status"),
            ("grade", group_stores["grade"], "grade"),
            ("purpose", group_stores["purpose"], "purpose"),
            ("state", group_stores["state"], "addr_state"),
            ("issue_month", group_stores["issue_month"], "issue_month"),
            ("term", group_stores["term"], "term"),
            ("home_ownership", group_stores["home_ownership"], "home_ownership"),
        ]
    }

    outputs["status"] = outputs["status"].sort_values(
        by=["loan_status"],
        key=lambda series: series.map(lambda value: STATUS_PRIORITY.get(value, 999)),
    )
    outputs["grade"] = outputs["grade"].sort_values("grade")
    outputs["purpose"] = outputs["purpose"].sort_values("funded_amount", ascending=False)
    outputs["state"] = outputs["state"].sort_values("funded_amount", ascending=False)
    outputs["issue_month"] = outputs["issue_month"][outputs["issue_month"]["issue_month"] != "Unknown"].sort_values("issue_month")
    outputs["term"] = outputs["term"].sort_values("term")
    outputs["home_ownership"] = outputs["home_ownership"].sort_values("funded_amount", ascending=False)

    for name, frame in outputs.items():
        frame.to_csv(OUTPUT_DIR / f"{name}_summary.csv", index=False)

    top_grade_row = outputs["grade"].sort_values("funded_amount", ascending=False).iloc[0]
    top_purpose_row = outputs["purpose"].iloc[0]
    top_state_row = outputs["state"].iloc[0]

    metrics = {
        "total_loans": int(total_rows),
        "total_funded": round(total_funded, 2),
        "total_funded_billions": round(total_funded / 1_000_000_000, 2),
        "avg_loan_amount": round(loan_amount_sum / total_rows, 2) if total_rows else 0.0,
        "avg_interest_rate": round(interest_sum / interest_count, 2) if interest_count else 0.0,
        "avg_annual_income": round(annual_income_sum / annual_income_count, 2) if annual_income_count else 0.0,
        "avg_dti": round(dti_sum / dti_count, 2) if dti_count else 0.0,
        "bad_loan_count": int(bad_loan_total),
        "bad_loan_rate_pct": round((bad_loan_total / total_rows) * 100, 2) if total_rows else 0.0,
        "largest_grade": str(top_grade_row["grade"]),
        "largest_grade_share": round((top_grade_row["funded_amount"] / total_funded) * 100, 2) if total_funded else 0.0,
        "top_purpose": str(top_purpose_row["purpose"]),
        "top_state": str(top_state_row["addr_state"]),
        "issue_month_start": str(outputs["issue_month"]["issue_month"].min()),
        "issue_month_end": str(outputs["issue_month"]["issue_month"].max()),
        "missingness": {
            column: {
                "null_count": count,
                "null_pct": round((count / total_rows) * 100, 2) if total_rows else 0.0,
            }
            for column, count in null_counts.items()
        },
    }

    (OUTPUT_DIR / "summary_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    create_dashboard_html(metrics, outputs)


if __name__ == "__main__":
    main()
