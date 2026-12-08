"""Sales trends, channel mix, and payment method analytics."""

from typing import Any, Literal

import pandas as pd

from app.analytics.formatting import safe_int, safe_pct, safe_round
from app.analytics.metrics import calculate_executive_metrics
from app.analytics.preparation import validate_required_columns


def compute_sales_summary(df: pd.DataFrame) -> dict[str, Any]:
    """Compute high-level sales KPIs from filtered active dataset."""
    metrics = calculate_executive_metrics(df)
    return {
        "total_revenue": metrics["total_revenue"],
        "total_orders": metrics["total_orders"],
        "total_units_sold": metrics["total_units_sold"],
        "average_order_value": metrics["average_order_value"],
        "average_selling_price": metrics["average_selling_price"],
        "average_discount_pct": metrics["average_discount_pct"],
        "total_discount_amount": metrics["total_discount_amount"],
        "number_of_products": metrics["number_of_products"],
        "number_of_customers": metrics["number_of_customers"],
        "number_of_regions": metrics["number_of_regions"],
    }


def compute_sales_trends(
    df: pd.DataFrame,
    *,
    granularity: Literal["daily", "weekly", "monthly", "quarterly"] = "monthly",
) -> tuple[list[dict[str, Any]], int]:
    """Aggregate revenue, profit, orders, and units over time at requested granularity."""
    validate_required_columns(
        df,
        (
            "order_date",
            "order_id",
            "quantity",
            "revenue_inr",
            "cogs_inr",
            "shipping_cost_inr",
            "operating_expense_inr",
        ),
        "sales trends",
    )
    if df.empty:
        return [], 0

    excluded_missing_dates = int(df["order_date"].isna().sum())
    work = df.dropna(subset=["order_date"]).copy()
    if work.empty:
        return [], excluded_missing_dates

    work["gross_profit_calc"] = work["revenue_inr"].fillna(0.0) - work["cogs_inr"].fillna(0.0)
    work["net_profit_calc"] = (
        work["gross_profit_calc"]
        - work["shipping_cost_inr"].fillna(0.0)
        - work["operating_expense_inr"].fillna(0.0)
    )

    if granularity == "daily":
        work["_sort_key"] = work["order_date"].dt.floor("D")
        work["_period"] = work["order_date"].dt.strftime("%Y-%m-%d")
    elif granularity == "weekly":
        week_start = work["order_date"].dt.to_period("W-SUN").apply(lambda p: p.start_time)
        work["_sort_key"] = week_start
        work["_period"] = week_start.dt.strftime("%Y-%m-%d")
    elif granularity == "quarterly":
        quarter_period = work["order_date"].dt.to_period("Q")
        work["_sort_key"] = quarter_period.apply(lambda p: p.start_time)
        work["_period"] = quarter_period.astype(str)
    else:
        month_period = work["order_date"].dt.to_period("M")
        work["_sort_key"] = month_period.apply(lambda p: p.start_time)
        work["_period"] = work["order_date"].dt.strftime("%Y-%m")

    grouped = (
        work.groupby(["_sort_key", "_period"], as_index=False)
        .agg(
            revenue=("revenue_inr", "sum"),
            gross_profit=("gross_profit_calc", "sum"),
            net_profit=("net_profit_calc", "sum"),
            orders=("order_id", "nunique"),
            units_sold=("quantity", "sum"),
        )
        .sort_values("_sort_key")
    )

    series = [
        {
            "period": str(row["_period"]),
            "revenue": safe_round(row["revenue"], 2),
            "gross_profit": safe_round(row["gross_profit"], 2),
            "net_profit": safe_round(row["net_profit"], 2),
            "orders": safe_int(row["orders"]),
            "units_sold": safe_int(row["units_sold"]),
        }
        for _, row in grouped.iterrows()
    ]
    return series, excluded_missing_dates


def compute_channel_performance(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Aggregate revenue, profit, orders, and contribution % by sales channel."""
    validate_required_columns(
        df,
        (
            "sales_channel",
            "order_id",
            "revenue_inr",
            "cogs_inr",
            "shipping_cost_inr",
            "operating_expense_inr",
        ),
        "sales channel analytics",
    )
    if df.empty:
        return []

    work = df.dropna(subset=["sales_channel"]).copy()
    if work.empty:
        return []

    work["gross_profit_calc"] = work["revenue_inr"].fillna(0.0) - work["cogs_inr"].fillna(0.0)
    work["net_profit_calc"] = (
        work["gross_profit_calc"]
        - work["shipping_cost_inr"].fillna(0.0)
        - work["operating_expense_inr"].fillna(0.0)
    )

    grouped = work.groupby("sales_channel", as_index=False).agg(
        revenue=("revenue_inr", "sum"),
        gross_profit=("gross_profit_calc", "sum"),
        net_profit=("net_profit_calc", "sum"),
        orders=("order_id", "nunique"),
    )

    total_rev = float(grouped["revenue"].sum())
    rows: list[dict[str, Any]] = []
    for _, row in grouped.iterrows():
        rev = safe_round(row["revenue"], 2)
        np_val = safe_round(row["net_profit"], 2)
        rows.append(
            {
                "sales_channel": str(row["sales_channel"]),
                "revenue": rev,
                "gross_profit": safe_round(row["gross_profit"], 2),
                "net_profit": np_val,
                "net_margin_pct": safe_pct(np_val, rev, decimals=2),
                "orders": safe_int(row["orders"]),
                "revenue_share_pct": safe_pct(rev, total_rev, decimals=2),
            }
        )

    rows.sort(key=lambda item: (-float(item["revenue"]), item["sales_channel"]))
    return rows


def compute_payment_analysis(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Aggregate revenue, order counts, and distribution % by payment method."""
    validate_required_columns(
        df,
        ("payment_method", "order_id", "revenue_inr"),
        "payment analytics",
    )
    if df.empty:
        return []

    work = df.dropna(subset=["payment_method"]).copy()
    if work.empty:
        return []

    grouped = work.groupby("payment_method", as_index=False).agg(
        revenue=("revenue_inr", "sum"),
        orders=("order_id", "nunique"),
    )

    total_rev = float(grouped["revenue"].sum())
    total_orders = int(grouped["orders"].sum())
    rows: list[dict[str, Any]] = []
    for _, row in grouped.iterrows():
        rev = safe_round(row["revenue"], 2)
        orders = safe_int(row["orders"])
        rows.append(
            {
                "payment_method": str(row["payment_method"]),
                "revenue": rev,
                "orders": orders,
                "revenue_share_pct": safe_pct(rev, total_rev, decimals=2),
                "order_share_pct": safe_pct(orders, total_orders, decimals=2),
            }
        )

    rows.sort(key=lambda item: (-float(item["revenue"]), item["payment_method"]))
    return rows
