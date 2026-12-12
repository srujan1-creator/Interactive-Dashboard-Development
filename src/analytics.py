"""Core filtering, KPI computation, YoY comparisons, and aggregation engine."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class FilterState:
    """Active dashboard filter selections."""

    start_date: pd.Timestamp
    end_date: pd.Timestamp
    regions: tuple[str, ...] = ()
    categories: tuple[str, ...] = ()
    segments: tuple[str, ...] = ()
    states: tuple[str, ...] = ()


@dataclass(frozen=True)
class ComparisonWindows:
    """Filtered current dataframe and matched YoY comparison slices."""

    curr_df: pd.DataFrame
    comp_curr_df: pd.DataFrame
    comp_prev_df: pd.DataFrame
    comparison_label: str
    has_comparison: bool
    is_full_period_yoy: bool


@dataclass(frozen=True)
class KPISummary:
    """Top-row executive KPIs and YoY deltas."""

    total_sales: float
    total_profit: float
    profit_margin_pct: float
    orders: int
    aov: float
    sales_growth_pct: float | None
    profit_growth_pct: float | None
    orders_growth_pct: float | None
    aov_growth_pct: float | None
    comparison_label: str
    has_comparison: bool


def format_inr(value: float | None, compact: bool = True) -> str:
    """Format an INR currency value in compact (M/K) or full comma-separated notation."""
    if value is None or pd.isna(value):
        return "N/A"
    sign = "-" if value < 0 else ""
    abs_val = abs(float(value))
    if not compact:
        return f"{sign}₹{abs_val:,.0f}"
    if abs_val >= 1_000_000:
        return f"{sign}₹{abs_val / 1_000_000:.2f}M"
    if abs_val >= 100_000:
        return f"{sign}₹{abs_val / 1_000:.0f}K"
    if abs_val >= 1_000:
        return f"{sign}₹{abs_val / 1_000:.1f}K"
    return f"{sign}₹{abs_val:,.0f}"


def format_pct_delta(value: float | None, suffix: str = "") -> str:
    """Format a signed percentage delta, or return N/A when unavailable."""
    if value is None or pd.isna(value):
        return "N/A"
    text = f"{value:+.1f}%"
    return f"{text} {suffix}".strip() if suffix else text


def safe_pct_change(current: float, previous: float) -> float | None:
    """Compute percentage change safely, returning None when baseline is zero."""
    if previous is None or pd.isna(previous) or abs(float(previous)) < 1e-9:
        return None
    return ((float(current) - float(previous)) / abs(float(previous))) * 100.0


def apply_categorical_filters(df: pd.DataFrame, filters: FilterState) -> pd.DataFrame:
    """Filter dataframe by non-empty categorical dimensions (region, category, segment, state)."""
    mask = pd.Series(True, index=df.index)
    if filters.regions:
        mask &= df["region"].isin(filters.regions)
    if filters.categories:
        mask &= df["category"].isin(filters.categories)
    if filters.segments:
        mask &= df["segment"].isin(filters.segments)
    if filters.states:
        mask &= df["state"].isin(filters.states)
    return df.loc[mask]


def filter_sales(df: pd.DataFrame, filters: FilterState) -> pd.DataFrame:
    """Apply all active filters (date range + categorical dimensions)."""
    cat_df = apply_categorical_filters(df, filters)
    date_mask = (cat_df["order_date"] >= filters.start_date) & (
        cat_df["order_date"] <= filters.end_date
    )
    return cat_df.loc[date_mask].copy()


def get_comparison_windows(df: pd.DataFrame, filters: FilterState) -> ComparisonWindows:
    """Return current slice and matched prior-year comparison slices."""
    cat_df = apply_categorical_filters(df, filters)
    curr_df = cat_df[
        (cat_df["order_date"] >= filters.start_date)
        & (cat_df["order_date"] <= filters.end_date)
    ].copy()

    min_date = df["order_date"].min()
    prev_start = filters.start_date - pd.DateOffset(years=1)
    prev_end = filters.end_date - pd.DateOffset(years=1)

    if prev_start >= min_date:
        comp_prev_df = cat_df[
            (cat_df["order_date"] >= prev_start) & (cat_df["order_date"] <= prev_end)
        ].copy()
        if (
            filters.start_date.month == 1
            and filters.start_date.day == 1
            and filters.end_date.month == 12
            and filters.end_date.day == 31
            and filters.start_date.year == filters.end_date.year
        ):
            label = f"vs {prev_start.year}"
        else:
            label = f"vs {prev_start.strftime('%b %d, %Y')} – {prev_end.strftime('%b %d, %Y')}"
        return ComparisonWindows(
            curr_df=curr_df,
            comp_curr_df=curr_df,
            comp_prev_df=comp_prev_df,
            comparison_label=label,
            has_comparison=not comp_prev_df.empty,
            is_full_period_yoy=True,
        )

    # Multi-year selection starting at dataset start (e.g., 2024-2025 full view):
    # Compare overlapping latest-year window against same prior-year window.
    one_year_after_min = min_date + pd.DateOffset(years=1)
    if filters.end_date >= one_year_after_min:
        comp_curr_start = max(filters.start_date, one_year_after_min)
        comp_curr_end = filters.end_date
        comp_prev_start = comp_curr_start - pd.DateOffset(years=1)
        comp_prev_end = comp_curr_end - pd.DateOffset(years=1)
        comp_curr_df = cat_df[
            (cat_df["order_date"] >= comp_curr_start)
            & (cat_df["order_date"] <= comp_curr_end)
        ].copy()
        comp_prev_df = cat_df[
            (cat_df["order_date"] >= comp_prev_start)
            & (cat_df["order_date"] <= comp_prev_end)
        ].copy()
        return ComparisonWindows(
            curr_df=curr_df,
            comp_curr_df=comp_curr_df,
            comp_prev_df=comp_prev_df,
            comparison_label=f"{comp_curr_start.year} vs {comp_prev_start.year} YoY",
            has_comparison=not comp_prev_df.empty and not comp_curr_df.empty,
            is_full_period_yoy=False,
        )

    return ComparisonWindows(
        curr_df=curr_df,
        comp_curr_df=curr_df.iloc[0:0].copy(),
        comp_prev_df=curr_df.iloc[0:0].copy(),
        comparison_label="No prior-year baseline",
        has_comparison=False,
        is_full_period_yoy=False,
    )


def _aggregate_core_metrics(frame: pd.DataFrame) -> tuple[float, float, float, int, float]:
    """Compute (sales, profit, margin_pct, orders, aov) for a slice."""
    if frame.empty:
        return 0.0, 0.0, 0.0, 0, 0.0
    sales = float(frame["sales_inr"].sum())
    profit = float(frame["profit_inr"].sum())
    margin_pct = (profit / sales * 100.0) if abs(sales) > 1e-9 else 0.0
    orders = int(frame["order_id"].nunique())
    aov = (sales / orders) if orders > 0 else 0.0
    return sales, profit, margin_pct, orders, aov


def compute_kpis(df: pd.DataFrame, filters: FilterState) -> KPISummary:
    """Compute top-row KPIs and YoY comparisons for the active filters."""
    windows = get_comparison_windows(df, filters)
    total_sales, total_profit, margin_pct, orders, aov = _aggregate_core_metrics(windows.curr_df)

    if not windows.has_comparison:
        return KPISummary(
            total_sales=total_sales,
            total_profit=total_profit,
            profit_margin_pct=margin_pct,
            orders=orders,
            aov=aov,
            sales_growth_pct=None,
            profit_growth_pct=None,
            orders_growth_pct=None,
            aov_growth_pct=None,
            comparison_label=windows.comparison_label,
            has_comparison=False,
        )

    c_sales, c_profit, _, c_orders, c_aov = _aggregate_core_metrics(windows.comp_curr_df)
    p_sales, p_profit, _, p_orders, p_aov = _aggregate_core_metrics(windows.comp_prev_df)

    return KPISummary(
        total_sales=total_sales,
        total_profit=total_profit,
        profit_margin_pct=margin_pct,
        orders=orders,
        aov=aov,
        sales_growth_pct=safe_pct_change(c_sales, p_sales),
        profit_growth_pct=safe_pct_change(c_profit, p_profit),
        orders_growth_pct=safe_pct_change(c_orders, p_orders),
        aov_growth_pct=safe_pct_change(c_aov, p_aov),
        comparison_label=windows.comparison_label,
        has_comparison=True,
    )


def compute_monthly_trend(df: pd.DataFrame, filters: FilterState) -> pd.DataFrame:
    """Compute monthly sales, profit, margin, orders, and prior-year comparison."""
    windows = get_comparison_windows(df, filters)
    curr_df = windows.curr_df

    cols = [
        "year_month",
        "month_label",
        "sales_inr",
        "profit_inr",
        "profit_margin_pct",
        "orders",
        "prior_sales_inr",
        "yoy_growth_pct",
    ]
    if curr_df.empty:
        return pd.DataFrame(columns=cols)

    monthly = (
        curr_df.groupby("year_month", as_index=False)
        .agg(
            sales_inr=("sales_inr", "sum"),
            profit_inr=("profit_inr", "sum"),
            orders=("order_id", "nunique"),
        )
        .sort_values("year_month")
        .reset_index(drop=True)
    )
    monthly["profit_margin_pct"] = monthly.apply(
        lambda r: (r["profit_inr"] / r["sales_inr"] * 100.0) if r["sales_inr"] else 0.0,
        axis=1,
    )
    monthly["month_label"] = monthly["year_month"].dt.strftime("%b %Y")

    # Attach prior-year same-month sales when comparing a period with prior-year data
    if windows.is_full_period_yoy and not windows.comp_prev_df.empty:
        prev_monthly = (
            windows.comp_prev_df.groupby("year_month", as_index=False)["sales_inr"]
            .sum()
            .rename(columns={"sales_inr": "prior_sales_inr"})
        )
        prev_monthly["year_month"] = prev_monthly["year_month"] + pd.DateOffset(years=1)
        monthly = monthly.merge(prev_monthly, on="year_month", how="left")
        monthly["yoy_growth_pct"] = monthly.apply(
            lambda r: safe_pct_change(r["sales_inr"], r["prior_sales_inr"]),
            axis=1,
        )
    else:
        monthly["prior_sales_inr"] = pd.NA
        monthly["yoy_growth_pct"] = pd.NA

    return monthly


def compute_category_breakdown(curr_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales, profit, margin, and orders by category (sorted largest to smallest)."""
    cols = [
        "category",
        "sales_inr",
        "profit_inr",
        "profit_margin_pct",
        "orders",
        "sales_share_pct",
        "is_loss_making",
    ]
    if curr_df.empty:
        return pd.DataFrame(columns=cols)

    total_sales = float(curr_df["sales_inr"].sum())
    cat_df = (
        curr_df.groupby("category", as_index=False)
        .agg(
            sales_inr=("sales_inr", "sum"),
            profit_inr=("profit_inr", "sum"),
            orders=("order_id", "nunique"),
        )
        .sort_values("sales_inr", ascending=False)
        .reset_index(drop=True)
    )
    cat_df["profit_margin_pct"] = cat_df.apply(
        lambda r: (r["profit_inr"] / r["sales_inr"] * 100.0) if r["sales_inr"] else 0.0,
        axis=1,
    )
    cat_df["sales_share_pct"] = (
        (cat_df["sales_inr"] / total_sales * 100.0) if total_sales else 0.0
    )
    cat_df["is_loss_making"] = cat_df["profit_inr"] < 0
    return cat_df


def compute_subcategory_breakdown(curr_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales, profit, margin, and orders by sub-category (sorted largest to smallest)."""
    cols = [
        "category",
        "sub_category",
        "display_label",
        "sales_inr",
        "profit_inr",
        "profit_margin_pct",
        "orders",
        "sales_share_pct",
        "is_loss_making",
    ]
    if curr_df.empty:
        return pd.DataFrame(columns=cols)

    total_sales = float(curr_df["sales_inr"].sum())
    sub_df = (
        curr_df.groupby(["category", "sub_category"], as_index=False)
        .agg(
            sales_inr=("sales_inr", "sum"),
            profit_inr=("profit_inr", "sum"),
            orders=("order_id", "nunique"),
        )
        .sort_values("sales_inr", ascending=False)
        .reset_index(drop=True)
    )
    sub_df["display_label"] = sub_df["sub_category"] + " (" + sub_df["category"].str[:4] + ")"
    sub_df["profit_margin_pct"] = sub_df.apply(
        lambda r: (r["profit_inr"] / r["sales_inr"] * 100.0) if r["sales_inr"] else 0.0,
        axis=1,
    )
    sub_df["sales_share_pct"] = (
        (sub_df["sales_inr"] / total_sales * 100.0) if total_sales else 0.0
    )
    sub_df["is_loss_making"] = sub_df["profit_inr"] < 0
    return sub_df


def _compute_geo_yoy(
    windows: ComparisonWindows,
    group_cols: list[str],
) -> pd.DataFrame:
    """Compute current vs prior-year sales and YoY growth % for a geographic grouping."""
    if not windows.has_comparison:
        return pd.DataFrame(columns=[*group_cols, "yoy_growth_pct"])

    comp_curr = (
        windows.comp_curr_df.groupby(group_cols, as_index=False)["sales_inr"]
        .sum()
        .rename(columns={"sales_inr": "_comp_curr_sales"})
    )
    comp_prev = (
        windows.comp_prev_df.groupby(group_cols, as_index=False)["sales_inr"]
        .sum()
        .rename(columns={"sales_inr": "_comp_prev_sales"})
    )
    merged = comp_curr.merge(comp_prev, on=group_cols, how="left")
    merged["yoy_growth_pct"] = merged.apply(
        lambda r: safe_pct_change(r["_comp_curr_sales"], r["_comp_prev_sales"]),
        axis=1,
    )
    return merged[[*group_cols, "yoy_growth_pct"]]


def compute_state_summary(df: pd.DataFrame, filters: FilterState) -> pd.DataFrame:
    """Aggregate sales, profit, margin, orders, coordinates, and YoY growth by state."""
    windows = get_comparison_windows(df, filters)
    curr_df = windows.curr_df
    cols = [
        "state",
        "region",
        "sales_inr",
        "profit_inr",
        "profit_margin_pct",
        "orders",
        "sales_share_pct",
        "latitude",
        "longitude",
        "yoy_growth_pct",
    ]
    if curr_df.empty:
        return pd.DataFrame(columns=cols)

    total_sales = float(curr_df["sales_inr"].sum())
    state_coords = (
        df.dropna(subset=["latitude", "longitude"])
        .groupby("state", as_index=False)[["latitude", "longitude"]]
        .mean()
    )

    state_df = (
        curr_df.groupby(["state", "region"], as_index=False)
        .agg(
            sales_inr=("sales_inr", "sum"),
            profit_inr=("profit_inr", "sum"),
            orders=("order_id", "nunique"),
        )
        .sort_values("sales_inr", ascending=False)
        .reset_index(drop=True)
    )
    state_df["profit_margin_pct"] = state_df.apply(
        lambda r: (r["profit_inr"] / r["sales_inr"] * 100.0) if r["sales_inr"] else 0.0,
        axis=1,
    )
    state_df["sales_share_pct"] = (
        (state_df["sales_inr"] / total_sales * 100.0) if total_sales else 0.0
    )
    state_df = state_df.merge(state_coords, on="state", how="left")

    yoy_df = _compute_geo_yoy(windows, ["state"])
    state_df = state_df.merge(yoy_df, on="state", how="left")
    return state_df


def compute_city_summary(df: pd.DataFrame, filters: FilterState) -> pd.DataFrame:
    """Aggregate sales, profit, margin, orders, AOV, and YoY growth by city."""
    windows = get_comparison_windows(df, filters)
    curr_df = windows.curr_df
    cols = [
        "city",
        "state",
        "region",
        "sales_inr",
        "profit_inr",
        "profit_margin_pct",
        "orders",
        "aov",
        "latitude",
        "longitude",
        "yoy_growth_pct",
    ]
    if curr_df.empty:
        return pd.DataFrame(columns=cols)

    city_df = (
        curr_df.groupby(["city", "state", "region"], as_index=False)
        .agg(
            sales_inr=("sales_inr", "sum"),
            profit_inr=("profit_inr", "sum"),
            orders=("order_id", "nunique"),
            latitude=("latitude", "first"),
            longitude=("longitude", "first"),
        )
        .sort_values("profit_inr", ascending=False)
        .reset_index(drop=True)
    )
    city_df["profit_margin_pct"] = city_df.apply(
        lambda r: (r["profit_inr"] / r["sales_inr"] * 100.0) if r["sales_inr"] else 0.0,
        axis=1,
    )
    city_df["aov"] = city_df.apply(
        lambda r: (r["sales_inr"] / r["orders"]) if r["orders"] else 0.0,
        axis=1,
    )

    yoy_df = _compute_geo_yoy(windows, ["city", "state"])
    city_df = city_df.merge(yoy_df, on=["city", "state"], how="left")
    return city_df
