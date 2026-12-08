"""Regional and city performance analytics."""

from typing import Any

import pandas as pd

from app.analytics.formatting import safe_int, safe_pct, safe_round
from app.analytics.preparation import validate_required_columns


def compute_regional_performance(df: pd.DataFrame) -> dict[str, Any]:
    """Calculate region and city breakdowns without hiding missing city values."""
    validate_required_columns(
        df,
        (
            "region",
            "order_id",
            "revenue_inr",
            "cogs_inr",
            "shipping_cost_inr",
            "operating_expense_inr",
        ),
        "regional analytics",
    )
    if df.empty:
        return {
            "regions": [],
            "cities": [],
            "missing_city_records": 0,
            "missing_region_records": 0,
        }

    work = df.copy()
    work["gross_profit_calc"] = work["revenue_inr"].fillna(0.0) - work["cogs_inr"].fillna(0.0)
    work["net_profit_calc"] = (
        work["gross_profit_calc"]
        - work["shipping_cost_inr"].fillna(0.0)
        - work["operating_expense_inr"].fillna(0.0)
    )

    missing_region_records = int(work["region"].isna().sum())
    reg_df = work.dropna(subset=["region"])
    total_rev = float(reg_df["revenue_inr"].sum(skipna=True))

    regions: list[dict[str, Any]] = []
    if not reg_df.empty:
        grouped = reg_df.groupby("region", as_index=False).agg(
            revenue=("revenue_inr", "sum"),
            gross_profit=("gross_profit_calc", "sum"),
            net_profit=("net_profit_calc", "sum"),
            orders=("order_id", "nunique"),
        )
        for _, row in grouped.iterrows():
            rev = safe_round(row["revenue"], 2)
            gp = safe_round(row["gross_profit"], 2)
            np_val = safe_round(row["net_profit"], 2)
            regions.append(
                {
                    "region": str(row["region"]),
                    "revenue": rev,
                    "gross_profit": gp,
                    "net_profit": np_val,
                    "net_margin_pct": safe_pct(np_val, rev, decimals=2),
                    "orders": safe_int(row["orders"]),
                    "revenue_share_pct": safe_pct(rev, total_rev, decimals=2),
                }
            )
        regions.sort(key=lambda item: (-float(item["revenue"]), item["region"]))

    cities: list[dict[str, Any]] = []
    missing_city_records = 0
    if "city" in work.columns:
        missing_city_records = int(work["city"].isna().sum())
        city_df = work.dropna(subset=["city", "region"])
        if not city_df.empty:
            c_grouped = city_df.groupby(["city", "region"], as_index=False).agg(
                revenue=("revenue_inr", "sum"),
                net_profit=("net_profit_calc", "sum"),
                orders=("order_id", "nunique"),
            )
            for _, row in c_grouped.iterrows():
                rev = safe_round(row["revenue"], 2)
                cities.append(
                    {
                        "city": str(row["city"]),
                        "region": str(row["region"]),
                        "revenue": rev,
                        "net_profit": safe_round(row["net_profit"], 2),
                        "orders": safe_int(row["orders"]),
                        "revenue_share_pct": safe_pct(rev, total_rev, decimals=2),
                    }
                )
            cities.sort(key=lambda item: (-float(item["revenue"]), item["city"]))

    return {
        "regions": regions,
        "cities": cities,
        "missing_city_records": missing_city_records,
        "missing_region_records": missing_region_records,
    }
