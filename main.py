"""CLI entry point to validate the dataset and export executive dashboard snapshots."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.analytics import FilterState
from src.data_loader import load_sales_data
from src.exporter import export_executive_snapshot


def main() -> None:
    root = Path(__file__).resolve().parent
    df = load_sales_data(
        sales_path=root / "data" / "store_sales_india.csv",
        coords_path=root / "data" / "city_coordinates.csv",
    )
    outputs_dir = root / "outputs"

    filters_2025 = FilterState(
        start_date=pd.Timestamp("2025-01-01"),
        end_date=pd.Timestamp("2025-12-31"),
    )
    files_2025 = export_executive_snapshot(df, filters_2025, outputs_dir, prefix="2025")

    filters_all = FilterState(
        start_date=df["order_date"].min(),
        end_date=df["order_date"].max(),
    )
    files_all = export_executive_snapshot(df, filters_all, outputs_dir, prefix="2024_2025")

    print("Exported 2025 snapshot:", files_2025["html"])
    print("Exported 2024-2025 snapshot:", files_all["html"])


if __name__ == "__main__":
    main()
