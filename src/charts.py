"""Interactive Plotly chart builders for the India Sales Executive Dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from src.analytics import format_inr

PROFIT_GREEN = "#10b981"
LOSS_RED = "#ef4444"
PRIMARY_BLUE = "#2563eb"
SLATE_MUTED = "#94a3b8"
AMBER_WARN = "#f59e0b"
TEXT_DARK = "#0f172a"
GRID_LIGHT = "#e2e8f0"


def _empty_figure(message: str = "No data matches current filters") -> go.Figure:
    """Return a clean placeholder figure when filtered data is empty."""
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        showarrow=False,
        font={"size": 14, "color": "#64748b"},
    )
    fig.update_layout(
        xaxis={"visible": False},
        yaxis={"visible": False},
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=360,
        margin={"l": 20, "r": 20, "t": 30, "b": 20},
    )
    return fig


def build_monthly_trend_chart(
    monthly_df: pd.DataFrame,
    show_prior_year: bool = True,
) -> go.Figure:
    """Build monthly sales trend line chart with peak/trough highlights and YoY overlay."""
    if monthly_df.empty:
        return _empty_figure("No monthly data available for active filters.")

    fig = go.Figure()

    has_prior = (
        show_prior_year
        and "prior_sales_inr" in monthly_df.columns
        and monthly_df["prior_sales_inr"].notna().any()
    )

    if has_prior:
        prior_text = [format_inr(v) if pd.notna(v) else "N/A" for v in monthly_df["prior_sales_inr"]]
        fig.add_trace(
            go.Scatter(
                x=monthly_df["month_label"],
                y=monthly_df["prior_sales_inr"],
                name="Prior Year",
                mode="lines+markers",
                line={"color": SLATE_MUTED, "width": 2, "dash": "dash"},
                marker={"size": 5, "color": SLATE_MUTED},
                customdata=prior_text,
                hovertemplate="Prior Year (%{x}): %{customdata}<extra></extra>",
            )
        )

    yoy_labels = [
        f"{v:+.1f}%" if pd.notna(v) else "N/A"
        for v in monthly_df.get("yoy_growth_pct", pd.Series([pd.NA] * len(monthly_df)))
    ]
    custom_rows = list(
        zip(
            [format_inr(v, compact=False) for v in monthly_df["sales_inr"]],
            [format_inr(v, compact=False) for v in monthly_df["profit_inr"]],
            monthly_df["profit_margin_pct"],
            monthly_df["orders"],
            yoy_labels,
        )
    )

    fig.add_trace(
        go.Scatter(
            x=monthly_df["month_label"],
            y=monthly_df["sales_inr"],
            name="Selected Period Sales",
            mode="lines+markers",
            line={"color": PRIMARY_BLUE, "width": 3},
            marker={"size": 7, "color": PRIMARY_BLUE},
            fill="tozeroy",
            fillcolor="rgba(37, 99, 235, 0.08)",
            customdata=custom_rows,
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Sales: %{customdata[0]}<br>"
                "Profit: %{customdata[1]} (%{customdata[2]:.2f}%)<br>"
                "Orders: %{customdata[3]:,}<br>"
                "YoY Growth: %{customdata[4]}<extra></extra>"
            ),
        )
    )

    if len(monthly_df) >= 2:
        peak_row = monthly_df.loc[monthly_df["sales_inr"].idxmax()]
        trough_row = monthly_df.loc[monthly_df["sales_inr"].idxmin()]

        fig.add_trace(
            go.Scatter(
                x=[peak_row["month_label"]],
                y=[peak_row["sales_inr"]],
                name="Peak Month",
                mode="markers+text",
                marker={"size": 12, "color": PROFIT_GREEN, "line": {"width": 2, "color": "white"}},
                text=[f"Peak: {format_inr(peak_row['sales_inr'])}"],
                textposition="top center",
                textfont={"size": 11, "color": "#065f46"},
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[trough_row["month_label"]],
                y=[trough_row["sales_inr"]],
                name="Weakest Month",
                mode="markers+text",
                marker={"size": 12, "color": LOSS_RED, "line": {"width": 2, "color": "white"}},
                text=[f"Low: {format_inr(trough_row['sales_inr'])}"],
                textposition="bottom center",
                textfont={"size": 11, "color": "#991b1b"},
                hoverinfo="skip",
                showlegend=False,
            )
        )

    fig.update_layout(
        height=370,
        margin={"l": 12, "r": 16, "t": 18, "b": 12},
        plot_bgcolor="white",
        paper_bgcolor="white",
        hovermode="x unified",
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 1.0,
            "font": {"size": 11},
        },
        xaxis={
            "showgrid": False,
            "tickangle": -30 if len(monthly_df) > 12 else 0,
            "tickfont": {"size": 11, "color": "#475569"},
        },
        yaxis={
            "title": "Sales (INR)",
            "gridcolor": GRID_LIGHT,
            "zeroline": False,
            "tickprefix": "₹",
            "tickformat": ".2s",
            "tickfont": {"size": 11, "color": "#475569"},
        },
    )
    return fig


def build_category_chart(
    subcat_df: pd.DataFrame,
    cat_df: pd.DataFrame,
    view_mode: str = "sub_category",
) -> go.Figure:
    """Build sorted horizontal bar chart of category or sub-category sales colored by profit/loss."""
    df = cat_df.copy() if view_mode == "category" else subcat_df.copy()
    if df.empty:
        return _empty_figure("No category data available for active filters.")

    label_col = "category" if view_mode == "category" else "display_label"
    # Sort ascending so largest appears at top of horizontal bar chart
    plot_df = df.sort_values("sales_inr", ascending=True).reset_index(drop=True)

    colors = [LOSS_RED if p < 0 else PROFIT_GREEN for p in plot_df["profit_inr"]]
    bar_texts = [
        f"{format_inr(s)} ({format_inr(p)} {'loss' if p < 0 else 'profit'})"
        for s, p in zip(plot_df["sales_inr"], plot_df["profit_inr"])
    ]
    custom_rows = list(
        zip(
            plot_df["category"],
            [format_inr(v, compact=False) for v in plot_df["sales_inr"]],
            [format_inr(v, compact=False) for v in plot_df["profit_inr"]],
            plot_df["profit_margin_pct"],
            plot_df["sales_share_pct"],
            plot_df["orders"],
        )
    )

    fig = go.Figure(
        go.Bar(
            x=plot_df["sales_inr"],
            y=plot_df[label_col],
            orientation="h",
            marker={"color": colors, "line": {"width": 0}},
            text=bar_texts,
            textposition="outside",
            textfont={"size": 10, "color": TEXT_DARK},
            cliponaxis=False,
            customdata=custom_rows,
            hovertemplate=(
                "<b>%{y}</b> (%{customdata[0]})<br>"
                "Sales: %{customdata[1]} (%{customdata[4]:.1f}% share)<br>"
                "Profit: %{customdata[2]} (%{customdata[3]:.2f}% margin)<br>"
                "Orders: %{customdata[5]:,}<extra></extra>"
            ),
        )
    )

    max_sales = float(plot_df["sales_inr"].max()) if not plot_df.empty else 1.0
    chart_height = 370 if view_mode == "category" else max(370, 26 * len(plot_df) + 40)

    fig.update_layout(
        height=chart_height,
        margin={"l": 10, "r": 120, "t": 12, "b": 12},
        plot_bgcolor="white",
        paper_bgcolor="white",
        showlegend=False,
        xaxis={
            "title": "Sales (INR) — Green: Profitable · Red: Losing Money",
            "gridcolor": GRID_LIGHT,
            "range": [0, max_sales * 1.42],
            "tickprefix": "₹",
            "tickformat": ".2s",
            "tickfont": {"size": 11, "color": "#475569"},
        },
        yaxis={
            "tickfont": {"size": 11, "color": TEXT_DARK},
        },
    )
    return fig


def build_state_map_chart(
    state_df: pd.DataFrame,
    color_metric: str = "yoy_growth_pct",
) -> go.Figure:
    """Build an interactive India state bubble map sized by sales and colored by YoY growth or margin."""
    geo_df = state_df.dropna(subset=["latitude", "longitude"]).copy()
    if geo_df.empty:
        return _empty_figure("No state geographic data available for active filters.")

    use_yoy = (
        color_metric == "yoy_growth_pct"
        and "yoy_growth_pct" in geo_df.columns
        and geo_df["yoy_growth_pct"].notna().any()
    )

    if use_yoy:
        color_vals = geo_df["yoy_growth_pct"].fillna(0.0)
        colorbar_title = "YoY Growth (%)"
        colorscale = [[0.0, LOSS_RED], [0.45, AMBER_WARN], [0.55, "#86efac"], [1.0, "#15803d"]]
        cmid = 0.0
    else:
        color_vals = geo_df["profit_margin_pct"]
        colorbar_title = "Profit Margin (%)"
        colorscale = [[0.0, LOSS_RED], [0.4, AMBER_WARN], [1.0, "#15803d"]]
        cmid = 2.5

    max_sales = float(geo_df["sales_inr"].max())
    sizes = (geo_df["sales_inr"] / max_sales) * 34 + 10 if max_sales > 0 else 16

    yoy_text = [
        f"{v:+.1f}%" if pd.notna(v) else "N/A"
        for v in geo_df.get("yoy_growth_pct", pd.Series([pd.NA] * len(geo_df)))
    ]

    # Label top 4 states by sales so map stays readable
    top_states = set(geo_df.nlargest(4, "sales_inr")["state"])
    text_labels = [s if s in top_states else "" for s in geo_df["state"]]

    custom_rows = list(
        zip(
            geo_df["state"],
            geo_df["region"],
            [format_inr(v, compact=False) for v in geo_df["sales_inr"]],
            [format_inr(v, compact=False) for v in geo_df["profit_inr"]],
            geo_df["profit_margin_pct"],
            geo_df["orders"],
            geo_df["sales_share_pct"],
            yoy_text,
        )
    )

    fig = go.Figure(
        go.Scattergeo(
            lat=geo_df["latitude"],
            lon=geo_df["longitude"],
            mode="markers+text",
            text=text_labels,
            textposition="top center",
            textfont={"size": 10, "color": TEXT_DARK},
            marker={
                "size": sizes,
                "color": color_vals,
                "colorscale": colorscale,
                "cmid": cmid,
                "showscale": True,
                "colorbar": {
                    "title": {"text": colorbar_title, "font": {"size": 11}},
                    "thickness": 12,
                    "len": 0.78,
                    "ticksuffix": "%",
                },
                "opacity": 0.88,
                "line": {"width": 1.2, "color": "white"},
            },
            customdata=custom_rows,
            hovertemplate=(
                "<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
                "Sales: %{customdata[2]} (%{customdata[6]:.1f}% share)<br>"
                "Profit: %{customdata[3]} (%{customdata[4]:.2f}% margin)<br>"
                "Orders: %{customdata[5]:,}<br>"
                "YoY Sales Growth: %{customdata[7]}<extra></extra>"
            ),
        )
    )

    fig.update_geos(
        scope="asia",
        lataxis_range=[6.5, 36.5],
        lonaxis_range=[67.0, 97.5],
        showcountries=True,
        countrycolor="#cbd5e1",
        showland=True,
        landcolor="#f1f5f9",
        showocean=True,
        oceancolor="#eff6ff",
        showcoastlines=True,
        coastlinecolor="#94a3b8",
        showframe=False,
    )

    fig.update_layout(
        height=400,
        margin={"l": 0, "r": 0, "t": 8, "b": 8},
        paper_bgcolor="white",
    )
    return fig


def build_city_profit_chart(
    city_df: pd.DataFrame,
    view_mode: str = "profit_extremes",
) -> go.Figure:
    """Build city profitability or YoY growth bar chart showing where money is made or lost."""
    if city_df.empty:
        return _empty_figure("No city data available for active filters.")

    if view_mode == "yoy_growth" and city_df["yoy_growth_pct"].notna().any():
        valid = city_df.dropna(subset=["yoy_growth_pct"]).sort_values(
            "yoy_growth_pct", ascending=False
        )
        if len(valid) > 15:
            plot_df = pd.concat([valid.head(10), valid.tail(5)]).drop_duplicates(
                subset=["city", "state"]
            )
        else:
            plot_df = valid
        plot_df = plot_df.sort_values("yoy_growth_pct", ascending=True).reset_index(drop=True)
        metric_col = "yoy_growth_pct"
        x_vals = plot_df[metric_col]
        colors = [LOSS_RED if v < 0 else PROFIT_GREEN for v in x_vals]
        bar_texts = [f"{v:+.1f}% ({format_inr(s)})" for v, s in zip(x_vals, plot_df["sales_inr"])]
        x_title = "YoY Sales Growth (%)"
        tick_prefix = ""
        tick_suffix = "%"
        val_range = [
            min(float(x_vals.min()) * 1.25, -5.0),
            max(float(x_vals.max()) * 1.28, 5.0),
        ]
    else:
        sorted_profit = city_df.sort_values("profit_inr", ascending=False)
        if view_mode == "top_10_profit" or len(sorted_profit) <= 15:
            plot_df = sorted_profit.head(10)
        else:
            top_cities = sorted_profit.head(10)
            losing_cities = sorted_profit[sorted_profit["profit_inr"] < 0].tail(5)
            if losing_cities.empty:
                plot_df = top_cities
            else:
                plot_df = pd.concat([top_cities, losing_cities]).drop_duplicates(
                    subset=["city", "state"]
                )
        plot_df = plot_df.sort_values("profit_inr", ascending=True).reset_index(drop=True)
        x_vals = plot_df["profit_inr"]
        colors = [LOSS_RED if v < 0 else PROFIT_GREEN for v in x_vals]
        bar_texts = [
            f"{format_inr(p)}" + (f" ({g:+.0f}% YoY)" if pd.notna(g) else "")
            for p, g in zip(plot_df["profit_inr"], plot_df["yoy_growth_pct"])
        ]
        x_title = "Profit (INR) — Green: Profitable · Red: Loss-Making"
        tick_prefix = "₹"
        tick_suffix = ""
        min_v = float(x_vals.min())
        max_v = float(x_vals.max())
        span = max(max_v - min_v, 1.0)
        val_range = [
            min_v - span * 0.25 if min_v < 0 else 0,
            max_v + span * 0.28,
        ]

    y_labels = plot_df["city"] + ", " + plot_df["state"].str[:3]
    yoy_str = [
        f"{v:+.1f}%" if pd.notna(v) else "N/A"
        for v in plot_df.get("yoy_growth_pct", pd.Series([pd.NA] * len(plot_df)))
    ]
    custom_rows = list(
        zip(
            plot_df["city"],
            plot_df["state"],
            [format_inr(v, compact=False) for v in plot_df["sales_inr"]],
            [format_inr(v, compact=False) for v in plot_df["profit_inr"]],
            plot_df["profit_margin_pct"],
            plot_df["orders"],
            yoy_str,
        )
    )

    fig = go.Figure(
        go.Bar(
            x=x_vals,
            y=y_labels,
            orientation="h",
            marker={"color": colors},
            text=bar_texts,
            textposition="outside",
            textfont={"size": 10, "color": TEXT_DARK},
            cliponaxis=False,
            customdata=custom_rows,
            hovertemplate=(
                "<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
                "Sales: %{customdata[2]}<br>"
                "Profit: %{customdata[3]} (%{customdata[4]:.2f}% margin)<br>"
                "Orders: %{customdata[5]:,}<br>"
                "YoY Growth: %{customdata[6]}<extra></extra>"
            ),
        )
    )

    fig.add_vline(x=0, line_width=1.2, line_color="#64748b")
    fig.update_layout(
        height=400,
        margin={"l": 10, "r": 80, "t": 12, "b": 12},
        plot_bgcolor="white",
        paper_bgcolor="white",
        showlegend=False,
        xaxis={
            "title": x_title,
            "gridcolor": GRID_LIGHT,
            "zeroline": False,
            "range": val_range,
            "tickprefix": tick_prefix,
            "ticksuffix": tick_suffix,
            "tickformat": ".2s" if tick_prefix == "₹" else None,
            "tickfont": {"size": 11, "color": "#475569"},
        },
        yaxis={
            "tickfont": {"size": 11, "color": TEXT_DARK},
        },
    )
    return fig
