"""Customer intelligence analytics: summary metrics, segment mix, and top customers."""

from typing import Any

import pandas as pd

from app.analytics.formatting import safe_divide, safe_int, safe_pct, safe_round
from app.analytics.preparation import validate_required_columns

CUSTOMER_REQUIRED_COLUMNS: tuple[str, ...] = (
    "customer_id",
    "customer_segment",
    "order_id",
    "order_date",
    "quantity",
    "revenue_inr",
    "cogs_inr",
    "shipping_cost_inr",
    "operating_expense_inr",
)

CUSTOMER_METHODOLOGY_NOTE = (
    "Repeat customers are defined as unique customer_id values with more than one distinct "
    "order_id in the current filtered scope. Customer recency is measured relative to the "
    "latest order_date present in the filtered dataset; no predictive churn or lifetime value "
    "models are inferred in Phase 5."
)


def _prepare_customer_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    validate_required_columns(df, CUSTOMER_REQUIRED_COLUMNS, "customer analytics")
    missing_customer_ids = int(df["customer_id"].isna().sum())
    work = df.dropna(subset=["customer_id"]).copy()
    if work.empty:
        return work, missing_customer_ids

    work["gross_profit_calc"] = work["revenue_inr"].fillna(0.0) - work["cogs_inr"].fillna(0.0)
    work["net_profit_calc"] = (
        work["gross_profit_calc"]
        - work["shipping_cost_inr"].fillna(0.0)
        - work["operating_expense_inr"].fillna(0.0)
    )
    return work, missing_customer_ids


def compute_customer_summary(df: pd.DataFrame) -> dict[str, Any]:
    """Calculate customer base summary metrics, repeat rates, and dataset reference date."""
    work, missing_customer_ids = _prepare_customer_frame(df)
    if work.empty:
        return {
            "total_customers": 0,
            "repeat_customers": 0,
            "one_time_customers": 0,
            "repeat_customer_rate_pct": 0.0,
            "total_orders": 0,
            "total_revenue": 0.0,
            "total_net_profit": 0.0,
            "revenue_per_customer": 0.0,
            "orders_per_customer": 0.0,
            "reference_date": None,
            "missing_customer_id_records": missing_customer_ids,
            "methodology": CUSTOMER_METHODOLOGY_NOTE,
        }

    orders_per_customer_series = work.groupby("customer_id")["order_id"].nunique()
    total_customers = len(orders_per_customer_series)
    repeat_customers = int((orders_per_customer_series > 1).sum())
    one_time_customers = total_customers - repeat_customers

    total_orders = safe_int(work["order_id"].dropna().nunique())
    total_revenue = safe_round(work["revenue_inr"].sum(skipna=True), 2)
    total_net_profit = safe_round(work["net_profit_calc"].sum(skipna=True), 2)

    valid_dates = work["order_date"].dropna()
    reference_date = valid_dates.max().strftime("%Y-%m-%d") if not valid_dates.empty else None

    return {
        "total_customers": total_customers,
        "repeat_customers": repeat_customers,
        "one_time_customers": one_time_customers,
        "repeat_customer_rate_pct": safe_pct(repeat_customers, total_customers, decimals=2),
        "total_orders": total_orders,
        "total_revenue": total_revenue,
        "total_net_profit": total_net_profit,
        "revenue_per_customer": safe_divide(total_revenue, total_customers, decimals=2),
        "orders_per_customer": safe_divide(total_orders, total_customers, decimals=2),
        "reference_date": reference_date,
        "missing_customer_id_records": missing_customer_ids,
        "methodology": CUSTOMER_METHODOLOGY_NOTE,
    }


def compute_customer_segments(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Aggregate revenue, orders, net profit, and repeat behavior by customer segment."""
    work, _ = _prepare_customer_frame(df)
    if work.empty:
        return []

    work["segment_label"] = work["customer_segment"].fillna("Unspecified Segment")
    grouped = work.groupby("segment_label", dropna=False, as_index=False).agg(
        customers=("customer_id", "nunique"),
        orders=("order_id", "nunique"),
        units_sold=("quantity", "sum"),
        revenue=("revenue_inr", "sum"),
        gross_profit=("gross_profit_calc", "sum"),
        net_profit=("net_profit_calc", "sum"),
    )

    cust_orders = (
        work.groupby(["segment_label", "customer_id"], dropna=False)["order_id"]
        .nunique()
        .reset_index(name="order_count")
    )
    repeat_by_seg = (
        cust_orders.assign(is_repeat=cust_orders["order_count"] > 1)
        .groupby("segment_label", dropna=False)["is_repeat"]
        .sum()
        .to_dict()
    )

    total_revenue = float(grouped["revenue"].sum())
    rows: list[dict[str, Any]] = []
    for _, row in grouped.iterrows():
        segment = str(row["segment_label"])
        customers = safe_int(row["customers"])
        orders = safe_int(row["orders"])
        revenue = safe_round(row["revenue"], 2)
        gross_profit = safe_round(row["gross_profit"], 2)
        net_profit = safe_round(row["net_profit"], 2)
        repeat_count = safe_int(repeat_by_seg.get(segment, 0))
        rows.append(
            {
                "customer_segment": segment,
                "customers": customers,
                "repeat_customers": repeat_count,
                "repeat_rate_pct": safe_pct(repeat_count, customers, decimals=2),
                "orders": orders,
                "units_sold": safe_int(row["units_sold"]),
                "revenue": revenue,
                "gross_profit": gross_profit,
                "net_profit": net_profit,
                "net_margin_pct": safe_pct(net_profit, revenue, decimals=2),
                "average_order_value": safe_divide(revenue, orders, decimals=2),
                "revenue_per_customer": safe_divide(revenue, customers, decimals=2),
                "revenue_share_pct": safe_pct(revenue, total_revenue, decimals=2),
            }
        )

    rows.sort(key=lambda item: (-item["revenue"], item["customer_segment"]))
    return rows


def compute_top_customers(df: pd.DataFrame, *, limit: int = 20) -> tuple[list[dict[str, Any]], str | None]:
    """Return top customers ranked by revenue along with recency vs dataset reference date."""
    work, _ = _prepare_customer_frame(df)
    if work.empty:
        return [], None

    valid_dates = work["order_date"].dropna()
    reference_ts = valid_dates.max() if not valid_dates.empty else None
    reference_date = reference_ts.strftime("%Y-%m-%d") if reference_ts is not None else None

    agg_spec: dict[str, tuple[str, Any]] = {
        "orders": ("order_id", "nunique"),
        "units_sold": ("quantity", "sum"),
        "revenue": ("revenue_inr", "sum"),
        "gross_profit": ("gross_profit_calc", "sum"),
        "net_profit": ("net_profit_calc", "sum"),
        "last_order_ts": ("order_date", "max"),
        "customer_segment": ("customer_segment", "first"),
    }
    if "region" in work.columns:
        agg_spec["region"] = ("region", "first")

    grouped = work.groupby("customer_id", dropna=False, as_index=False).agg(**agg_spec)

    rows: list[dict[str, Any]] = []
    for _, row in grouped.iterrows():
        orders = safe_int(row["orders"])
        revenue = safe_round(row["revenue"], 2)
        gross_profit = safe_round(row["gross_profit"], 2)
        net_profit = safe_round(row["net_profit"], 2)
        last_ts = row["last_order_ts"]
        if pd.notna(last_ts) and reference_ts is not None:
            last_order_str = last_ts.strftime("%Y-%m-%d")
            days_since = int((reference_ts - last_ts).days)
        else:
            last_order_str = None
            days_since = None

        rows.append(
            {
                "customer_id": str(row["customer_id"]),
                "customer_segment": (
                    str(row["customer_segment"]) if pd.notna(row["customer_segment"]) else None
                ),
                "region": str(row["region"]) if "region" in row and pd.notna(row["region"]) else None,
                "orders": orders,
                "units_sold": safe_int(row["units_sold"]),
                "revenue": revenue,
                "gross_profit": gross_profit,
                "net_profit": net_profit,
                "average_order_value": safe_divide(revenue, orders, decimals=2),
                "is_repeat_customer": orders > 1,
                "last_order_date": last_order_str,
                "days_since_last_order": days_since,
            }
        )

    rows.sort(key=lambda item: (-item["revenue"], -item["orders"], item["customer_id"]))
    if limit is not None and limit > 0:
        rows = rows[:limit]
    return rows, reference_date
