"""Operational and employee fulfillment allocation analytics."""

from typing import Any

import pandas as pd

from app.analytics.formatting import safe_divide, safe_int, safe_pct, safe_round
from app.analytics.preparation import validate_required_columns

OPERATIONS_REQUIRED_COLUMNS: tuple[str, ...] = (
    "employee_id",
    "employee_name",
    "order_id",
    "quantity",
    "revenue_inr",
    "cogs_inr",
    "shipping_cost_inr",
    "operating_expense_inr",
    "employee_hours_for_order",
)

OPERATIONS_METHODOLOGY_NOTE = (
    "employee_hours_for_order reflects illustrative simulated order-handling time; records with "
    "missing hours are excluded from recorded hour totals and illustrative revenue-per-hour "
    "ratios rather than imputed as zero. employee_monthly_sales_target_inr is a transaction-level "
    "attribute and is intentionally not summed as a monthly sales target."
)


def compute_operations_summary(df: pd.DataFrame) -> dict[str, Any]:
    """Compute operational order handling metrics and per-employee illustrative summaries."""
    validate_required_columns(df, OPERATIONS_REQUIRED_COLUMNS, "operations analytics")

    if df.empty:
        return {
            "total_employees": 0,
            "total_orders": 0,
            "total_units_sold": 0,
            "total_revenue": 0.0,
            "total_gross_profit": 0.0,
            "total_net_profit": 0.0,
            "total_recorded_hours": 0.0,
            "average_hours_per_order": 0.0,
            "illustrative_revenue_per_recorded_hour": 0.0,
            "missing_hours_records": 0,
            "missing_employee_records": 0,
            "methodology": OPERATIONS_METHODOLOGY_NOTE,
            "employees": [],
        }

    missing_hours_records = int(df["employee_hours_for_order"].isna().sum())
    missing_employee_records = int(df["employee_id"].isna().sum())

    work = df.dropna(subset=["employee_id"]).copy()
    if work.empty:
        return {
            "total_employees": 0,
            "total_orders": safe_int(df["order_id"].dropna().nunique()),
            "total_units_sold": safe_int(df["quantity"].sum(skipna=True)),
            "total_revenue": safe_round(df["revenue_inr"].sum(skipna=True), 2),
            "total_gross_profit": safe_round(
                (df["revenue_inr"].fillna(0.0) - df["cogs_inr"].fillna(0.0)).sum(), 2
            ),
            "total_net_profit": 0.0,
            "total_recorded_hours": 0.0,
            "average_hours_per_order": 0.0,
            "illustrative_revenue_per_recorded_hour": 0.0,
            "missing_hours_records": missing_hours_records,
            "missing_employee_records": missing_employee_records,
            "methodology": OPERATIONS_METHODOLOGY_NOTE,
            "employees": [],
        }

    work["gross_profit_calc"] = work["revenue_inr"].fillna(0.0) - work["cogs_inr"].fillna(0.0)
    work["net_profit_calc"] = (
        work["gross_profit_calc"]
        - work["shipping_cost_inr"].fillna(0.0)
        - work["operating_expense_inr"].fillna(0.0)
    )
    work["_has_hours"] = work["employee_hours_for_order"].notna()
    work["_rev_with_hours"] = work["revenue_inr"].where(work["_has_hours"], 0.0).fillna(0.0)

    grouped = work.groupby(["employee_id", "employee_name"], dropna=False, as_index=False).agg(
        orders=("order_id", "nunique"),
        units_sold=("quantity", "sum"),
        revenue=("revenue_inr", "sum"),
        gross_profit=("gross_profit_calc", "sum"),
        net_profit=("net_profit_calc", "sum"),
        recorded_hours=("employee_hours_for_order", "sum"),
        recorded_hour_records=("_has_hours", "sum"),
        revenue_with_hours=("_rev_with_hours", "sum"),
        total_records=("order_id", "count"),
    )

    total_employees = safe_int(work["employee_id"].dropna().nunique())
    total_orders = safe_int(work["order_id"].dropna().nunique())
    total_units_sold = safe_int(work["quantity"].sum(skipna=True))
    total_revenue = safe_round(work["revenue_inr"].sum(skipna=True), 2)
    total_gross_profit = safe_round(work["gross_profit_calc"].sum(skipna=True), 2)
    total_net_profit = safe_round(work["net_profit_calc"].sum(skipna=True), 2)

    recorded_hours_series = work["employee_hours_for_order"].dropna()
    total_recorded_hours = safe_round(recorded_hours_series.sum(), 2)
    orders_with_hours = safe_int(work.loc[work["_has_hours"], "order_id"].dropna().nunique())
    revenue_with_hours = safe_round(work.loc[work["_has_hours"], "revenue_inr"].sum(skipna=True), 2)

    employees: list[dict[str, Any]] = []
    for _, row in grouped.iterrows():
        orders = safe_int(row["orders"])
        rev = safe_round(row["revenue"], 2)
        gp = safe_round(row["gross_profit"], 2)
        np_val = safe_round(row["net_profit"], 2)
        rec_hours = safe_round(row["recorded_hours"], 2)
        rec_count = safe_int(row["recorded_hour_records"])
        tot_count = safe_int(row["total_records"])
        miss_hours = max(0, tot_count - rec_count)
        rev_hours = safe_round(row["revenue_with_hours"], 2)

        employees.append(
            {
                "employee_id": str(row["employee_id"]),
                "employee_name": (
                    str(row["employee_name"])
                    if pd.notna(row["employee_name"])
                    else str(row["employee_id"])
                ),
                "orders": orders,
                "units_sold": safe_int(row["units_sold"]),
                "revenue": rev,
                "gross_profit": gp,
                "net_profit": np_val,
                "net_margin_pct": safe_pct(np_val, rev, decimals=2),
                "recorded_hours": rec_hours,
                "missing_hours_records": miss_hours,
                "illustrative_revenue_per_hour": safe_divide(rev_hours, rec_hours, decimals=2),
                "revenue_share_pct": safe_pct(rev, total_revenue, decimals=2),
            }
        )

    employees.sort(key=lambda item: (-item["revenue"], -item["orders"], item["employee_id"]))

    return {
        "total_employees": total_employees,
        "total_orders": total_orders,
        "total_units_sold": total_units_sold,
        "total_revenue": total_revenue,
        "total_gross_profit": total_gross_profit,
        "total_net_profit": total_net_profit,
        "total_recorded_hours": total_recorded_hours,
        "average_hours_per_order": safe_divide(total_recorded_hours, orders_with_hours, decimals=2),
        "illustrative_revenue_per_recorded_hour": safe_divide(
            revenue_with_hours, total_recorded_hours, decimals=2
        ),
        "missing_hours_records": missing_hours_records,
        "missing_employee_records": missing_employee_records,
        "methodology": OPERATIONS_METHODOLOGY_NOTE,
        "employees": employees,
    }
