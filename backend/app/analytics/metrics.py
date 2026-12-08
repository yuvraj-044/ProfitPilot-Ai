"""Core executive business KPI and period comparison calculations."""

from datetime import timedelta
from typing import Any

import pandas as pd

from app.analytics.filters import AnalyticsFilterParams, validate_and_apply_filters
from app.analytics.formatting import safe_divide, safe_int, safe_pct, safe_round
from app.analytics.preparation import validate_required_columns

CORE_METRICS_REQUIRED_COLUMNS: tuple[str, ...] = (
    "order_id",
    "revenue_inr",
    "cogs_inr",
    "shipping_cost_inr",
    "operating_expense_inr",
    "discount_amount_inr",
    "discount_pct",
    "quantity",
)


def calculate_executive_metrics(df: pd.DataFrame) -> dict[str, Any]:
    """Calculate financial, sales, and per-order KPIs deterministically from prepared DataFrame."""
    validate_required_columns(df, CORE_METRICS_REQUIRED_COLUMNS, "executive metrics")

    if df.empty:
        return {
            "row_count": 0,
            "total_revenue": 0.0,
            "total_cogs": 0.0,
            "gross_profit": 0.0,
            "shipping_costs": 0.0,
            "operating_expenses": 0.0,
            "net_profit": 0.0,
            "gross_profit_margin_pct": 0.0,
            "net_profit_margin_pct": 0.0,
            "total_discount_amount": 0.0,
            "average_discount_pct": 0.0,
            "total_orders": 0,
            "total_units_sold": 0,
            "average_order_value": 0.0,
            "average_selling_price": 0.0,
            "number_of_products": 0,
            "number_of_customers": 0,
            "number_of_regions": 0,
            "revenue_per_order": 0.0,
            "gross_profit_per_order": 0.0,
            "net_profit_per_order": 0.0,
        }

    revenue = safe_round(df["revenue_inr"].sum(skipna=True), 2)
    cogs = safe_round(df["cogs_inr"].sum(skipna=True), 2)
    gross_profit = safe_round(revenue - cogs, 2)
    shipping_costs = safe_round(df["shipping_cost_inr"].sum(skipna=True), 2)
    operating_expenses = safe_round(df["operating_expense_inr"].sum(skipna=True), 2)
    net_profit = safe_round(gross_profit - shipping_costs - operating_expenses, 2)

    total_discount_amount = safe_round(df["discount_amount_inr"].sum(skipna=True), 2)
    discount_series = df["discount_pct"].dropna()
    average_discount_pct = (
        safe_round(discount_series.mean(), 2) if not discount_series.empty else 0.0
    )

    total_orders = safe_int(df["order_id"].dropna().nunique())
    total_units_sold = safe_int(df["quantity"].sum(skipna=True))

    gross_margin_pct = safe_pct(gross_profit, revenue, decimals=2)
    net_margin_pct = safe_pct(net_profit, revenue, decimals=2)
    avg_order_value = safe_divide(revenue, total_orders, decimals=2)
    avg_selling_price = safe_divide(revenue, total_units_sold, decimals=2)

    num_products = (
        safe_int(df["product_id"].dropna().nunique())
        if "product_id" in df.columns
        else 0
    )
    num_customers = (
        safe_int(df["customer_id"].dropna().nunique())
        if "customer_id" in df.columns
        else 0
    )
    num_regions = (
        safe_int(df["region"].dropna().nunique())
        if "region" in df.columns
        else 0
    )

    return {
        "row_count": len(df),
        "total_revenue": revenue,
        "total_cogs": cogs,
        "gross_profit": gross_profit,
        "shipping_costs": shipping_costs,
        "operating_expenses": operating_expenses,
        "net_profit": net_profit,
        "gross_profit_margin_pct": gross_margin_pct,
        "net_profit_margin_pct": net_margin_pct,
        "total_discount_amount": total_discount_amount,
        "average_discount_pct": average_discount_pct,
        "total_orders": total_orders,
        "total_units_sold": total_units_sold,
        "average_order_value": avg_order_value,
        "average_selling_price": avg_selling_price,
        "number_of_products": num_products,
        "number_of_customers": num_customers,
        "number_of_regions": num_regions,
        "revenue_per_order": avg_order_value,
        "gross_profit_per_order": safe_divide(gross_profit, total_orders, decimals=2),
        "net_profit_per_order": safe_divide(net_profit, total_orders, decimals=2),
    }


def _pct_change_safe(current_val: float, previous_val: float) -> float | None:
    """Return percentage delta or None when baseline is zero or negative."""
    if previous_val <= 0.0:
        return None
    return safe_round(((current_val - previous_val) / previous_val) * 100.0, 2)


def compute_period_comparison(
    prepared_df: pd.DataFrame,
    filters: AnalyticsFilterParams,
) -> dict[str, Any]:
    """Compare current filtered period against an equal-length preceding period."""
    if "order_date" not in prepared_df.columns or prepared_df["order_date"].dropna().empty:
        return {
            "available": False,
            "methodology": "Period comparison unavailable without valid order_date values.",
        }

    # Apply non-date filters first so both periods share identical segment/region scope
    non_date_filters = AnalyticsFilterParams(
        region=filters.region,
        city=filters.city,
        category=filters.category,
        product=filters.product,
        sales_channel=filters.sales_channel,
        customer_segment=filters.customer_segment,
        payment_method=filters.payment_method,
        marketing_campaign=filters.marketing_campaign,
    )
    scoped_df, _, _ = validate_and_apply_filters(prepared_df, non_date_filters)
    valid_dates = scoped_df["order_date"].dropna()
    if valid_dates.empty:
        return {
            "available": False,
            "methodology": "No dated records exist for the selected non-date filters.",
        }

    min_dt = valid_dates.min().date()
    max_dt = valid_dates.max().date()

    if filters.start_date is not None and filters.end_date is not None:
        cur_start = filters.start_date
        cur_end = filters.end_date
        span_days = (cur_end - cur_start).days + 1
        prev_end = cur_start - timedelta(days=1)
        prev_start = prev_end - timedelta(days=span_days - 1)
        methodology = (
            f"Equal-length preceding window ({span_days} days): "
            f"{prev_start.isoformat()}..{prev_end.isoformat()} vs {cur_start.isoformat()}..{cur_end.isoformat()}."
        )
    else:
        total_days = (max_dt - min_dt).days + 1
        if total_days < 2:
            return {
                "available": False,
                "methodology": "Dataset spans fewer than 2 days; prior-period comparison requires >= 2 days.",
            }
        half_days = total_days // 2
        prev_start = min_dt
        prev_end = min_dt + timedelta(days=half_days - 1)
        cur_start = prev_end + timedelta(days=1)
        cur_end = max_dt
        methodology = (
            f"Second-half vs first-half comparison across active date span: "
            f"{prev_start.isoformat()}..{prev_end.isoformat()} vs {cur_start.isoformat()}..{cur_end.isoformat()}."
        )

    cur_mask = (scoped_df["order_date"] >= pd.Timestamp(cur_start)) & (
        scoped_df["order_date"] <= pd.Timestamp(cur_end)
    )
    prev_mask = (scoped_df["order_date"] >= pd.Timestamp(prev_start)) & (
        scoped_df["order_date"] <= pd.Timestamp(prev_end)
    )
    cur_df = scoped_df.loc[cur_mask]
    prev_df = scoped_df.loc[prev_mask]

    cur_metrics = calculate_executive_metrics(cur_df)
    prev_metrics = calculate_executive_metrics(prev_df)

    incomplete_warning: str | None = None
    if prev_df.empty:
        incomplete_warning = (
            "No records exist in the preceding comparison window; percentage change is omitted."
        )
    elif prev_start < min_dt:
        incomplete_warning = (
            "Preceding comparison window extends before earliest dataset date; baseline period is partial."
        )

    deltas: dict[str, dict[str, float | None]] = {}
    for key in ("total_revenue", "gross_profit", "net_profit", "total_orders"):
        c_val = float(cur_metrics[key])
        p_val = float(prev_metrics[key])
        deltas[key] = {
            "current": safe_round(c_val, 2),
            "previous": safe_round(p_val, 2),
            "absolute_delta": safe_round(c_val - p_val, 2),
            "pct_delta": _pct_change_safe(c_val, p_val),
        }

    return {
        "available": not prev_df.empty,
        "current_period": {"start": cur_start.isoformat(), "end": cur_end.isoformat()},
        "previous_period": {"start": prev_start.isoformat(), "end": prev_end.isoformat()},
        "incomplete_period_warning": incomplete_warning,
        "deltas": deltas,
        "methodology": methodology,
    }
