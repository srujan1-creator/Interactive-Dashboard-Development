"""Dataset loading, schema validation, and coordinate enrichment."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

REQUIRED_SALES_COLUMNS = {
    "order_id",
    "order_date",
    "ship_mode",
    "customer_id",
    "segment",
    "city",
    "state",
    "region",
    "category",
    "sub_category",
    "quantity",
    "sales_inr",
    "discount",
    "profit_inr",
}

REQUIRED_COORD_COLUMNS = {"city", "state", "region", "latitude", "longitude"}

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_sales_data(
    sales_path: Path | str | None = None,
    coords_path: Path | str | None = None,
) -> pd.DataFrame:
    """Load store sales CSV, validate schema, parse dates, and enrich coordinates."""
    sales_file = Path(sales_path) if sales_path else DEFAULT_DATA_DIR / "store_sales_india.csv"
    coords_file = Path(coords_path) if coords_path else DEFAULT_DATA_DIR / "city_coordinates.csv"

    if not sales_file.exists():
        raise FileNotFoundError(f"Sales CSV not found at: {sales_file}")

    df = pd.read_csv(sales_file)
    missing_cols = REQUIRED_SALES_COLUMNS - set(df.columns)
    if missing_cols:
        raise ValueError(f"Sales CSV missing required columns: {sorted(missing_cols)}")

    df["order_date"] = pd.to_datetime(df["order_date"], format="%Y-%m-%d", errors="raise")
    for col in ("quantity", "sales_inr", "discount", "profit_inr"):
        df[col] = pd.to_numeric(df[col], errors="raise")

    for str_col in ("order_id", "ship_mode", "customer_id", "segment", "city", "state", "region", "category", "sub_category"):
        df[str_col] = df[str_col].astype(str).str.strip()

    df["year"] = df["order_date"].dt.year
    df["month"] = df["order_date"].dt.month
    df["year_month"] = df["order_date"].dt.to_period("M").dt.to_timestamp()

    if coords_file.exists():
        coords = pd.read_csv(coords_file)
        missing_coord_cols = REQUIRED_COORD_COLUMNS - set(coords.columns)
        if missing_coord_cols:
            raise ValueError(f"Coordinates CSV missing required columns: {sorted(missing_coord_cols)}")
        coords = coords[["city", "state", "latitude", "longitude"]].drop_duplicates(
            subset=["city", "state"]
        )
        df = df.merge(coords, on=["city", "state"], how="left")
    else:
        df["latitude"] = pd.NA
        df["longitude"] = pd.NA

    return df.sort_values("order_date").reset_index(drop=True)


def get_filter_options(df: pd.DataFrame) -> dict[str, list[str]]:
    """Return sorted unique values for all dashboard categorical filters."""
    return {
        "regions": sorted(df["region"].dropna().unique().tolist()),
        "categories": sorted(df["category"].dropna().unique().tolist()),
        "segments": sorted(df["segment"].dropna().unique().tolist()),
        "states": sorted(df["state"].dropna().unique().tolist()),
    }
