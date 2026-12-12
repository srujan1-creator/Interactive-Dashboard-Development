"""Interactive India Store Sales Executive Dashboard (Streamlit + Plotly)."""

from __future__ import annotations

import datetime as dt

import pandas as pd
import streamlit as st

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
from src.data_loader import get_filter_options, load_sales_data
from src.insights import (
    build_category_insight,
    build_city_insight,
    build_executive_takeaway,
    build_monthly_insight,
    build_state_insight,
    format_active_scope,
    format_period_label,
)

st.set_page_config(
    page_title="India Sales Overview — Executive Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.1rem;
        padding-bottom: 1.5rem;
        padding-left: 1.8rem;
        padding-right: 1.8rem;
        max-width: 1480px;
    }
    .dashboard-title {
        font-size: 1.65rem;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 0.15rem;
        line-height: 1.2;
    }
    .dashboard-subtitle {
        font-size: 0.88rem;
        color: #475569;
        margin-bottom: 0.65rem;
    }
    .takeaway-banner {
        background: linear-gradient(90deg, #eff6ff 0%, #f8fafc 100%);
        border-left: 4px solid #2563eb;
        border-radius: 0.5rem;
        padding: 0.65rem 1rem;
        margin: 0.4rem 0 0.85rem 0;
        color: #1e293b;
        font-size: 0.92rem;
    }
    .kpi-card {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 0.65rem;
        padding: 0.85rem 1rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        height: 100%;
    }
    .kpi-label {
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.03em;
        color: #64748b;
        margin-bottom: 0.2rem;
    }
    .kpi-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0f172a;
        line-height: 1.2;
    }
    .kpi-delta-pos {
        font-size: 0.8rem;
        font-weight: 600;
        color: #059669;
        margin-top: 0.25rem;
    }
    .kpi-delta-neg {
        font-size: 0.8rem;
        font-weight: 600;
        color: #dc2626;
        margin-top: 0.25rem;
    }
    .kpi-delta-neutral {
        font-size: 0.8rem;
        font-weight: 500;
        color: #475569;
        margin-top: 0.25rem;
    }
    .chart-title {
        font-size: 1.02rem;
        font-weight: 700;
        color: #0f172a;
        line-height: 1.3;
        margin-bottom: 0.12rem;
    }
    .chart-subtitle {
        font-size: 0.82rem;
        color: #64748b;
        margin-bottom: 0.45rem;
    }
    .cat-pill-strip {
        font-size: 0.78rem;
        color: #334155;
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 0.4rem;
        padding: 0.35rem 0.6rem;
        margin-bottom: 0.35rem;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

PERIOD_PRESETS: dict[str, tuple[dt.date, dt.date] | None] = {
    "Full Year 2025 (Latest)": (dt.date(2025, 1, 1), dt.date(2025, 12, 31)),
    "All Data (2024–2025)": (dt.date(2024, 1, 1), dt.date(2025, 12, 31)),
    "Full Year 2024": (dt.date(2024, 1, 1), dt.date(2024, 12, 31)),
    "H2 2025 (Jul–Dec)": (dt.date(2025, 7, 1), dt.date(2025, 12, 31)),
    "Q4 2025 (Oct–Dec)": (dt.date(2025, 10, 1), dt.date(2025, 12, 31)),
    "Custom": None,
}


@st.cache_data(show_spinner=False)
def get_cached_data() -> pd.DataFrame:
    return load_sales_data()


def _init_session_state(min_d: dt.date, max_d: dt.date) -> None:
    defaults = {
        "period_preset": "Full Year 2025 (Latest)",
        "date_range": (dt.date(2025, 1, 1), dt.date(2025, 12, 31)),
        "region_filter": [],
        "category_filter": [],
        "segment_filter": [],
        "state_filter": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _on_preset_change() -> None:
    preset_range = PERIOD_PRESETS.get(st.session_state["period_preset"])
    if preset_range is not None:
        st.session_state["date_range"] = preset_range


def _reset_all_filters() -> None:
    st.session_state["period_preset"] = "Full Year 2025 (Latest)"
    st.session_state["date_range"] = (dt.date(2025, 1, 1), dt.date(2025, 12, 31))
    st.session_state["region_filter"] = []
    st.session_state["category_filter"] = []
    st.session_state["segment_filter"] = []
    st.session_state["state_filter"] = []


def _render_kpi_card(
    label: str,
    value: str,
    delta_text: str,
    delta_tone: str = "neutral",
) -> None:
    tone_class = {
        "pos": "kpi-delta-pos",
        "neg": "kpi-delta-neg",
        "neutral": "kpi-delta-neutral",
    }.get(delta_tone, "kpi-delta-neutral")
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="{tone_class}">{delta_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    df = get_cached_data()
    options = get_filter_options(df)
    min_date = df["order_date"].min().date()
    max_date = df["order_date"].max().date()
    _init_session_state(min_date, max_date)

    # Top Filter Strip
    f_col1, f_col2, f_col3, f_col4, f_col5, f_col6, f_col7 = st.columns(
        [1.4, 1.7, 1.2, 1.2, 1.2, 1.3, 0.7]
    )
    with f_col1:
        st.selectbox(
            "Period",
            options=list(PERIOD_PRESETS.keys()),
            key="period_preset",
            on_change=_on_preset_change,
        )
    with f_col2:
        selected_dates = st.date_input(
            "Date range",
            min_value=min_date,
            max_value=max_date,
            key="date_range",
        )
    with f_col3:
        selected_regions = st.multiselect(
            "Region",
            options=options["regions"],
            key="region_filter",
            placeholder="All Regions",
        )
    with f_col4:
        selected_categories = st.multiselect(
            "Category",
            options=options["categories"],
            key="category_filter",
            placeholder="All Categories",
        )
    with f_col5:
        selected_segments = st.multiselect(
            "Segment",
            options=options["segments"],
            key="segment_filter",
            placeholder="All Segments",
        )
    with f_col6:
        # Keep available states relevant to selected regions if any region is picked
        if selected_regions:
            available_states = sorted(
                df[df["region"].isin(selected_regions)]["state"].unique().tolist()
            )
        else:
            available_states = options["states"]
        selected_states = st.multiselect(
            "State",
            options=available_states,
            key="state_filter",
            placeholder="All States",
        )
    with f_col7:
        st.markdown("<div style='height: 1.72rem;'></div>", unsafe_allow_html=True)
        st.button("Reset", on_click=_reset_all_filters, width="stretch")

    # Normalize date_input return (single date while picking vs 2-tuple)
    if isinstance(selected_dates, (list, tuple)):
        start_d = selected_dates[0]
        end_d = selected_dates[1] if len(selected_dates) > 1 else selected_dates[0]
    else:
        start_d = selected_dates
        end_d = selected_dates
    if start_d > end_d:
        start_d, end_d = end_d, start_d

    filters = FilterState(
        start_date=pd.Timestamp(start_d),
        end_date=pd.Timestamp(end_d),
        regions=tuple(selected_regions),
        categories=tuple(selected_categories),
        segments=tuple(selected_segments),
        states=tuple(selected_states),
    )

    # Compute filtered views and metrics
    curr_df = filter_sales(df, filters)
    kpis = compute_kpis(df, filters)
    monthly_df = compute_monthly_trend(df, filters)
    cat_df = compute_category_breakdown(curr_df)
    subcat_df = compute_subcategory_breakdown(curr_df)
    state_df = compute_state_summary(df, filters)
    city_df = compute_city_summary(df, filters)

    # Header stating the period + active scope
    period_label = format_period_label(filters)
    scope_label = format_active_scope(filters)
    st.markdown(
        f'<div class="dashboard-title">Sales overview — {period_label}</div>'
        f'<div class="dashboard-subtitle">{scope_label} · {len(curr_df):,} order lines</div>',
        unsafe_allow_html=True,
    )

    # 10-second executive takeaway banner
    takeaway = build_executive_takeaway(kpis, monthly_df, subcat_df, state_df)
    st.markdown(f'<div class="takeaway-banner">{takeaway}</div>', unsafe_allow_html=True)

    # Top Row KPIs (5 KPIs from Brief)
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        sales_tone = (
            "pos"
            if (kpis.sales_growth_pct or 0) > 0
            else ("neg" if (kpis.sales_growth_pct or 0) < 0 else "neutral")
        )
        sales_delta = (
            format_pct_delta(kpis.sales_growth_pct, kpis.comparison_label)
            if kpis.has_comparison
            else kpis.comparison_label
        )
        _render_kpi_card("Total sales", format_inr(kpis.total_sales), sales_delta, sales_tone)

    with k2:
        profit_tone = "pos" if kpis.total_profit > 0 else ("neg" if kpis.total_profit < 0 else "neutral")
        profit_sub = f"{kpis.profit_margin_pct:.2f}% margin"
        if kpis.has_comparison and kpis.profit_growth_pct is not None:
            profit_sub += f" · {kpis.profit_growth_pct:+.1f}% YoY"
        _render_kpi_card("Profit & margin", format_inr(kpis.total_profit), profit_sub, profit_tone)

    with k3:
        ord_tone = (
            "pos"
            if (kpis.orders_growth_pct or 0) > 0
            else ("neg" if (kpis.orders_growth_pct or 0) < 0 else "neutral")
        )
        ord_delta = (
            format_pct_delta(kpis.orders_growth_pct, kpis.comparison_label)
            if kpis.has_comparison
            else f"{len(curr_df):,} line items"
        )
        _render_kpi_card("Orders", f"{kpis.orders:,}", ord_delta, ord_tone)

    with k4:
        aov_tone = (
            "pos"
            if (kpis.aov_growth_pct or 0) > 0
            else ("neg" if (kpis.aov_growth_pct or 0) < 0 else "neutral")
        )
        aov_delta = (
            format_pct_delta(kpis.aov_growth_pct, kpis.comparison_label)
            if kpis.has_comparison
            else "Total sales / orders"
        )
        _render_kpi_card("Avg order value", format_inr(kpis.aov), aov_delta, aov_tone)

    with k5:
        growth_val = (
            f"{kpis.sales_growth_pct:+.1f}%"
            if kpis.has_comparison and kpis.sales_growth_pct is not None
            else "N/A"
        )
        growth_tone = (
            "pos"
            if (kpis.sales_growth_pct or 0) > 0
            else ("neg" if (kpis.sales_growth_pct or 0) < 0 else "neutral")
        )
        _render_kpi_card("Sales growth", growth_val, kpis.comparison_label, growth_tone)

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    # Middle Row: Monthly Sales Trend (Left) + Category & Sub-Category Sales & Profit (Right)
    mid_left, mid_right = st.columns([1.35, 1.0], gap="medium")

    with mid_left, st.container(border=True):
        m_title, m_sub = build_monthly_insight(monthly_df)
        st.markdown(f'<div class="chart-title">{m_title}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="chart-subtitle">{m_sub}</div>', unsafe_allow_html=True)
        show_prior = False
        if "prior_sales_inr" in monthly_df.columns and monthly_df["prior_sales_inr"].notna().any():
            show_prior = st.checkbox("Overlay prior-year monthly trend", value=True)
        fig_monthly = build_monthly_trend_chart(monthly_df, show_prior_year=show_prior)
        st.plotly_chart(fig_monthly, width="stretch", config={"displayModeBar": False})

    with mid_right, st.container(border=True):
        c_title, c_sub = build_category_insight(cat_df, subcat_df)
        st.markdown(f'<div class="chart-title">{c_title}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="chart-subtitle">{c_sub}</div>', unsafe_allow_html=True)

        if not cat_df.empty:
            cat_pills = " · ".join(
                f"<b>{r['category']}</b>: {format_inr(r['sales_inr'])} ({r['sales_share_pct']:.0f}%, "
                f"{format_inr(r['profit_inr'])} profit)"
                for _, r in cat_df.iterrows()
            )
            st.markdown(f'<div class="cat-pill-strip">{cat_pills}</div>', unsafe_allow_html=True)

        cat_view = st.radio(
            "Category view",
            options=["Sub-Categories (Profit/Loss)", "Categories (Sorted)"],
            horizontal=True,
            label_visibility="collapsed",
        )
        mode = "category" if cat_view == "Categories (Sorted)" else "sub_category"
        fig_cat = build_category_chart(subcat_df, cat_df, view_mode=mode)
        st.plotly_chart(fig_cat, width="stretch", config={"displayModeBar": False})

    # Bottom Row: Sales by State Map (Left) + Top/Bottom Cities by Profit & Growth (Right)
    bot_left, bot_right = st.columns([1.0, 1.15], gap="medium")

    with bot_left, st.container(border=True):
        s_title, s_sub = build_state_insight(state_df)
        st.markdown(f'<div class="chart-title">{s_title}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="chart-subtitle">{s_sub}</div>', unsafe_allow_html=True)

        has_state_yoy = "yoy_growth_pct" in state_df.columns and state_df["yoy_growth_pct"].notna().any()
        map_options = (
            ["Color: YoY Growth %", "Color: Profit Margin %"]
            if has_state_yoy
            else ["Color: Profit Margin %"]
        )
        map_choice = st.radio(
            "Map color scale",
            options=map_options,
            horizontal=True,
            label_visibility="collapsed",
        )
        color_metric = "yoy_growth_pct" if "YoY" in map_choice else "profit_margin_pct"
        fig_map = build_state_map_chart(state_df, color_metric=color_metric)
        st.plotly_chart(fig_map, width="stretch", config={"displayModeBar": False})

    with bot_right, st.container(border=True):
        ct_title, ct_sub = build_city_insight(city_df)
        st.markdown(f'<div class="chart-title">{ct_title}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="chart-subtitle">{ct_sub}</div>', unsafe_allow_html=True)

        city_views = ["Top 10 & Bottom 5 Profit", "Top 10 Profit"]
        if "yoy_growth_pct" in city_df.columns and city_df["yoy_growth_pct"].notna().any():
            city_views.append("Fastest Growing YoY")
        city_views.append("City Table")

        city_choice = st.radio(
            "City view",
            options=city_views,
            horizontal=True,
            label_visibility="collapsed",
        )

        if city_choice == "City Table":
            if city_df.empty:
                st.info("No city rows match the active filters.")
            else:
                display_df = city_df[
                    [
                        "city",
                        "state",
                        "region",
                        "sales_inr",
                        "profit_inr",
                        "profit_margin_pct",
                        "orders",
                        "yoy_growth_pct",
                    ]
                ].rename(
                    columns={
                        "city": "City",
                        "state": "State",
                        "region": "Region",
                        "sales_inr": "Sales (₹)",
                        "profit_inr": "Profit (₹)",
                        "profit_margin_pct": "Margin %",
                        "orders": "Orders",
                        "yoy_growth_pct": "YoY %",
                    }
                )
                st.dataframe(
                    display_df,
                    width="stretch",
                    height=360,
                    hide_index=True,
                    column_config={
                        "Sales (₹)": st.column_config.NumberColumn(format="₹%,.0f"),
                        "Profit (₹)": st.column_config.NumberColumn(format="₹%,.0f"),
                        "Margin %": st.column_config.NumberColumn(format="%.2f%%"),
                        "YoY %": st.column_config.NumberColumn(format="%+.1f%%"),
                    },
                )
        else:
            mode_map = {
                "Top 10 & Bottom 5 Profit": "profit_extremes",
                "Top 10 Profit": "top_10_profit",
                "Fastest Growing YoY": "yoy_growth",
            }
            fig_city = build_city_profit_chart(city_df, view_mode=mode_map[city_choice])
            st.plotly_chart(fig_city, width="stretch", config={"displayModeBar": False})


if __name__ == "__main__":
    main()
