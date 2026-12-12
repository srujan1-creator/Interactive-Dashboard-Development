"""Dynamic, filter-responsive insight title and executive summary generators."""

from __future__ import annotations

import pandas as pd

from src.analytics import FilterState, KPISummary, format_inr


def format_period_label(filters: FilterState) -> str:
    """Return a concise, human-readable label for the selected date range."""
    s, e = filters.start_date, filters.end_date
    if (
        s.month == 1
        and s.day == 1
        and e.month == 12
        and e.day == 31
        and s.year == e.year
    ):
        return f"Full Year {s.year} (Jan 1 – Dec 31, {s.year})"
    if s.year == e.year and s.month == 1 and s.day == 1 and e.month == 12 and e.day == 31:
        return f"{s.year}"
    return f"{s.strftime('%b %d, %Y')} – {e.strftime('%b %d, %Y')}"


def format_active_scope(filters: FilterState) -> str:
    """Summarize active categorical filters into a clean header subtitle."""
    parts = []
    for label, values in (
        ("Region", filters.regions),
        ("Category", filters.categories),
        ("Segment", filters.segments),
        ("State", filters.states),
    ):
        if values:
            joined = ", ".join(values[:3]) + (f" +{len(values) - 3}" if len(values) > 3 else "")
            parts.append(f"{label}: {joined}")
    return " · ".join(parts) if parts else "All Regions · All Categories · All Segments · All States"


def build_executive_takeaway(
    kpis: KPISummary,
    monthly_df: pd.DataFrame,
    subcat_df: pd.DataFrame,
    state_df: pd.DataFrame,
) -> str:
    """Create a 10-second executive summary sentence for the filtered view."""
    if kpis.orders == 0:
        return "No orders match the current filter combination. Widen the date range or reset filters to inspect performance."

    growth_text = (
        f" ({kpis.sales_growth_pct:+.1f}% {kpis.comparison_label})"
        if kpis.sales_growth_pct is not None
        else ""
    )
    parts = [
        f"**{format_inr(kpis.total_sales)}** in sales{growth_text}",
        f"earning **{format_inr(kpis.total_profit)}** ({kpis.profit_margin_pct:.2f}% margin) across **{kpis.orders:,}** orders.",
    ]

    if not subcat_df.empty:
        top_sub = subcat_df.iloc[0]
        losers = subcat_df[subcat_df["profit_inr"] < 0]
        if not losers.empty:
            worst = losers.sort_values("profit_inr").iloc[0]
            parts.append(
                f"**{top_sub['sub_category']}** drives top revenue ({format_inr(top_sub['sales_inr'])}), "
                f"while **{worst['sub_category']}** loses the most ({format_inr(worst['profit_inr'])})."
            )
        else:
            parts.append(f"**{top_sub['sub_category']}** leads revenue with all sub-categories profitable.")

    if not state_df.empty:
        valid_yoy = state_df.dropna(subset=["yoy_growth_pct"])
        if not valid_yoy.empty:
            fastest = valid_yoy.sort_values("yoy_growth_pct", ascending=False).iloc[0]
            parts.append(
                f"Fastest-growing state: **{fastest['state']}** ({fastest['yoy_growth_pct']:+.1f}% YoY)."
            )

    return " ".join(parts)


def build_monthly_insight(monthly_df: pd.DataFrame) -> tuple[str, str]:
    """Generate (title, subtitle) stating the monthly sales insight."""
    if monthly_df.empty:
        return "No monthly sales data for the selected filters", "Adjust filters to display monthly trend"

    if len(monthly_df) == 1:
        row = monthly_df.iloc[0]
        return (
            f"{row['month_label']} generated {format_inr(row['sales_inr'])} across {int(row['orders']):,} orders",
            f"Profit: {format_inr(row['profit_inr'])} ({row['profit_margin_pct']:.1f}% margin)",
        )

    peak = monthly_df.loc[monthly_df["sales_inr"].idxmax()]
    trough = monthly_df.loc[monthly_df["sales_inr"].idxmin()]
    gap_pct = (
        ((trough["sales_inr"] - peak["sales_inr"]) / peak["sales_inr"]) * 100.0
        if peak["sales_inr"]
        else 0.0
    )

    sorted_months = monthly_df.sort_values("sales_inr", ascending=False)
    second = sorted_months.iloc[1]
    title = (
        f"Sales peaked in {peak['month_label']} ({format_inr(peak['sales_inr'])}) and "
        f"{second['month_label']} ({format_inr(second['sales_inr'])}); "
        f"{trough['month_label']} was weakest ({format_inr(trough['sales_inr'])})"
    )

    valid_yoy = monthly_df.dropna(subset=["yoy_growth_pct"])
    if not valid_yoy.empty:
        beating = int((valid_yoy["yoy_growth_pct"] > 0).sum())
        best_yoy = valid_yoy.loc[valid_yoy["yoy_growth_pct"].idxmax()]
        subtitle = (
            f"{beating}/{len(valid_yoy)} months beat last year · Peak-to-trough swing: {gap_pct:.0f}% · "
            f"Strongest YoY jump: {best_yoy['month_label']} ({best_yoy['yoy_growth_pct']:+.1f}%)"
        )
    else:
        avg_sales = float(monthly_df["sales_inr"].mean())
        subtitle = f"Monthly average: {format_inr(avg_sales)} · Peak-to-trough swing: {gap_pct:.0f}%"

    return title, subtitle


def build_category_insight(
    cat_df: pd.DataFrame,
    subcat_df: pd.DataFrame,
) -> tuple[str, str]:
    """Generate (title, subtitle) stating which categories drive sales and which lose money."""
    if cat_df.empty or subcat_df.empty:
        return "No category sales data for the selected filters", "Adjust filters to inspect category mix"

    top_cat = cat_df.iloc[0]
    losers = subcat_df[subcat_df["profit_inr"] < 0].sort_values("profit_inr")

    if not losers.empty:
        loser_names = ", ".join(losers["sub_category"].head(3).tolist())
        total_loss = float(losers["profit_inr"].sum())
        title = (
            f"{top_cat['category']} leads sales ({top_cat['sales_share_pct']:.0f}%), "
            f"while {loser_names} lose money ({format_inr(total_loss)})"
        )
    else:
        top_sub = subcat_df.sort_values("profit_inr", ascending=False).iloc[0]
        title = (
            f"{top_cat['category']} drives {top_cat['sales_share_pct']:.0f}% of sales; "
            f"{top_sub['sub_category']} leads profit ({format_inr(top_sub['profit_inr'])})"
        )

    top_profit_sub = subcat_df.sort_values("profit_inr", ascending=False).iloc[0]
    subtitle = (
        f"Top earner: {top_profit_sub['sub_category']} ({format_inr(top_profit_sub['profit_inr'])}, "
        f"{top_profit_sub['profit_margin_pct']:.1f}% margin) · "
        f"{len(losers)} of {len(subcat_df)} sub-categories are unprofitable"
    )
    return title, subtitle


def build_state_insight(state_df: pd.DataFrame) -> tuple[str, str]:
    """Generate (title, subtitle) stating which states drive sales and growth."""
    if state_df.empty:
        return "No state data for the selected filters", "Adjust filters to view geographic distribution"

    top_two = state_df.head(2)
    top_names = " & ".join(top_two["state"].tolist())
    top_share = float(top_two["sales_share_pct"].sum())

    valid_yoy = state_df.dropna(subset=["yoy_growth_pct"])
    if not valid_yoy.empty:
        fastest = valid_yoy.sort_values("yoy_growth_pct", ascending=False).iloc[0]
        growing_count = int((valid_yoy["yoy_growth_pct"] > 0).sum())
        title = (
            f"{fastest['state']} leads YoY growth ({fastest['yoy_growth_pct']:+.1f}%); "
            f"{top_names} drive {top_share:.0f}% of sales"
        )
        slowest = valid_yoy.sort_values("yoy_growth_pct", ascending=True).iloc[0]
        subtitle = (
            f"{growing_count} of {len(valid_yoy)} states grew YoY · "
            f"Weakest YoY: {slowest['state']} ({slowest['yoy_growth_pct']:+.1f}%)"
        )
    else:
        top_profit_state = state_df.sort_values("profit_inr", ascending=False).iloc[0]
        title = f"{top_names} drive {top_share:.0f}% of total sales across {len(state_df)} states"
        subtitle = (
            f"Highest state profit: {top_profit_state['state']} "
            f"({format_inr(top_profit_state['profit_inr'])}, {top_profit_state['profit_margin_pct']:.1f}% margin)"
        )

    return title, subtitle


def build_city_insight(city_df: pd.DataFrame) -> tuple[str, str]:
    """Generate (title, subtitle) stating where city profits are made or lost."""
    if city_df.empty:
        return "No city profit data for the selected filters", "Adjust filters to inspect city profitability"

    best = city_df.iloc[0]
    losers = city_df[city_df["profit_inr"] < 0].sort_values("profit_inr")

    if not losers.empty:
        worst = losers.iloc[0]
        title = (
            f"{best['city']} leads profit ({format_inr(best['profit_inr'])}), "
            f"while {worst['city']} loses the most ({format_inr(worst['profit_inr'])})"
        )
    elif len(city_df) >= 2:
        second = city_df.iloc[1]
        title = (
            f"{best['city']} ({format_inr(best['profit_inr'])}) and "
            f"{second['city']} ({format_inr(second['profit_inr'])}) lead city profitability"
        )
    else:
        title = f"{best['city']} generated {format_inr(best['profit_inr'])} in profit"

    valid_yoy = city_df.dropna(subset=["yoy_growth_pct"])
    if not valid_yoy.empty:
        fastest = valid_yoy.sort_values("yoy_growth_pct", ascending=False).iloc[0]
        subtitle = (
            f"{len(losers)} of {len(city_df)} cities are loss-making · "
            f"Fastest-growing city: {fastest['city']} ({fastest['yoy_growth_pct']:+.1f}% YoY)"
        )
    else:
        subtitle = f"{len(losers)} of {len(city_df)} cities are loss-making in this period"

    return title, subtitle
