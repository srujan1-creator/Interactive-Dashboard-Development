"""Export standalone interactive HTML executive snapshot and summary tables."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.analytics import (
    FilterState,
    compute_category_breakdown,
    compute_city_summary,
    compute_kpis,
    compute_monthly_trend,
    compute_state_summary,
    compute_subcategory_breakdown,
    filter_sales,
    format_inr,
    format_pct_delta,
)
from src.charts import (
    build_category_chart,
    build_city_profit_chart,
    build_monthly_trend_chart,
    build_state_map_chart,
)
from src.insights import (
    build_category_insight,
    build_city_insight,
    build_executive_takeaway,
    build_monthly_insight,
    build_state_insight,
    format_period_label,
)


def export_executive_snapshot(
    df: pd.DataFrame,
    filters: FilterState,
    output_dir: Path | str,
    prefix: str = "2025",
) -> dict[str, Path]:
    """Export standalone interactive HTML dashboard and CSV/JSON summary outputs."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    curr_df = filter_sales(df, filters)
    kpis = compute_kpis(df, filters)
    monthly_df = compute_monthly_trend(df, filters)
    cat_df = compute_category_breakdown(curr_df)
    subcat_df = compute_subcategory_breakdown(curr_df)
    state_df = compute_state_summary(df, filters)
    city_df = compute_city_summary(df, filters)

    monthly_path = out_path / f"monthly_trend_{prefix}.csv"
    subcat_path = out_path / f"subcategory_breakdown_{prefix}.csv"
    state_path = out_path / f"state_summary_{prefix}.csv"
    city_path = out_path / f"city_summary_{prefix}.csv"

    monthly_df.to_csv(monthly_path, index=False)
    subcat_df.to_csv(subcat_path, index=False)
    state_df.to_csv(state_path, index=False)
    city_df.to_csv(city_path, index=False)

    m_title, m_sub = build_monthly_insight(monthly_df)
    c_title, c_sub = build_category_insight(cat_df, subcat_df)
    s_title, s_sub = build_state_insight(state_df)
    ct_title, ct_sub = build_city_insight(city_df)
    takeaway = build_executive_takeaway(kpis, monthly_df, subcat_df, state_df)

    fig_monthly = build_monthly_trend_chart(monthly_df, show_prior_year=True)
    fig_cat = build_category_chart(subcat_df, cat_df, view_mode="sub_category")
    fig_map = build_state_map_chart(state_df, color_metric="yoy_growth_pct")
    fig_city = build_city_profit_chart(city_df, view_mode="profit_extremes")

    m_html = fig_monthly.to_html(full_html=False, include_plotlyjs="cdn")
    c_html = fig_cat.to_html(full_html=False, include_plotlyjs=False)
    s_html = fig_map.to_html(full_html=False, include_plotlyjs=False)
    ct_html = fig_city.to_html(full_html=False, include_plotlyjs=False)

    period_label = format_period_label(filters)
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Sales Overview — {period_label}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f8fafc; color: #0f172a; margin: 0; padding: 24px; }}
    .container {{ max-width: 1400px; margin: 0 auto; }}
    h1 {{ font-size: 1.6rem; margin: 0 0 4px 0; }}
    .subtitle {{ color: #475569; font-size: 0.9rem; margin-bottom: 14px; }}
    .takeaway {{ background: #eff6ff; border-left: 4px solid #2563eb; padding: 12px 16px; border-radius: 8px; margin-bottom: 16px; font-size: 0.95rem; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-bottom: 16px; }}
    .card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px 16px; box-shadow: 0 1px 2px rgba(15,23,42,0.04); }}
    .kpi-label {{ font-size: 0.75rem; text-transform: uppercase; color: #64748b; font-weight: 600; margin-bottom: 4px; }}
    .kpi-val {{ font-size: 1.5rem; font-weight: 700; }}
    .kpi-sub {{ font-size: 0.8rem; color: #059669; font-weight: 600; margin-top: 4px; }}
    .grid-2 {{ display: grid; grid-template-columns: 1.3fr 1fr; gap: 16px; margin-bottom: 16px; }}
    .grid-2-even {{ display: grid; grid-template-columns: 1fr 1.1fr; gap: 16px; }}
    .chart-title {{ font-size: 1rem; font-weight: 700; margin-bottom: 2px; }}
    .chart-sub {{ font-size: 0.82rem; color: #64748b; margin-bottom: 8px; }}
    @media (max-width: 1024px) {{ .kpi-grid, .grid-2, .grid-2-even {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
  <div class="container">
    <h1>Sales overview — {period_label}</h1>
    <div class="subtitle">Static interactive HTML snapshot · Launch <code>streamlit run app.py</code> for live multi-filter exploration</div>
    <div class="takeaway">{takeaway.replace("**", "")}</div>
    <div class="kpi-grid">
      <div class="card"><div class="kpi-label">Total sales</div><div class="kpi-val">{format_inr(kpis.total_sales)}</div><div class="kpi-sub">{format_pct_delta(kpis.sales_growth_pct, kpis.comparison_label)}</div></div>
      <div class="card"><div class="kpi-label">Profit & margin</div><div class="kpi-val">{format_inr(kpis.total_profit)}</div><div class="kpi-sub">{kpis.profit_margin_pct:.2f}% margin</div></div>
      <div class="card"><div class="kpi-label">Orders</div><div class="kpi-val">{kpis.orders:,}</div><div class="kpi-sub">{format_pct_delta(kpis.orders_growth_pct, kpis.comparison_label)}</div></div>
      <div class="card"><div class="kpi-label">Avg order value</div><div class="kpi-val">{format_inr(kpis.aov)}</div><div class="kpi-sub">{format_pct_delta(kpis.aov_growth_pct, kpis.comparison_label)}</div></div>
      <div class="card"><div class="kpi-label">Sales growth</div><div class="kpi-val">{format_pct_delta(kpis.sales_growth_pct)}</div><div class="kpi-sub">{kpis.comparison_label}</div></div>
    </div>
    <div class="grid-2">
      <div class="card"><div class="chart-title">{m_title}</div><div class="chart-sub">{m_sub}</div>{m_html}</div>
      <div class="card"><div class="chart-title">{c_title}</div><div class="chart-sub">{c_sub}</div>{c_html}</div>
    </div>
    <div class="grid-2-even">
      <div class="card"><div class="chart-title">{s_title}</div><div class="chart-sub">{s_sub}</div>{s_html}</div>
      <div class="card"><div class="chart-title">{ct_title}</div><div class="chart-sub">{ct_sub}</div>{ct_html}</div>
    </div>
  </div>
</body>
</html>
"""
    html_path = out_path / f"sales_dashboard_{prefix}.html"
    html_path.write_text(html_content, encoding="utf-8")

    summary = {
        "period": period_label,
        "total_sales_inr": round(kpis.total_sales, 2),
        "total_profit_inr": round(kpis.total_profit, 2),
        "profit_margin_pct": round(kpis.profit_margin_pct, 4),
        "orders": kpis.orders,
        "average_order_value_inr": round(kpis.aov, 2),
        "sales_growth_pct": round(kpis.sales_growth_pct, 4)
        if kpis.sales_growth_pct is not None
        else None,
        "comparison_label": kpis.comparison_label,
        "insights": {
            "takeaway": takeaway,
            "monthly_title": m_title,
            "category_title": c_title,
            "state_title": s_title,
            "city_title": ct_title,
        },
    }
    json_path = out_path / f"summary_metrics_{prefix}.json"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return {
        "html": html_path,
        "json": json_path,
        "monthly_csv": monthly_path,
        "subcategory_csv": subcat_path,
        "state_csv": state_path,
        "city_csv": city_path,
    }
