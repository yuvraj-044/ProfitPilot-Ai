"""Unit tests for deterministic Phase 5 analytics modules."""

from datetime import date

import pandas as pd
import pytest

from app.analytics.customers import (
    compute_customer_segments,
    compute_customer_summary,
    compute_top_customers,
)
from app.analytics.filters import (
    AnalyticsFilterParams,
    InvalidFilterError,
    extract_filter_options,
    validate_and_apply_filters,
)
from app.analytics.finance import (
    compute_discount_analysis,
    compute_expense_breakdown,
    compute_finance_summary,
    compute_finance_trends,
)
from app.analytics.insights import InsightThresholds, generate_business_insights
from app.analytics.inventory import compute_inventory_summary, compute_reorder_alerts
from app.analytics.metrics import calculate_executive_metrics, compute_period_comparison
from app.analytics.operations import compute_operations_summary
from app.analytics.preparation import (
    MissingRequiredColumnsError,
    prepare_analytics_dataframe,
)
from app.analytics.products import (
    compute_category_performance,
    compute_product_performance,
)
from app.analytics.regions import compute_regional_performance
from app.analytics.sales import (
    compute_channel_performance,
    compute_payment_analysis,
    compute_sales_trends,
)


def _sample_controlled_raw_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "order_id": "ORD-1",
                "order_date": "2025-01-05",
                "customer_id": "C1",
                "customer_segment": "Enterprise",
                "product_id": "P1",
                "product_name": "Alpha Widget",
                "category": "Hardware",
                "region": "West",
                "city": "Mumbai",
                "sales_channel": "Direct",
                "payment_method": "UPI",
                "marketing_campaign": "None",
                "employee_id": "E1",
                "employee_name": "Asha",
                "quantity": 2,
                "unit_price_inr": 500.0,
                "discount_pct": 0.0,
                "discount_amount_inr": 0.0,
                "revenue_inr": 1000.0,
                "unit_cost_inr": 300.0,
                "cogs_inr": 600.0,
                "gross_profit_inr": 400.0,
                "shipping_cost_inr": 50.0,
                "operating_expense_inr": 50.0,
                "net_profit_inr": 300.0,
                "employee_hours_for_order": 1.5,
                "employee_monthly_sales_target_inr": 50000.0,
                "stock_on_hand_at_order": 12,
                "reorder_level": 10,
            },
            {
                "order_id": "ORD-2",
                "order_date": "2025-01-20",
                "customer_id": "C1",
                "customer_segment": "Enterprise",
                "product_id": "P1",
                "product_name": "Alpha Widget",
                "category": "Hardware",
                "region": "West",
                "city": "",
                "sales_channel": "Online",
                "payment_method": "Card",
                "marketing_campaign": "WinterSale",
                "employee_id": "E1",
                "employee_name": "Asha",
                "quantity": 1,
                "unit_price_inr": 500.0,
                "discount_pct": 20.0,
                "discount_amount_inr": 100.0,
                "revenue_inr": 400.0,
                "unit_cost_inr": 300.0,
                "cogs_inr": 300.0,
                "gross_profit_inr": 100.0,
                "shipping_cost_inr": 30.0,
                "operating_expense_inr": 20.0,
                "net_profit_inr": 50.0,
                "employee_hours_for_order": None,
                "employee_monthly_sales_target_inr": 50000.0,
                "stock_on_hand_at_order": 8,
                "reorder_level": 10,
            },
            {
                # Same-date tie for P2 on 2025-02-10
                "order_id": "ORD-3A",
                "order_date": "2025-02-10",
                "customer_id": "C2",
                "customer_segment": "SMB",
                "product_id": "P2",
                "product_name": "Beta Sensor",
                "category": "IoT",
                "region": "South",
                "city": "Bengaluru",
                "sales_channel": "Online",
                "payment_method": "UPI",
                "marketing_campaign": "",
                "employee_id": "E2",
                "employee_name": "Vikram",
                "quantity": 4,
                "unit_price_inr": 250.0,
                "discount_pct": 10.0,
                "discount_amount_inr": 100.0,
                "revenue_inr": 900.0,
                "unit_cost_inr": 150.0,
                "cogs_inr": 600.0,
                "gross_profit_inr": 300.0,
                "shipping_cost_inr": 40.0,
                "operating_expense_inr": 60.0,
                "net_profit_inr": 200.0,
                "employee_hours_for_order": 2.0,
                "employee_monthly_sales_target_inr": 30000.0,
                "stock_on_hand_at_order": 5,
                "reorder_level": 5,
            },
            {
                # Same order_id line item or tie on ORD-3B on same date -> stock 0
                "order_id": "ORD-3B",
                "order_date": "2025-02-10",
                "customer_id": "C3",
                "customer_segment": "SMB",
                "product_id": "P2",
                "product_name": "Beta Sensor",
                "category": "IoT",
                "region": "South",
                "city": "Chennai",
                "sales_channel": "Partner",
                "payment_method": "NetBanking",
                "marketing_campaign": "None",
                "employee_id": "E2",
                "employee_name": "Vikram",
                "quantity": 2,
                "unit_price_inr": 250.0,
                "discount_pct": 0.0,
                "discount_amount_inr": 0.0,
                "revenue_inr": 500.0,
                "unit_cost_inr": 150.0,
                "cogs_inr": 300.0,
                "gross_profit_inr": 200.0,
                "shipping_cost_inr": 25.0,
                "operating_expense_inr": 25.0,
                "net_profit_inr": 150.0,
                "employee_hours_for_order": 1.0,
                "employee_monthly_sales_target_inr": 30000.0,
                "stock_on_hand_at_order": 0,
                "reorder_level": 5,
            },
        ]
    )


def test_preparation_preserves_none_string_and_blanks() -> None:
    raw = _sample_controlled_raw_df()
    prepared = prepare_analytics_dataframe(raw)

    assert len(prepared.df) == 4
    assert prepared.df.loc[0, "marketing_campaign"] == "None"
    assert pd.isna(prepared.df.loc[2, "marketing_campaign"])
    assert pd.isna(prepared.df.loc[1, "city"])
    assert pd.isna(prepared.df.loc[1, "employee_hours_for_order"])
    assert prepared.missing_value_counts["city"] == 1
    assert prepared.missing_value_counts["employee_hours_for_order"] == 1


def test_executive_metrics_and_period_comparison() -> None:
    prepared = prepare_analytics_dataframe(_sample_controlled_raw_df())
    metrics = calculate_executive_metrics(prepared.df)

    assert metrics["total_revenue"] == 2800.0
    assert metrics["total_cogs"] == 1800.0
    assert metrics["gross_profit"] == 1000.0
    assert metrics["shipping_costs"] == 145.0
    assert metrics["operating_expenses"] == 155.0
    assert metrics["net_profit"] == 700.0
    assert metrics["total_discount_amount"] == 200.0
    assert metrics["total_orders"] == 4
    assert metrics["total_units_sold"] == 9
    assert metrics["average_order_value"] == 700.0

    # Half-vs-half comparison when no explicit dates
    comp = compute_period_comparison(prepared.df, AnalyticsFilterParams())
    assert comp["available"] is True
    assert comp["deltas"]["total_revenue"]["previous"] == 1400.0
    assert comp["deltas"]["total_revenue"]["current"] == 1400.0
    assert comp["deltas"]["total_revenue"]["pct_delta"] == 0.0

    # Explicit equal-length window comparison (2025-02-01..2025-02-28 vs prior 28 days)
    comp_explicit = compute_period_comparison(
        prepared.df,
        AnalyticsFilterParams(start_date=date(2025, 2, 1), end_date=date(2025, 2, 28)),
    )
    assert comp_explicit["available"] is True
    assert comp_explicit["deltas"]["total_revenue"]["current"] == 1400.0
    assert comp_explicit["deltas"]["total_revenue"]["previous"] == 1400.0


def test_filters_preserve_none_campaign_and_validate_errors() -> None:
    prepared = prepare_analytics_dataframe(_sample_controlled_raw_df())
    options = extract_filter_options(prepared.df)
    assert "None" in options["marketing_campaigns"]
    assert "WinterSale" in options["marketing_campaigns"]

    none_filtered, _, _ = validate_and_apply_filters(
        prepared.df, AnalyticsFilterParams(marketing_campaign="None")
    )
    assert len(none_filtered) == 2

    with pytest.raises(InvalidFilterError):
        validate_and_apply_filters(
            prepared.df,
            AnalyticsFilterParams(start_date=date(2025, 3, 1), end_date=date(2025, 2, 1)),
        )

    with pytest.raises(InvalidFilterError):
        validate_and_apply_filters(prepared.df, AnalyticsFilterParams(region="Mars"))

    empty_filtered, _, _ = validate_and_apply_filters(
        prepared.df, AnalyticsFilterParams(region="West", category="IoT")
    )
    assert empty_filtered.empty
    assert calculate_executive_metrics(empty_filtered)["total_revenue"] == 0.0


def test_sales_finance_and_regional_breakdowns() -> None:
    prepared = prepare_analytics_dataframe(_sample_controlled_raw_df())

    monthly, excluded = compute_sales_trends(prepared.df, granularity="monthly")
    assert excluded == 0
    assert [p["period"] for p in monthly] == ["2025-01", "2025-02"]

    products = compute_product_performance(prepared.df, sort_by="revenue", limit=1)
    assert len(products) == 1
    assert products[0]["product_id"] == "P1"

    categories = compute_category_performance(prepared.df)
    assert len(categories) == 2

    channels = compute_channel_performance(prepared.df)
    assert channels[0]["sales_channel"] == "Online"

    payments = compute_payment_analysis(prepared.df)
    assert payments[0]["payment_method"] == "UPI"

    regional = compute_regional_performance(prepared.df)
    assert regional["missing_city_records"] == 1
    assert len(regional["regions"]) == 2
    assert len(regional["cities"]) == 3

    fin_summary = compute_finance_summary(prepared.df)
    assert fin_summary["kpis"]["net_profit"] == 700.0

    fin_trends, _ = compute_finance_trends(prepared.df, granularity="monthly")
    assert len(fin_trends) == 2

    expenses = compute_expense_breakdown(prepared.df)
    assert expenses["total_costs"] == 2100.0

    discounts = compute_discount_analysis(prepared.df, threshold_pct=15.0)
    assert discounts["total_discount_amount"] == 200.0
    assert discounts["gross_revenue_before_discounts"] == 3000.0
    assert len(discounts["buckets"]) == 3


def test_customers_inventory_operations_and_insights() -> None:
    prepared = prepare_analytics_dataframe(_sample_controlled_raw_df())

    cust_summary = compute_customer_summary(prepared.df)
    assert cust_summary["total_customers"] == 3
    assert cust_summary["repeat_customers"] == 1
    assert cust_summary["repeat_customer_rate_pct"] == 33.33
    assert cust_summary["reference_date"] == "2025-02-10"

    segments = compute_customer_segments(prepared.df)
    assert len(segments) == 2

    top_cust, ref_date = compute_top_customers(prepared.df, limit=5)
    assert ref_date == "2025-02-10"
    assert top_cust[0]["customer_id"] == "C1"
    assert top_cust[0]["is_repeat_customer"] is True

    inv_summary = compute_inventory_summary(prepared.df)
    assert inv_summary["products_tracked"] == 2
    assert inv_summary["same_date_tie_products"] == 1
    assert inv_summary["out_of_stock_count"] == 1
    assert inv_summary["below_reorder_count"] == 1

    alerts = compute_reorder_alerts(prepared.df)
    assert alerts["alert_count"] == 2
    assert alerts["alerts"][0]["snapshot_status"] == "out_of_stock_snapshot"

    ops = compute_operations_summary(prepared.df)
    assert ops["total_employees"] == 2
    assert ops["missing_hours_records"] == 1
    assert ops["total_recorded_hours"] == 4.5
    # Revenue with recorded hours = 1000 + 900 + 500 = 2400 -> 2400 / 4.5 = 533.33
    assert ops["illustrative_revenue_per_recorded_hour"] == 533.33

    insights = generate_business_insights(
        prepared.df,
        prepared.df,
        AnalyticsFilterParams(),
        thresholds=InsightThresholds(category_concentration_pct=40.0),
    )
    assert len(insights) >= 1
    assert generate_business_insights(
        prepared.df, prepared.df.iloc[0:0], AnalyticsFilterParams()
    ) == []


def test_missing_required_columns_raises_error() -> None:
    bad_df = pd.DataFrame([{"order_id": "1", "revenue_inr": 100.0}])
    prepared = prepare_analytics_dataframe(bad_df)
    with pytest.raises(MissingRequiredColumnsError) as exc_info:
        calculate_executive_metrics(prepared.df)
    assert "cogs_inr" in exc_info.value.missing_columns
