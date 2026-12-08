"""Product and category performance analytics."""

from typing import Any, Literal

import pandas as pd

from app.analytics.formatting import safe_divide, safe_int, safe_pct, safe_round
from app.analytics.preparation import validate_required_columns

PRODUCT_REQUIRED_COLUMNS: tuple[str, ...] = (
    "product_id",
    "product_name",
    "category",
    "order_id",
    "quantity",
    "revenue_inr",
    "cogs_inr",
    "shipping_cost_inr",
    "operating_expense_inr",
)


def compute_product_performance(
    df: pd.DataFrame,
    *,
    sort_by: Literal["revenue", "profit", "units_sold"] = "revenue",
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Aggregate revenue, units, gross/net profit, ASP, and margins per product."""
    validate_required_columns(df, PRODUCT_REQUIRED_COLUMNS, "product analytics")
    if df.empty:
        return []

    work = df.dropna(subset=["product_id"]).copy()
    if work.empty:
        return []

    work["gross_profit_calc"] = work["revenue_inr"].fillna(0.0) - work["cogs_inr"].fillna(0.0)
    work["net_profit_calc"] = (
        work["gross_profit_calc"]
        - work["shipping_cost_inr"].fillna(0.0)
        - work["operating_expense_inr"].fillna(0.0)
    )

    grouped = work.groupby(["product_id", "product_name", "category"], dropna=False, as_index=False).agg(
        revenue=("revenue_inr", "sum"),
        units_sold=("quantity", "sum"),
        gross_profit=("gross_profit_calc", "sum"),
        net_profit=("net_profit_calc", "sum"),
        orders=("order_id", "nunique"),
    )

    total_rev = float(grouped["revenue"].sum())
    rows: list[dict[str, Any]] = []
    for _, row in grouped.iterrows():
        rev = safe_round(row["revenue"], 2)
        units = safe_int(row["units_sold"])
        gp = safe_round(row["gross_profit"], 2)
        np_val = safe_round(row["net_profit"], 2)
        rows.append(
            {
                "product_id": str(row["product_id"]),
                "product_name": str(row["product_name"]),
                "category": str(row["category"]) if pd.notna(row["category"]) else None,
                "revenue": rev,
                "units_sold": units,
                "orders": safe_int(row["orders"]),
                "gross_profit": gp,
                "net_profit": np_val,
                "gross_margin_pct": safe_pct(gp, rev, decimals=2),
                "net_margin_pct": safe_pct(np_val, rev, decimals=2),
                "average_selling_price": safe_divide(rev, units, decimals=2),
                "revenue_share_pct": safe_pct(rev, total_rev, decimals=2),
            }
        )

    sort_field = {
        "revenue": "revenue",
        "profit": "net_profit",
        "units_sold": "units_sold",
    }[sort_by]
    rows.sort(key=lambda item: (-float(item[sort_field]), item["product_id"]))

    if limit is not None and limit > 0:
        return rows[:limit]
    return rows


def compute_category_performance(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Aggregate revenue, profit, margins, orders, and contribution % by category."""
    validate_required_columns(
        df,
        (
            "category",
            "order_id",
            "quantity",
            "revenue_inr",
            "cogs_inr",
            "shipping_cost_inr",
            "operating_expense_inr",
        ),
        "category analytics",
    )
    if df.empty:
        return []

    work = df.dropna(subset=["category"]).copy()
    if work.empty:
        return []

    work["gross_profit_calc"] = work["revenue_inr"].fillna(0.0) - work["cogs_inr"].fillna(0.0)
    work["net_profit_calc"] = (
        work["gross_profit_calc"]
        - work["shipping_cost_inr"].fillna(0.0)
        - work["operating_expense_inr"].fillna(0.0)
    )

    grouped = work.groupby("category", as_index=False).agg(
        revenue=("revenue_inr", "sum"),
        cogs=("cogs_inr", "sum"),
        gross_profit=("gross_profit_calc", "sum"),
        net_profit=("net_profit_calc", "sum"),
        orders=("order_id", "nunique"),
        units_sold=("quantity", "sum"),
    )

    total_rev = float(grouped["revenue"].sum())
    rows: list[dict[str, Any]] = []
    for _, row in grouped.iterrows():
        rev = safe_round(row["revenue"], 2)
        gp = safe_round(row["gross_profit"], 2)
        np_val = safe_round(row["net_profit"], 2)
        rows.append(
            {
                "category": str(row["category"]),
                "revenue": rev,
                "cogs": safe_round(row["cogs"], 2),
                "gross_profit": gp,
                "net_profit": np_val,
                "gross_margin_pct": safe_pct(gp, rev, decimals=2),
                "net_margin_pct": safe_pct(np_val, rev, decimals=2),
                "orders": safe_int(row["orders"]),
                "units_sold": safe_int(row["units_sold"]),
                "revenue_share_pct": safe_pct(rev, total_rev, decimals=2),
            }
        )

    rows.sort(key=lambda item: (-float(item["revenue"]), item["category"]))
    return rows
