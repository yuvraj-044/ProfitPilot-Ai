"""Read-only Phase 5 Business Analytics tools wrapped for AI agents."""

from typing import Literal

from sqlalchemy.orm import Session

from app.agents.tools.tool_schemas import ToolEvidenceItem, ToolResult
from app.analytics.engine import BusinessAnalyticsEngine
from app.analytics.filters import AnalyticsFilterParams


def _date_range_label(filters: AnalyticsFilterParams) -> str:
    if filters.start_date and filters.end_date:
        return f"{filters.start_date.isoformat()} to {filters.end_date.isoformat()}"
    if filters.start_date:
        return f"from {filters.start_date.isoformat()}"
    if filters.end_date:
        return f"through {filters.end_date.isoformat()}"
    return "full_active_dataset_range"


def tool_get_business_overview(
    db: Session,
    filters: AnalyticsFilterParams,
    *,
    granularity: Literal["daily", "weekly", "monthly", "quarterly"] = "monthly",
) -> ToolResult:
    engine = BusinessAnalyticsEngine()
    res = engine.get_overview(db, filters, trend_granularity=granularity)
    m = res["metrics"]
    dr = _date_range_label(filters)
    ds_id = res["dataset_id"]
    af = res["applied_filters"]
    src = "Phase 5 Analytics Engine (get_overview)"
    evidence = [
        ToolEvidenceItem("Total Revenue", m["total_revenue"], "INR", ds_id, dr, af, src),
        ToolEvidenceItem("Total COGS", m["total_cogs"], "INR", ds_id, dr, af, src),
        ToolEvidenceItem("Gross Profit", m["gross_profit"], "INR", ds_id, dr, af, src),
        ToolEvidenceItem("Net Profit", m["net_profit"], "INR", ds_id, dr, af, src),
        ToolEvidenceItem("Gross Margin", m["gross_profit_margin_pct"], "%", ds_id, dr, af, src),
        ToolEvidenceItem("Net Margin", m["net_profit_margin_pct"], "%", ds_id, dr, af, src),
        ToolEvidenceItem("Total Orders", m["total_orders"], "orders", ds_id, dr, af, src),
        ToolEvidenceItem("Average Order Value", m["average_order_value"], "INR", ds_id, dr, af, src),
    ]
    return ToolResult(
        tool_name="get_business_overview",
        source=src,
        dataset_id=ds_id,
        dataset_name=res["dataset_name"],
        applied_filters=af,
        date_range=dr,
        data={
            "metrics": m,
            "period_comparison": res["period_comparison"],
            "top_categories": res["categories"][:5],
            "top_regions": res["regions"][:5],
            "top_products": res["top_products"][:5],
            "insights": res["insights"],
        },
        evidence_items=evidence,
        warnings=res["warnings"],
        limitations=[res["methodology"]] if res.get("methodology") else [],
    )


def tool_get_sales_summary(db: Session, filters: AnalyticsFilterParams) -> ToolResult:
    engine = BusinessAnalyticsEngine()
    res = engine.get_sales_summary(db, filters)
    s = res["summary"]
    dr = _date_range_label(filters)
    ds_id = res["dataset_id"]
    af = res["applied_filters"]
    src = "Phase 5 Analytics Engine (get_sales_summary)"
    return ToolResult(
        tool_name="get_sales_summary",
        source=src,
        dataset_id=ds_id,
        dataset_name=res["dataset_name"],
        applied_filters=af,
        date_range=dr,
        data=s,
        evidence_items=[
            ToolEvidenceItem("Total Revenue", s["total_revenue"], "INR", ds_id, dr, af, src),
            ToolEvidenceItem("Total Orders", s["total_orders"], "orders", ds_id, dr, af, src),
            ToolEvidenceItem("Total Units Sold", s["total_units_sold"], "units", ds_id, dr, af, src),
            ToolEvidenceItem("Average Order Value", s["average_order_value"], "INR", ds_id, dr, af, src),
            ToolEvidenceItem("Average Discount", s["average_discount_pct"], "%", ds_id, dr, af, src),
        ],
        warnings=res["warnings"],
    )


def tool_get_sales_trends(
    db: Session,
    filters: AnalyticsFilterParams,
    *,
    granularity: Literal["daily", "weekly", "monthly", "quarterly"] = "monthly",
) -> ToolResult:
    engine = BusinessAnalyticsEngine()
    res = engine.get_sales_trends(db, filters, granularity=granularity)
    src = "Phase 5 Analytics Engine (get_sales_trends)"
    pts = res["points"]
    dr = _date_range_label(filters)
    return ToolResult(
        tool_name="get_sales_trends",
        source=src,
        dataset_id=res["dataset_id"],
        dataset_name=res["dataset_name"],
        applied_filters=res["applied_filters"],
        date_range=dr,
        data={
            "granularity": res["granularity"],
            "excluded_missing_dates": res["excluded_missing_dates"],
            "points": pts[-24:],
        },
        evidence_items=[
            ToolEvidenceItem("Trend Periods Returned", len(pts), res["granularity"], res["dataset_id"], dr, res["applied_filters"], src)
        ],
        warnings=res["warnings"],
    )


def tool_get_top_products(
    db: Session,
    filters: AnalyticsFilterParams,
    *,
    sort_by: Literal["revenue", "profit", "units_sold"] = "revenue",
    limit: int = 10,
) -> ToolResult:
    engine = BusinessAnalyticsEngine()
    bounded_limit = max(1, min(int(limit), 25))
    res = engine.get_sales_products(db, filters, sort_by=sort_by, limit=bounded_limit)
    items = res["items"]
    dr = _date_range_label(filters)
    ds_id = res["dataset_id"]
    af = res["applied_filters"]
    src = "Phase 5 Analytics Engine (get_sales_products)"
    ev = [
        ToolEvidenceItem(
            f"Top Product ({p['product_name']})",
            p["revenue"],
            "INR",
            ds_id,
            dr,
            af,
            src,
        )
        for p in items[:3]
    ]
    return ToolResult(
        tool_name="get_top_products",
        source=src,
        dataset_id=ds_id,
        dataset_name=res["dataset_name"],
        applied_filters=af,
        date_range=dr,
        data={"sort_by": sort_by, "items": items},
        evidence_items=ev,
        warnings=res["warnings"],
    )


def tool_get_category_performance(db: Session, filters: AnalyticsFilterParams) -> ToolResult:
    engine = BusinessAnalyticsEngine()
    res = engine.get_sales_categories(db, filters)
    items = res["items"]
    dr = _date_range_label(filters)
    src = "Phase 5 Analytics Engine (get_sales_categories)"
    return ToolResult(
        tool_name="get_category_performance",
        source=src,
        dataset_id=res["dataset_id"],
        dataset_name=res["dataset_name"],
        applied_filters=res["applied_filters"],
        date_range=dr,
        data={"items": items},
        evidence_items=[
            ToolEvidenceItem(
                f"Category ({c['category']}) Revenue",
                c["revenue"],
                "INR",
                res["dataset_id"],
                dr,
                res["applied_filters"],
                src,
            )
            for c in items[:3]
        ],
        warnings=res["warnings"],
    )


def tool_get_region_performance(db: Session, filters: AnalyticsFilterParams) -> ToolResult:
    engine = BusinessAnalyticsEngine()
    res = engine.get_sales_regions(db, filters)
    dr = _date_range_label(filters)
    src = "Phase 5 Analytics Engine (get_sales_regions)"
    return ToolResult(
        tool_name="get_region_performance",
        source=src,
        dataset_id=res["dataset_id"],
        dataset_name=res["dataset_name"],
        applied_filters=res["applied_filters"],
        date_range=dr,
        data={
            "regions": res["regions"],
            "top_cities": res["cities"][:10],
            "missing_city_records": res["missing_city_records"],
            "missing_region_records": res["missing_region_records"],
        },
        evidence_items=[
            ToolEvidenceItem(
                f"Region ({r['region']}) Revenue",
                r["revenue"],
                "INR",
                res["dataset_id"],
                dr,
                res["applied_filters"],
                src,
            )
            for r in res["regions"][:3]
        ],
        warnings=res["warnings"],
    )


def tool_get_channel_and_payment_mix(db: Session, filters: AnalyticsFilterParams) -> ToolResult:
    engine = BusinessAnalyticsEngine()
    ch = engine.get_sales_channels(db, filters)
    pay = engine.get_sales_payments(db, filters)
    dr = _date_range_label(filters)
    src = "Phase 5 Analytics Engine (get_sales_channels & get_sales_payments)"
    return ToolResult(
        tool_name="get_channel_and_payment_mix",
        source=src,
        dataset_id=ch["dataset_id"],
        dataset_name=ch["dataset_name"],
        applied_filters=ch["applied_filters"],
        date_range=dr,
        data={"channels": ch["items"], "payments": pay["items"]},
        evidence_items=[
            ToolEvidenceItem(
                f"Channel ({c['sales_channel']}) Revenue",
                c["revenue"],
                "INR",
                ch["dataset_id"],
                dr,
                ch["applied_filters"],
                src,
            )
            for c in ch["items"][:3]
        ],
        warnings=[*ch["warnings"], *pay["warnings"]],
    )


def tool_get_finance_summary(db: Session, filters: AnalyticsFilterParams) -> ToolResult:
    engine = BusinessAnalyticsEngine()
    res = engine.get_finance_summary(db, filters)
    disc = engine.get_finance_discounts(db, filters, threshold_pct=15.0)
    k = res["kpis"]
    dr = _date_range_label(filters)
    ds_id = res["dataset_id"]
    af = res["applied_filters"]
    src = "Phase 5 Analytics Engine (get_finance_summary & get_finance_discounts)"
    return ToolResult(
        tool_name="get_finance_summary",
        source=src,
        dataset_id=ds_id,
        dataset_name=res["dataset_name"],
        applied_filters=af,
        date_range=dr,
        data={
            "kpis": k,
            "profit_by_category": res["profit_by_category"],
            "profit_by_region": res["profit_by_region"],
            "discounts": {
                "total_discount_amount": disc["total_discount_amount"],
                "average_discount_pct": disc["average_discount_pct"],
                "discount_share_of_gross_revenue_pct": disc["discount_share_of_gross_revenue_pct"],
                "buckets": disc["buckets"],
            },
        },
        evidence_items=[
            ToolEvidenceItem("Revenue", k["revenue"], "INR", ds_id, dr, af, src),
            ToolEvidenceItem("COGS", k["cogs"], "INR", ds_id, dr, af, src),
            ToolEvidenceItem("Gross Profit", k["gross_profit"], "INR", ds_id, dr, af, src),
            ToolEvidenceItem("Shipping Expenses", k["shipping_expenses"], "INR", ds_id, dr, af, src),
            ToolEvidenceItem("Operating Expenses", k["operating_expenses"], "INR", ds_id, dr, af, src),
            ToolEvidenceItem("Net Profit", k["net_profit"], "INR", ds_id, dr, af, src),
            ToolEvidenceItem("Net Profit Margin", k["net_profit_margin_pct"], "%", ds_id, dr, af, src),
            ToolEvidenceItem("Total Discount Amount", disc["total_discount_amount"], "INR", ds_id, dr, af, src),
        ],
        warnings=[*res["warnings"], *disc["warnings"]],
        limitations=[res["disclaimer"]],
    )


def tool_get_expense_breakdown(db: Session, filters: AnalyticsFilterParams) -> ToolResult:
    engine = BusinessAnalyticsEngine()
    res = engine.get_finance_expenses(db, filters)
    dr = _date_range_label(filters)
    ds_id = res["dataset_id"]
    af = res["applied_filters"]
    src = "Phase 5 Analytics Engine (get_finance_expenses)"
    return ToolResult(
        tool_name="get_expense_breakdown",
        source=src,
        dataset_id=ds_id,
        dataset_name=res["dataset_name"],
        applied_filters=af,
        date_range=dr,
        data={
            "total_revenue": res["total_revenue"],
            "total_costs": res["total_costs"],
            "net_profit": res["net_profit"],
            "breakdown": res["breakdown"],
        },
        evidence_items=[
            ToolEvidenceItem(item["component"], item["amount"], "INR", ds_id, dr, af, src)
            for item in res["breakdown"]
        ],
        warnings=res["warnings"],
    )


def tool_get_customer_summary(db: Session, filters: AnalyticsFilterParams) -> ToolResult:
    engine = BusinessAnalyticsEngine()
    sum_res = engine.get_customers_summary(db, filters)
    seg_res = engine.get_customers_segments(db, filters)
    s = sum_res["summary"]
    dr = _date_range_label(filters)
    ds_id = sum_res["dataset_id"]
    af = sum_res["applied_filters"]
    src = "Phase 5 Analytics Engine (get_customers_summary & get_customers_segments)"
    return ToolResult(
        tool_name="get_customer_summary",
        source=src,
        dataset_id=ds_id,
        dataset_name=sum_res["dataset_name"],
        applied_filters=af,
        date_range=dr,
        data={"summary": s, "segments": seg_res["items"]},
        evidence_items=[
            ToolEvidenceItem("Unique Customers", s["total_customers"], "customers", ds_id, dr, af, src),
            ToolEvidenceItem("Repeat Customers", s["repeat_customers"], "customers", ds_id, dr, af, src),
            ToolEvidenceItem("Repeat Rate", s["repeat_customer_rate_pct"], "%", ds_id, dr, af, src),
            ToolEvidenceItem("Revenue per Customer", s["revenue_per_customer"], "INR", ds_id, dr, af, src),
        ],
        warnings=sum_res["warnings"],
        limitations=[sum_res["methodology"]] if sum_res.get("methodology") else [],
    )


def tool_get_inventory_summary(db: Session, filters: AnalyticsFilterParams) -> ToolResult:
    engine = BusinessAnalyticsEngine()
    inv = engine.get_inventory_summary(db, filters)
    ops = engine.get_operations_summary(db, filters)
    dr = _date_range_label(filters)
    ds_id = inv["dataset_id"]
    af = inv["applied_filters"]
    src = "Phase 5 Analytics Engine (get_inventory_summary & get_operations_summary)"
    return ToolResult(
        tool_name="get_inventory_summary",
        source=src,
        dataset_id=ds_id,
        dataset_name=inv["dataset_name"],
        applied_filters=af,
        date_range=dr,
        data={
            "products_tracked": inv["products_tracked"],
            "out_of_stock_count": inv["out_of_stock_count"],
            "below_reorder_count": inv["below_reorder_count"],
            "near_reorder_count": inv["near_reorder_count"],
            "healthy_count": inv["healthy_count"],
            "total_snapshot_units": inv["total_snapshot_units"],
            "operations": {
                "total_employees": ops["total_employees"],
                "total_orders": ops["total_orders"],
                "total_recorded_hours": ops["total_recorded_hours"],
                "missing_hours_records": ops["missing_hours_records"],
                "illustrative_revenue_per_recorded_hour": ops["illustrative_revenue_per_recorded_hour"],
                "top_employees": ops["employees"][:5],
            },
        },
        evidence_items=[
            ToolEvidenceItem("Tracked SKUs", inv["products_tracked"], "SKUs", ds_id, dr, af, src),
            ToolEvidenceItem("Zero Stock Snapshots", inv["out_of_stock_count"], "SKUs", ds_id, dr, af, src),
            ToolEvidenceItem("At/Below Reorder", inv["below_reorder_count"], "SKUs", ds_id, dr, af, src),
            ToolEvidenceItem("Recorded Staff Hours (Illustrative)", ops["total_recorded_hours"], "hours", ds_id, dr, af, src),
        ],
        warnings=[*inv["warnings"], *ops["warnings"]],
        limitations=[
            *( [inv["methodology"]] if inv.get("methodology") else [] ),
            *( [ops["methodology"]] if ops.get("methodology") else [] ),
        ],
    )


def tool_get_reorder_alerts(db: Session, filters: AnalyticsFilterParams) -> ToolResult:
    engine = BusinessAnalyticsEngine()
    res = engine.get_inventory_reorder_alerts(db, filters, include_near_reorder=True)
    dr = _date_range_label(filters)
    ds_id = res["dataset_id"]
    af = res["applied_filters"]
    src = "Phase 5 Analytics Engine (get_inventory_reorder_alerts)"
    return ToolResult(
        tool_name="get_reorder_alerts",
        source=src,
        dataset_id=ds_id,
        dataset_name=res["dataset_name"],
        applied_filters=af,
        date_range=dr,
        data={
            "alert_count": res["alert_count"],
            "out_of_stock_count": res["out_of_stock_count"],
            "below_reorder_count": res["below_reorder_count"],
            "near_reorder_count": res["near_reorder_count"],
            "alerts": res["alerts"][:15],
        },
        evidence_items=[
            ToolEvidenceItem("Flagged Reorder SKUs", res["alert_count"], "SKUs", ds_id, dr, af, src),
            ToolEvidenceItem("Out-of-Stock Snapshots", res["out_of_stock_count"], "SKUs", ds_id, dr, af, src),
            ToolEvidenceItem("Below-Reorder Snapshots", res["below_reorder_count"], "SKUs", ds_id, dr, af, src),
        ],
        warnings=res["warnings"],
        limitations=[res["methodology"]] if res.get("methodology") else [],
    )


def tool_get_business_insights(db: Session, filters: AnalyticsFilterParams) -> ToolResult:
    engine = BusinessAnalyticsEngine()
    res = engine.get_insights(db, filters)
    dr = _date_range_label(filters)
    src = "Phase 5 Analytics Engine (get_insights)"
    return ToolResult(
        tool_name="get_business_insights",
        source=src,
        dataset_id=res["dataset_id"],
        dataset_name=res["dataset_name"],
        applied_filters=res["applied_filters"],
        date_range=dr,
        data={"count": res["count"], "insights": res["insights"]},
        evidence_items=[
            ToolEvidenceItem(
                ins["metric_label"],
                ins["metric_value"],
                None,
                res["dataset_id"],
                dr,
                res["applied_filters"],
                src,
            )
            for ins in res["insights"][:4]
        ],
        warnings=res["warnings"],
        limitations=[res["methodology"]] if res.get("methodology") else [],
    )
