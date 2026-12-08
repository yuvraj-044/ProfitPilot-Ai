"""Financial performance, profitability trends, expense breakdown, and discount analysis."""

from typing import Any, Literal

import pandas as pd

from app.analytics.formatting import safe_int, safe_pct, safe_round
from app.analytics.metrics import calculate_executive_metrics
from app.analytics.preparation import validate_required_columns
from app.analytics.products import compute_category_performance
from app.analytics.regions import compute_regional_performance


def compute_finance_summary(df: pd.DataFrame) -> dict[str, Any]:
    """Compute full P&L summary, margins, and profit breakdowns by category and region."""
    metrics = calculate_executive_metrics(df)
    by_category = compute_category_performance(df)
    regional = compute_regional_performance(df)

    return {
        "kpis": {
            "revenue": metrics["total_revenue"],
            "cogs": metrics["total_cogs"],
            "gross_profit": metrics["gross_profit"],
            "shipping_expenses": metrics["shipping_costs"],
            "operating_expenses": metrics["operating_expenses"],
            "net_profit": metrics["net_profit"],
            "gross_profit_margin_pct": metrics["gross_profit_margin_pct"],
            "net_profit_margin_pct": metrics["net_profit_margin_pct"],
            "discount_amount": metrics["total_discount_amount"],
            "average_discount_pct": metrics["average_discount_pct"],
            "profit_per_order": metrics["net_profit_per_order"],
            "revenue_per_order": metrics["revenue_per_order"],
        },
        "revenue_vs_cogs": {
            "revenue": metrics["total_revenue"],
            "cogs": metrics["total_cogs"],
            "gross_profit": metrics["gross_profit"],
        },
        "profit_by_category": by_category,
        "profit_by_region": regional["regions"],
        "disclaimer": (
            "Operational dataset aggregations only; not audited financial statements."
        ),
    }


def compute_finance_trends(
    df: pd.DataFrame,
    *,
    granularity: Literal["daily", "weekly", "monthly", "quarterly"] = "monthly",
) -> tuple[list[dict[str, Any]], int]:
    """Aggregate Revenue, COGS, Gross Profit, Expenses, Net Profit, and Margins over time."""
    validate_required_columns(
        df,
        (
            "order_date",
            "revenue_inr",
            "cogs_inr",
            "shipping_cost_inr",
            "operating_expense_inr",
        ),
        "finance trends",
    )
    if df.empty:
        return [], 0

    excluded = int(df["order_date"].isna().sum())
    work = df.dropna(subset=["order_date"]).copy()
    if work.empty:
        return [], excluded

    if granularity == "daily":
        work["_sort_key"] = work["order_date"].dt.floor("D")
        work["_period"] = work["order_date"].dt.strftime("%Y-%m-%d")
    elif granularity == "weekly":
        week_start = work["order_date"].dt.to_period("W-SUN").apply(lambda p: p.start_time)
        work["_sort_key"] = week_start
        work["_period"] = week_start.dt.strftime("%Y-%m-%d")
    elif granularity == "quarterly":
        qp = work["order_date"].dt.to_period("Q")
        work["_sort_key"] = qp.apply(lambda p: p.start_time)
        work["_period"] = qp.astype(str)
    else:
        mp = work["order_date"].dt.to_period("M")
        work["_sort_key"] = mp.apply(lambda p: p.start_time)
        work["_period"] = work["order_date"].dt.strftime("%Y-%m")

    grouped = (
        work.groupby(["_sort_key", "_period"], as_index=False)
        .agg(
            revenue=("revenue_inr", "sum"),
            cogs=("cogs_inr", "sum"),
            shipping_cost=("shipping_cost_inr", "sum"),
            operating_expense=("operating_expense_inr", "sum"),
        )
        .sort_values("_sort_key")
    )

    rows: list[dict[str, Any]] = []
    for _, row in grouped.iterrows():
        rev = safe_round(row["revenue"], 2)
        cogs = safe_round(row["cogs"], 2)
        gp = safe_round(rev - cogs, 2)
        ship = safe_round(row["shipping_cost"], 2)
        opex = safe_round(row["operating_expense"], 2)
        np_val = safe_round(gp - ship - opex, 2)
        rows.append(
            {
                "period": str(row["_period"]),
                "revenue": rev,
                "cogs": cogs,
                "gross_profit": gp,
                "shipping_cost": ship,
                "operating_expense": opex,
                "net_profit": np_val,
                "gross_margin_pct": safe_pct(gp, rev, decimals=2),
                "net_margin_pct": safe_pct(np_val, rev, decimals=2),
            }
        )
    return rows, excluded


def compute_expense_breakdown(df: pd.DataFrame) -> dict[str, Any]:
    """Break down COGS, shipping costs, and operating expenses relative to revenue."""
    metrics = calculate_executive_metrics(df)
    rev = metrics["total_revenue"]
    cogs = metrics["total_cogs"]
    ship = metrics["shipping_costs"]
    opex = metrics["operating_expenses"]
    total_costs = safe_round(cogs + ship + opex, 2)

    items = [
        {
            "component": "COGS",
            "amount": cogs,
            "pct_of_revenue": safe_pct(cogs, rev, decimals=2),
            "pct_of_total_costs": safe_pct(cogs, total_costs, decimals=2),
        },
        {
            "component": "Shipping Cost",
            "amount": ship,
            "pct_of_revenue": safe_pct(ship, rev, decimals=2),
            "pct_of_total_costs": safe_pct(ship, total_costs, decimals=2),
        },
        {
            "component": "Operating Expense",
            "amount": opex,
            "pct_of_revenue": safe_pct(opex, rev, decimals=2),
            "pct_of_total_costs": safe_pct(opex, total_costs, decimals=2),
        },
    ]

    return {
        "total_revenue": rev,
        "total_costs": total_costs,
        "net_profit": metrics["net_profit"],
        "breakdown": items,
    }


def compute_discount_analysis(
    df: pd.DataFrame, *, threshold_pct: float = 15.0
) -> dict[str, Any]:
    """Analyze discount amounts, percentages, revenue after discounts, and threshold buckets."""
    validate_required_columns(
        df,
        (
            "order_id",
            "discount_pct",
            "discount_amount_inr",
            "revenue_inr",
            "cogs_inr",
            "shipping_cost_inr",
            "operating_expense_inr",
        ),
        "discount analysis",
    )
    if df.empty:
        return {
            "threshold_pct": threshold_pct,
            "total_discount_amount": 0.0,
            "average_discount_pct": 0.0,
            "revenue_after_discounts": 0.0,
            "gross_revenue_before_discounts": 0.0,
            "discount_share_of_gross_revenue_pct": 0.0,
            "discounted_orders": 0,
            "zero_discount_orders": 0,
            "buckets": [],
            "methodology": "No records available for discount analysis.",
        }

    work = df.copy()
    work["gross_profit_calc"] = work["revenue_inr"].fillna(0.0) - work["cogs_inr"].fillna(0.0)
    work["net_profit_calc"] = (
        work["gross_profit_calc"]
        - work["shipping_cost_inr"].fillna(0.0)
        - work["operating_expense_inr"].fillna(0.0)
    )

    total_disc = safe_round(work["discount_amount_inr"].sum(skipna=True), 2)
    rev_after_disc = safe_round(work["revenue_inr"].sum(skipna=True), 2)
    gross_before_disc = safe_round(rev_after_disc + total_disc, 2)
    valid_pct = work["discount_pct"].dropna()
    avg_disc_pct = safe_round(valid_pct.mean(), 2) if not valid_pct.empty else 0.0

    disc_orders = safe_int(
        work.loc[work["discount_pct"].fillna(0.0) > 0, "order_id"].dropna().nunique()
    )
    zero_disc_orders = safe_int(
        work.loc[work["discount_pct"].fillna(0.0) == 0, "order_id"].dropna().nunique()
    )

    buckets_spec = [
        ("No Discount (0%)", work["discount_pct"] == 0),
        (
            f"Low/Standard Discount (>0% to <{threshold_pct:g}%)",
            (work["discount_pct"] > 0) & (work["discount_pct"] < threshold_pct),
        ),
        (
            f"High Discount (>={threshold_pct:g}%)",
            work["discount_pct"] >= threshold_pct,
        ),
    ]

    buckets: list[dict[str, Any]] = []
    for label, mask in buckets_spec:
        sub = work.loc[mask]
        b_rev = safe_round(sub["revenue_inr"].sum(skipna=True), 2)
        b_disc = safe_round(sub["discount_amount_inr"].sum(skipna=True), 2)
        b_np = safe_round(sub["net_profit_calc"].sum(skipna=True), 2)
        b_pct = sub["discount_pct"].dropna()
        buckets.append(
            {
                "bucket": label,
                "orders": safe_int(sub["order_id"].dropna().nunique()),
                "revenue_after_discounts": b_rev,
                "discount_amount": b_disc,
                "average_discount_pct": safe_round(b_pct.mean(), 2)
                if not b_pct.empty
                else 0.0,
                "net_profit": b_np,
                "net_margin_pct": safe_pct(b_np, b_rev, decimals=2),
            }
        )

    return {
        "threshold_pct": threshold_pct,
        "total_discount_amount": total_disc,
        "average_discount_pct": avg_disc_pct,
        "revenue_after_discounts": rev_after_disc,
        "gross_revenue_before_discounts": gross_before_disc,
        "discount_share_of_gross_revenue_pct": safe_pct(
            total_disc, gross_before_disc, decimals=2
        ),
        "discounted_orders": disc_orders,
        "zero_discount_orders": zero_disc_orders,
        "buckets": buckets,
        "methodology": (
            "Compares discount_amount_inr, discount_pct, and revenue_inr across discount tiers. "
            "Differences across high- and low-discount buckets reflect observational association only, not causal proof."
        ),
    }
