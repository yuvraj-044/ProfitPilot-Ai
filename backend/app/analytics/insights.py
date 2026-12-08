"""Deterministic rule-based business insights generator (non-LLM, Phase 5)."""

from dataclasses import dataclass
from typing import Any

import pandas as pd

from app.analytics.customers import compute_top_customers
from app.analytics.filters import AnalyticsFilterParams
from app.analytics.finance import compute_discount_analysis
from app.analytics.formatting import safe_pct, safe_round
from app.analytics.inventory import compute_reorder_alerts
from app.analytics.metrics import calculate_executive_metrics, compute_period_comparison
from app.analytics.products import (
    compute_category_performance,
    compute_product_performance,
)
from app.analytics.regions import compute_regional_performance


@dataclass(frozen=True)
class InsightThresholds:
    """Configurable thresholds for deterministic business insight rules."""

    period_shift_pct: float = 10.0
    category_concentration_pct: float = 35.0
    low_margin_pct: float = 15.0
    low_region_share_pct: float = 15.0
    product_margin_gap_pct: float = 8.0
    high_discount_share_pct: float = 8.0
    customer_concentration_pct: float = 15.0
    max_insights: int = 8


def generate_business_insights(
    prepared_df: pd.DataFrame,
    filtered_df: pd.DataFrame,
    filters: AnalyticsFilterParams,
    *,
    thresholds: InsightThresholds = InsightThresholds(),
) -> list[dict[str, Any]]:
    """Generate deterministic, observational, evidence-backed business insights."""
    if filtered_df.empty:
        return []

    insights: list[dict[str, Any]] = []
    exec_metrics = calculate_executive_metrics(filtered_df)
    total_revenue = exec_metrics["total_revenue"]
    overall_net_margin = exec_metrics["net_profit_margin_pct"]

    # 1. Period-over-period revenue / profit shift
    comparison = compute_period_comparison(prepared_df, filters)
    if comparison.get("available"):
        deltas = comparison.get("deltas", {})
        rev_delta = deltas.get("total_revenue", {})
        profit_delta = deltas.get("net_profit", {})
        rev_change = rev_delta.get("pct_delta")
        profit_change = profit_delta.get("pct_delta")
        if rev_change is not None and abs(rev_change) >= thresholds.period_shift_pct:
            direction = "increased" if rev_change > 0 else "decreased"
            severity = "positive" if rev_change > 0 else "warning"
            cur_period = comparison.get("current_period", {})
            insights.append(
                {
                    "id": "period-revenue-shift",
                    "category": "performance_trend",
                    "severity": severity,
                    "title": f"Revenue {direction} {abs(rev_change):.1f}% vs. prior period",
                    "summary": (
                        f"In the current window ({cur_period.get('start')} to "
                        f"{cur_period.get('end')}), revenue {direction} by "
                        f"{abs(rev_change):.1f}% and net profit shifted by "
                        f"{profit_change if profit_change is not None else 0.0:.1f}% relative to "
                        f"the prior comparable window."
                    ),
                    "metric_label": "Revenue delta",
                    "metric_value": f"{rev_change:+.1f}%",
                    "evidence": comparison,
                    "recommendation": "Review category and channel drivers behind the period change.",
                }
            )

    # 2. Category concentration
    categories = compute_category_performance(filtered_df)
    if categories:
        top_cat = categories[0]
        if top_cat["revenue_share_pct"] >= thresholds.category_concentration_pct:
            insights.append(
                {
                    "id": "category-concentration",
                    "category": "category_mix",
                    "severity": "info",
                    "title": f"{top_cat['category']} accounts for {top_cat['revenue_share_pct']:.1f}% of revenue",
                    "summary": (
                        f"Revenue is concentrated in {top_cat['category']}, contributing "
                        f"{top_cat['revenue_share_pct']:.1f}% of total revenue and "
                        f"{top_cat['net_margin_pct']:.1f}% net margin across {top_cat['orders']} orders."
                    ),
                    "metric_label": "Top category share",
                    "metric_value": f"{top_cat['revenue_share_pct']:.1f}%",
                    "evidence": top_cat,
                    "recommendation": "Monitor dependence on a single category and track secondary growth categories.",
                }
            )

        # 3. Low or negative net margin category
        weak_cats = [c for c in categories if c["net_margin_pct"] < thresholds.low_margin_pct]
        if weak_cats:
            lowest_cat = min(weak_cats, key=lambda item: item["net_margin_pct"])
            severity = "critical" if lowest_cat["net_margin_pct"] < 0 else "warning"
            insights.append(
                {
                    "id": "low-margin-category",
                    "category": "profitability",
                    "severity": severity,
                    "title": f"{lowest_cat['category']} trails at {lowest_cat['net_margin_pct']:.1f}% net margin",
                    "summary": (
                        f"{lowest_cat['category']} recorded a net margin of {lowest_cat['net_margin_pct']:.1f}%, "
                        f"below the {thresholds.low_margin_pct:.1f}% review threshold and company average "
                        f"({overall_net_margin:.1f}%)."
                    ),
                    "metric_label": "Category net margin",
                    "metric_value": f"{lowest_cat['net_margin_pct']:.1f}%",
                    "evidence": lowest_cat,
                    "recommendation": "Inspect COGS, shipping cost, and discount levels in this category.",
                }
            )

    # 4. Regional share imbalance
    regional = compute_regional_performance(filtered_df)
    regions = regional.get("regions", [])
    if len(regions) >= 2:
        bottom_region = min(regions, key=lambda item: item["revenue_share_pct"])
        if bottom_region["revenue_share_pct"] < thresholds.low_region_share_pct:
            insights.append(
                {
                    "id": "low-share-region",
                    "category": "regional_mix",
                    "severity": "info",
                    "title": f"{bottom_region['region']} contributes {bottom_region['revenue_share_pct']:.1f}% of revenue",
                    "summary": (
                        f"Across {len(regions)} active regions, {bottom_region['region']} represents "
                        f"the smallest revenue share ({bottom_region['revenue_share_pct']:.1f}%) across "
                        f"{bottom_region['orders']} orders."
                    ),
                    "metric_label": "Lowest regional share",
                    "metric_value": f"{bottom_region['revenue_share_pct']:.1f}%",
                    "evidence": bottom_region,
                    "recommendation": "Evaluate regional demand, channel coverage, and shipping economics.",
                }
            )

    # 5. High-revenue product with below-average net margin
    products = compute_product_performance(filtered_df, sort_by="revenue")
    if len(products) >= 3:
        top_rev_slice = products[: max(1, min(5, len(products) // 2))]
        margin_gap_candidates = [
            p
            for p in top_rev_slice
            if (overall_net_margin - p["net_margin_pct"]) >= thresholds.product_margin_gap_pct
        ]
        if margin_gap_candidates:
            target = min(margin_gap_candidates, key=lambda item: item["net_margin_pct"])
            insights.append(
                {
                    "id": "high-revenue-lower-margin-product",
                    "category": "product_margin",
                    "severity": "warning",
                    "title": f"High-revenue SKU {target['product_name']} has lower margin ({target['net_margin_pct']:.1f}%)",
                    "summary": (
                        f"{target['product_name']} ranks among top-revenue products ({target['revenue_share_pct']:.1f}% "
                        f"revenue share), yet its net margin ({target['net_margin_pct']:.1f}%) trails the "
                        f"filtered overall net margin ({overall_net_margin:.1f}%)."
                    ),
                    "metric_label": "Product net margin",
                    "metric_value": f"{target['net_margin_pct']:.1f}%",
                    "evidence": target,
                    "recommendation": "Review unit cost, discount incidence, and fulfillment expense on this SKU.",
                }
            )

    # 6. Discount magnitude relative to gross sales
    discount_data = compute_discount_analysis(filtered_df)
    gross_before_discount = discount_data.get("gross_revenue_before_discounts", 0.0)
    discount_amount = discount_data.get("total_discount_amount", 0.0)
    discount_of_gross_pct = discount_data.get("discount_share_of_gross_revenue_pct", 0.0)
    total_disc_orders = discount_data.get("discounted_orders", 0)
    total_zero_orders = discount_data.get("zero_discount_orders", 0)
    discounted_order_share_pct = safe_pct(
        total_disc_orders, total_disc_orders + total_zero_orders, decimals=2
    )
    if discount_of_gross_pct >= thresholds.high_discount_share_pct:
        insights.append(
            {
                "id": "discount-share-elevated",
                "category": "pricing_discounts",
                "severity": "warning",
                "title": f"Discounts equal {discount_of_gross_pct:.1f}% of gross sales before discounts",
                "summary": (
                    f"Total recorded discounts represent {discount_of_gross_pct:.1f}% of gross sales "
                    f"before discount, with an average discount rate of "
                    f"{discount_data['average_discount_pct']:.1f}% across discounted and non-discounted orders. "
                    f"Margin figures reflect observational associations rather than causal pricing elasticity."
                ),
                "metric_label": "Discount / gross sales",
                "metric_value": f"{discount_of_gross_pct:.1f}%",
                "evidence": {
                    "total_discount_amount": discount_amount,
                    "gross_revenue_before_discounts": gross_before_discount,
                    "average_discount_pct": discount_data["average_discount_pct"],
                    "discounted_order_share_pct": discounted_order_share_pct,
                },
                "recommendation": "Compare discounted vs. full-price cohorts to assess net margin trade-offs.",
            }
        )

    # 7. Snapshot reorder alerts
    reorder = compute_reorder_alerts(filtered_df, include_near_reorder=False)
    flagged_count = reorder["out_of_stock_count"] + reorder["below_reorder_count"]
    if flagged_count > 0:
        insights.append(
            {
                "id": "inventory-reorder-snapshot",
                "category": "inventory_snapshot",
                "severity": "critical" if reorder["out_of_stock_count"] > 0 else "warning",
                "title": f"{flagged_count} SKU(s) at or below reorder level in latest snapshots",
                "summary": (
                    f"Latest transaction snapshots show {reorder['out_of_stock_count']} product(s) at zero stock "
                    f"and {reorder['below_reorder_count']} product(s) at or below configured reorder_level. "
                    f"These values are snapshot-based indicators rather than live warehouse counts."
                ),
                "metric_label": "Flagged SKUs",
                "metric_value": str(flagged_count),
                "evidence": {
                    "out_of_stock_count": reorder["out_of_stock_count"],
                    "below_reorder_count": reorder["below_reorder_count"],
                    "top_flagged": reorder["alerts"][:3],
                },
                "recommendation": "Verify physical stock levels for flagged SKUs against current replenishment schedules.",
            }
        )

    # 8. Top customer revenue concentration
    top_customers, _ = compute_top_customers(filtered_df, limit=5)
    if top_customers and total_revenue > 0:
        top5_revenue = safe_round(sum(c["revenue"] for c in top_customers), 2)
        top5_share_pct = safe_pct(top5_revenue, total_revenue, decimals=2)
        if top5_share_pct >= thresholds.customer_concentration_pct:
            insights.append(
                {
                    "id": "customer-revenue-concentration",
                    "category": "customer_concentration",
                    "severity": "info",
                    "title": f"Top {len(top_customers)} customers generate {top5_share_pct:.1f}% of revenue",
                    "summary": (
                        f"The top {len(top_customers)} customer accounts generated {top5_share_pct:.1f}% "
                        f"of total revenue in the selected scope."
                    ),
                    "metric_label": "Top-5 customer share",
                    "metric_value": f"{top5_share_pct:.1f}%",
                    "evidence": {
                        "top_customer_count": len(top_customers),
                        "top_customers_revenue": top5_revenue,
                        "revenue_share_pct": top5_share_pct,
                    },
                    "recommendation": "Track retention and order cadence across key repeat customer accounts.",
                }
            )

    severity_priority = {"critical": 0, "warning": 1, "positive": 2, "info": 3}
    insights.sort(key=lambda item: (severity_priority.get(item["severity"], 9), item["id"]))
    return insights[: thresholds.max_insights]
