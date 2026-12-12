"""Unit and integration tests for the India Sales Interactive Dashboard."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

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
)
from src.charts import (
    build_category_chart,
    build_city_profit_chart,
    build_monthly_trend_chart,
    build_state_map_chart,
)
from src.data_loader import get_filter_options, load_sales_data
from src.exporter import export_executive_snapshot
from src.insights import (
    build_category_insight,
    build_city_insight,
    build_executive_takeaway,
    build_monthly_insight,
    build_state_insight,
)


@pytest.fixture(scope="module")
def sales_df() -> pd.DataFrame:
    return load_sales_data()


def test_data_loader_validates_and_enriches(sales_df: pd.DataFrame) -> None:
    assert len(sales_df) == 8979
    assert sales_df["order_id"].nunique() == 5401
    assert sales_df["order_date"].min() == pd.Timestamp("2024-01-01")
    assert sales_df["order_date"].max() == pd.Timestamp("2025-12-31")
    assert sales_df["latitude"].isna().sum() == 0
    assert sales_df["longitude"].isna().sum() == 0

    opts = get_filter_options(sales_df)
    assert len(opts["regions"]) == 6
    assert opts["categories"] == ["Furniture", "Office Supplies", "Technology"]
    assert opts["segments"] == ["Consumer", "Corporate", "Home Office"]
    assert len(opts["states"]) == 22


def test_kpis_2025_vs_2024_yoy(sales_df: pd.DataFrame) -> None:
    filters_2025 = FilterState(
        start_date=pd.Timestamp("2025-01-01"),
        end_date=pd.Timestamp("2025-12-31"),
    )
    kpis = compute_kpis(sales_df, filters_2025)
    assert kpis.has_comparison is True
    assert kpis.comparison_label == "vs 2024"
    assert kpis.total_sales == pytest.approx(40499892.73, rel=1e-5)
    assert kpis.total_profit == pytest.approx(1308182.14, rel=1e-5)
    assert kpis.profit_margin_pct == pytest.approx((1308182.14 / 40499892.73) * 100.0, rel=1e-5)
    expected_yoy = ((40499892.73 - 37206108.49) / 37206108.49) * 100.0
    assert kpis.sales_growth_pct == pytest.approx(expected_yoy, rel=1e-4)
    assert kpis.aov == pytest.approx(kpis.total_sales / kpis.orders, rel=1e-6)


def test_kpis_2024_only_has_no_prior_baseline(sales_df: pd.DataFrame) -> None:
    filters_2024 = FilterState(
        start_date=pd.Timestamp("2024-01-01"),
        end_date=pd.Timestamp("2024-12-31"),
    )
    kpis = compute_kpis(sales_df, filters_2024)
    assert kpis.has_comparison is False
    assert kpis.sales_growth_pct is None
    assert kpis.total_sales == pytest.approx(37206108.49, rel=1e-5)


def test_kpis_full_range_computes_2025_vs_2024_yoy(sales_df: pd.DataFrame) -> None:
    filters_all = FilterState(
        start_date=pd.Timestamp("2024-01-01"),
        end_date=pd.Timestamp("2025-12-31"),
    )
    kpis = compute_kpis(sales_df, filters_all)
    assert kpis.has_comparison is True
    assert kpis.orders == 5401
    assert kpis.total_sales == pytest.approx(37206108.49 + 40499892.73, rel=1e-5)
    expected_yoy = ((40499892.73 - 37206108.49) / 37206108.49) * 100.0
    assert kpis.sales_growth_pct == pytest.approx(expected_yoy, rel=1e-4)


def test_all_filters_affect_outputs(sales_df: pd.DataFrame) -> None:
    filters = FilterState(
        start_date=pd.Timestamp("2025-01-01"),
        end_date=pd.Timestamp("2025-12-31"),
        regions=("West",),
        categories=("Technology",),
        segments=("Consumer",),
        states=("Maharashtra",),
    )
    filtered = filter_sales(sales_df, filters)
    assert not filtered.empty
    assert set(filtered["region"].unique()) == {"West"}
    assert set(filtered["category"].unique()) == {"Technology"}
    assert set(filtered["segment"].unique()) == {"Consumer"}
    assert set(filtered["state"].unique()) == {"Maharashtra"}

    kpis = compute_kpis(sales_df, filters)
    assert kpis.total_sales == pytest.approx(float(filtered["sales_inr"].sum()), rel=1e-6)
    assert kpis.orders == int(filtered["order_id"].nunique())


def test_monthly_category_state_city_breakdowns(sales_df: pd.DataFrame) -> None:
    filters = FilterState(
        start_date=pd.Timestamp("2025-01-01"),
        end_date=pd.Timestamp("2025-12-31"),
    )
    curr_df = filter_sales(sales_df, filters)
    monthly = compute_monthly_trend(sales_df, filters)
    assert len(monthly) == 12
    assert monthly["prior_sales_inr"].notna().all()

    cat_df = compute_category_breakdown(curr_df)
    assert cat_df["sales_inr"].is_monotonic_decreasing

    subcat_df = compute_subcategory_breakdown(curr_df)
    assert subcat_df["sales_inr"].is_monotonic_decreasing
    losing_subs = set(subcat_df[subcat_df["is_loss_making"]]["sub_category"])
    assert {"Machines", "Bookcases", "Tables"}.issubset(losing_subs)

    state_df = compute_state_summary(sales_df, filters)
    assert len(state_df) == 22
    assert state_df["yoy_growth_pct"].notna().all()

    city_df = compute_city_summary(sales_df, filters)
    assert len(city_df) == 45
    assert city_df["profit_inr"].is_monotonic_decreasing


def test_dynamic_insights_and_charts(sales_df: pd.DataFrame) -> None:
    filters = FilterState(
        start_date=pd.Timestamp("2025-01-01"),
        end_date=pd.Timestamp("2025-12-31"),
    )
    curr_df = filter_sales(sales_df, filters)
    kpis = compute_kpis(sales_df, filters)
    monthly = compute_monthly_trend(sales_df, filters)
    cat_df = compute_category_breakdown(curr_df)
    subcat_df = compute_subcategory_breakdown(curr_df)
    state_df = compute_state_summary(sales_df, filters)
    city_df = compute_city_summary(sales_df, filters)

    m_title, _ = build_monthly_insight(monthly)
    c_title, _ = build_category_insight(cat_df, subcat_df)
    s_title, _ = build_state_insight(state_df)
    ct_title, _ = build_city_insight(city_df)
    takeaway = build_executive_takeaway(kpis, monthly, subcat_df, state_df)

    assert "peaked" in m_title.lower()
    assert "lose money" in c_title.lower()
    assert "yoy" in s_title.lower()
    assert "profit" in ct_title.lower()
    assert "₹" in takeaway

    assert len(build_monthly_trend_chart(monthly).data) >= 2
    assert len(build_category_chart(subcat_df, cat_df, "sub_category").data) == 1
    assert len(build_category_chart(subcat_df, cat_df, "category").data) == 1
    assert len(build_state_map_chart(state_df).data) == 1
    assert len(build_city_profit_chart(city_df, "profit_extremes").data) == 1
    assert len(build_city_profit_chart(city_df, "yoy_growth").data) == 1


def test_empty_filter_graceful_handling(sales_df: pd.DataFrame) -> None:
    empty_filters = FilterState(
        start_date=pd.Timestamp("2025-01-01"),
        end_date=pd.Timestamp("2025-12-31"),
        regions=("West",),
        states=("Assam",),  # Assam is in North-East, not West
    )
    curr_df = filter_sales(sales_df, empty_filters)
    assert curr_df.empty
    kpis = compute_kpis(sales_df, empty_filters)
    assert kpis.orders == 0
    assert kpis.total_sales == 0.0

    monthly = compute_monthly_trend(sales_df, empty_filters)
    subcat_df = compute_subcategory_breakdown(curr_df)
    cat_df = compute_category_breakdown(curr_df)
    state_df = compute_state_summary(sales_df, empty_filters)
    city_df = compute_city_summary(sales_df, empty_filters)

    assert len(build_monthly_trend_chart(monthly).data) == 0
    assert len(build_category_chart(subcat_df, cat_df).data) == 0
    assert len(build_state_map_chart(state_df).data) == 0
    assert len(build_city_profit_chart(city_df).data) == 0


def test_format_inr() -> None:
    assert format_inr(40_499_892.73) == "₹40.50M"
    assert format_inr(-602_344.9) == "-₹602K"
    assert format_inr(14_387) == "₹14.4K"
    assert format_inr(500) == "₹500"
    assert format_inr(40_499_892.73, compact=False) == "₹40,499,893"


def test_exporter_writes_outputs(sales_df: pd.DataFrame, tmp_path: Path) -> None:
    filters = FilterState(
        start_date=pd.Timestamp("2025-01-01"),
        end_date=pd.Timestamp("2025-12-31"),
    )
    outputs = export_executive_snapshot(sales_df, filters, tmp_path, prefix="2025")
    for path in outputs.values():
        assert path.exists()
        assert path.stat().st_size > 0


def test_streamlit_app_renders_and_filters() -> None:
    from streamlit.testing.v1 import AppTest

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_path, default_timeout=20)
    at.run()
    assert not at.exception
    assert len(at.multiselect) == 4

    # Filter to West region and verify clean re-render
    at.multiselect[0].select("West").run()
    assert not at.exception

    # Switch period preset to All Data (2024–2025)
    at.selectbox[0].select("All Data (2024–2025)").run()
    assert not at.exception

