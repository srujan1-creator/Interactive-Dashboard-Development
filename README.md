# Interactive Sales Executive Dashboard — VirtualWorks Task 5

An interactive Python executive sales dashboard built with **Streamlit** and **Plotly** for weekly Monday sales reviews on `store_sales_india.csv` (`2024–2025`, `8,979` order lines across `5,401` orders, `22` states, and `45` cities).

Every KPI, chart, map, city table, and **insight-driven chart title** updates dynamically in response to **Date Range**, **Region**, **Category**, **Segment**, and **State** filters.

---

## Executive Snapshot (Full Year 2025 vs 2024)

| KPI | 2025 Value | YoY Comparison / Context |
|---|---|---|
| **Total Sales** | `₹40.50M` (`₹40,499,893`) | `+8.9%` vs 2024 (`₹37.21M`) |
| **Profit & Margin** | `₹1.31M` (`₹1,308,182`) | `3.23%` profit margin (`+21.0%` vs 2024) |
| **Orders** | `2,800` | Distinct `order_id` count |
| **Average Order Value** | `₹14.46K` (`₹14,464`) | `Total sales / orders` |
| **Sales Growth (YoY)** | `+8.85%` | Same period prior year (`2025 vs 2024`) |

### Key Questions Answered in Under a Minute
1. **How much did we sell and earn?** `₹40.50M` in sales (`+8.9%` YoY) and `₹1.31M` profit (`3.23%` margin) in 2025; `₹77.71M` total sales and `₹2.39M` profit (`3.07%` margin) across all of 2024–2025.
2. **Which months are strong and weak?** In 2025, sales peaked in **Mar 2025 (`₹4.62M`)** and **Oct 2025 (`₹4.58M`)**, while **Sep 2025 (`₹2.50M`)** was weakest. Across 2024–2025, **Jun 2024 (`₹1.98M`)** was the lowest month.
3. **Which categories/sub-categories drive sales vs lose money?** **Technology** drives **64%** of 2025 sales (led by **Copiers** at `₹12.01M`), while **Machines**, **Bookcases**, and **Tables** lose money (`-₹534K` combined in 2025; `-₹1.04M` across 2024–2025).
4. **Which states and cities are growing and profitable?** **Telangana (`+42.0%` YoY)** leads state growth while **Maharashtra & Karnataka** drive **28%** of sales. **Delhi (`₹212K` in 2025; `₹410K` overall)** leads city profit, while **Patna (`-₹84.0K` in 2025; `-₹137K` overall)** loses the most.

---

## Project Structure

```text
Interactive-Dashboard-Development/
├── app.py                          # Interactive 1-page Streamlit dashboard
├── main.py                         # CLI script to export static HTML/CSV/JSON snapshots
├── requirements.txt                # Python dependencies
├── .streamlit/
│   └── config.toml                 # Light executive theme configuration
├── data/
│   ├── store_sales_india.csv       # 8,979 synthetic India sales order lines (2024–2025)
│   ├── city_coordinates.csv        # Lat/lon coordinates for all 45 cities / 22 states
│   └── dashboard_brief.md          # Task 5 brief & KPI definitions
├── src/
│   ├── __init__.py
│   ├── data_loader.py              # CSV loading, schema validation, coordinate enrichment
│   ├── analytics.py                # Filter engine, KPIs, exact YoY period comparison, aggregations
│   ├── insights.py                 # Dynamic filter-responsive chart insight title generators
│   ├── charts.py                   # Plotly figures (trend, sorted category/sub-category, India map, cities)
│   └── exporter.py                 # Standalone HTML + JSON + CSV executive snapshot exporter
├── tests/
│   └── test_dashboard.py           # Pytest suite (unit + Streamlit AppTest integration tests)
└── outputs/
    ├── sales_dashboard_2025.html
    ├── sales_dashboard_2024_2025.html
    ├── summary_metrics_2025.json
    ├── summary_metrics_2024_2025.json
    └── *.csv
```

---

## Quickstart

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Launch the interactive dashboard
```bash
streamlit run app.py
```

### 3. Export standalone HTML & summary datasets
```bash
python main.py
```

### 4. Run tests
```bash
python -m pytest -v
```
