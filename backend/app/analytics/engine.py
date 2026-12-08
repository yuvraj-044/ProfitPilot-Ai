"""Analytics orchestration engine loading via ActiveDatasetService."""

from datetime import UTC, datetime
from typing import Any, Literal

import pandas as pd
from sqlalchemy.orm import Session

from app.analytics.customers import (
    compute_customer_segments,
    compute_customer_summary,
    compute_top_customers,
)
from app.analytics.filters import (
    AnalyticsFilterParams,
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
from app.analytics.preparation import PreparedAnalyticsData, prepare_analytics_dataframe
from app.analytics.products import (
    compute_category_performance,
    compute_product_performance,
)
from app.analytics.regions import compute_regional_performance
from app.analytics.sales import (
    compute_channel_performance,
    compute_payment_analysis,
    compute_sales_summary,
    compute_sales_trends,
)
from app.models.dataset import Dataset
from app.services.active_dataset_service import ActiveDatasetService


class BusinessAnalyticsEngine:
    """Coordinating analytics facade backed strictly by ActiveDatasetService and Pandas/NumPy."""

    def __init__(self, active_dataset_service: ActiveDatasetService | None = None) -> None:
        self._active_service = active_dataset_service or ActiveDatasetService()

    def _load_prepared(self, db: Session) -> tuple[Dataset, PreparedAnalyticsData]:
        dataset, raw_df = self._active_service.load_active_dataset(db)
        prepared = prepare_analytics_dataframe(raw_df)
        return dataset, prepared

    def _load_filtered(
        self, db: Session, filters: AnalyticsFilterParams
    ) -> tuple[Dataset, PreparedAnalyticsData, pd.DataFrame, list[str]]:
        dataset, prepared = self._load_prepared(db)
        filtered_df, _, filter_warnings = validate_and_apply_filters(prepared.df, filters)
        warnings = [*prepared.warnings, *filter_warnings]
        if filtered_df.empty:
            warnings.append("No records match the current filter selection.")
        return dataset, prepared, filtered_df, warnings

    @staticmethod
    def _envelope(
        *,
        dataset: Dataset,
        filters: AnalyticsFilterParams,
        row_count: int,
        source_row_count: int,
        warnings: list[str],
        methodology: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "dataset_id": dataset.id,
            "dataset_name": dataset.original_filename,
            "generated_at": datetime.now(UTC).isoformat(),
            "applied_filters": filters.to_dict(),
            "filtered_row_count": row_count,
            "source_row_count": source_row_count,
            "warnings": warnings,
        }
        if methodology is not None:
            payload["methodology"] = methodology
        if extra:
            payload.update(extra)
        return payload

    def get_filter_options(self, db: Session) -> dict[str, Any]:
        """Return valid filter options and dataset date boundaries for the active dataset."""
        dataset, prepared = self._load_prepared(db)
        options = extract_filter_options(prepared.df)
        return self._envelope(
            dataset=dataset,
            filters=AnalyticsFilterParams(),
            row_count=len(prepared.df),
            source_row_count=prepared.source_row_count,
            warnings=list(prepared.warnings),
            extra=options,
        )

    def get_overview(
        self,
        db: Session,
        filters: AnalyticsFilterParams,
        *,
        trend_granularity: Literal["daily", "weekly", "monthly", "quarterly"] = "monthly",
    ) -> dict[str, Any]:
        """Return executive dashboard KPIs, period delta, trends, mixes, and top insights."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        metrics = calculate_executive_metrics(filtered_df)
        comparison = compute_period_comparison(prepared.df, filters)
        trends, excluded_dates = compute_sales_trends(filtered_df, granularity=trend_granularity)
        categories = compute_category_performance(filtered_df)
        regional = compute_regional_performance(filtered_df)
        top_products = compute_product_performance(filtered_df, sort_by="revenue", limit=5)
        insights = generate_business_insights(
            prepared.df,
            filtered_df,
            filters,
            thresholds=InsightThresholds(max_insights=5),
        )
        if excluded_dates > 0:
            warnings.append(
                f"{excluded_dates} record(s) with invalid/missing order_date excluded from trend series."
            )
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            methodology=(
                "All KPIs computed deterministically via Pandas/NumPy on the active dataset. "
                "Gross Profit = Revenue - COGS; Net Profit = Gross Profit - Shipping - Operating Expenses."
            ),
            extra={
                "metrics": metrics,
                "period_comparison": comparison,
                "trend_granularity": trend_granularity,
                "trends": trends,
                "categories": categories,
                "regions": regional["regions"],
                "top_products": top_products,
                "insights": insights,
            },
        )

    def get_sales_summary(self, db: Session, filters: AnalyticsFilterParams) -> dict[str, Any]:
        """Return high-level sales KPIs."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        summary = compute_sales_summary(filtered_df)
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            extra={"summary": summary},
        )

    def get_sales_trends(
        self,
        db: Session,
        filters: AnalyticsFilterParams,
        *,
        granularity: Literal["daily", "weekly", "monthly", "quarterly"] = "monthly",
    ) -> dict[str, Any]:
        """Return time-series sales trends at requested granularity."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        trends, excluded_dates = compute_sales_trends(filtered_df, granularity=granularity)
        if excluded_dates > 0:
            warnings.append(
                f"{excluded_dates} record(s) with missing order_date excluded from trend aggregation."
            )
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            extra={
                "granularity": granularity,
                "excluded_missing_dates": excluded_dates,
                "points": trends,
            },
        )

    def get_sales_products(
        self,
        db: Session,
        filters: AnalyticsFilterParams,
        *,
        sort_by: Literal["revenue", "profit", "units_sold"] = "revenue",
        limit: int | None = None,
    ) -> dict[str, Any]:
        """Return product performance rankings."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        products = compute_product_performance(filtered_df, sort_by=sort_by, limit=limit)
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            extra={"sort_by": sort_by, "limit": limit, "items": products},
        )

    def get_sales_categories(self, db: Session, filters: AnalyticsFilterParams) -> dict[str, Any]:
        """Return category breakdown metrics."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        categories = compute_category_performance(filtered_df)
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            extra={"items": categories},
        )

    def get_sales_regions(self, db: Session, filters: AnalyticsFilterParams) -> dict[str, Any]:
        """Return region and city sales breakdowns."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        regional = compute_regional_performance(filtered_df)
        if regional["missing_city_records"] > 0:
            warnings.append(
                f"{regional['missing_city_records']} record(s) have missing city and are excluded from city rows."
            )
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            extra=regional,
        )

    def get_sales_channels(self, db: Session, filters: AnalyticsFilterParams) -> dict[str, Any]:
        """Return sales channel performance breakdown."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        channels = compute_channel_performance(filtered_df)
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            extra={"items": channels},
        )

    def get_sales_payments(self, db: Session, filters: AnalyticsFilterParams) -> dict[str, Any]:
        """Return payment method breakdown."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        payments = compute_payment_analysis(filtered_df)
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            extra={"items": payments},
        )

    def get_finance_summary(self, db: Session, filters: AnalyticsFilterParams) -> dict[str, Any]:
        """Return profit & finance summary KPIs."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        summary = compute_finance_summary(filtered_df)
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            methodology=(
                "Gross Profit = Revenue - COGS; Net Profit = Gross Profit - Shipping Costs - Operating Expenses."
            ),
            extra=summary,
        )

    def get_finance_trends(
        self,
        db: Session,
        filters: AnalyticsFilterParams,
        *,
        granularity: Literal["daily", "weekly", "monthly", "quarterly"] = "monthly",
    ) -> dict[str, Any]:
        """Return financial revenue/cost/profit trend series."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        points, excluded_dates = compute_finance_trends(filtered_df, granularity=granularity)
        if excluded_dates > 0:
            warnings.append(
                f"{excluded_dates} record(s) with missing order_date excluded from financial trend series."
            )
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            extra={
                "granularity": granularity,
                "excluded_missing_dates": excluded_dates,
                "points": points,
            },
        )

    def get_finance_expenses(self, db: Session, filters: AnalyticsFilterParams) -> dict[str, Any]:
        """Return expense structure breakdown."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        expenses = compute_expense_breakdown(filtered_df)
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            extra=expenses,
        )

    def get_finance_discounts(
        self,
        db: Session,
        filters: AnalyticsFilterParams,
        *,
        threshold_pct: float = 15.0,
    ) -> dict[str, Any]:
        """Return discount structure and threshold tier breakdown."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        discounts = compute_discount_analysis(filtered_df, threshold_pct=threshold_pct)
        methodology = discounts.pop("methodology", None)
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            methodology=methodology,
            extra=discounts,
        )

    def get_customers_summary(self, db: Session, filters: AnalyticsFilterParams) -> dict[str, Any]:
        """Return customer summary and repeat rate KPIs."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        summary = compute_customer_summary(filtered_df)
        methodology = summary.pop("methodology", None)
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            methodology=methodology,
            extra={"summary": summary},
        )

    def get_customers_segments(self, db: Session, filters: AnalyticsFilterParams) -> dict[str, Any]:
        """Return customer segment breakdown."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        segments = compute_customer_segments(filtered_df)
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            extra={"items": segments},
        )

    def get_customers_top(
        self, db: Session, filters: AnalyticsFilterParams, *, limit: int = 20
    ) -> dict[str, Any]:
        """Return top customers ranked by revenue."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        items, reference_date = compute_top_customers(filtered_df, limit=limit)
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            extra={"reference_date": reference_date, "limit": limit, "items": items},
        )

    def get_inventory_summary(self, db: Session, filters: AnalyticsFilterParams) -> dict[str, Any]:
        """Return illustrative snapshot inventory summary."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        summary = compute_inventory_summary(filtered_df)
        methodology = summary.pop("methodology", None)
        if summary["same_date_tie_products"] > 0:
            warnings.append(
                f"{summary['same_date_tie_products']} product(s) had multiple orders on their latest "
                "order_date; snapshot tie-broken deterministically by order_id."
            )
        if summary["missing_stock_records"] > 0:
            warnings.append(
                f"{summary['missing_stock_records']} record(s) have missing stock_on_hand_at_order."
            )
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            methodology=methodology,
            extra=summary,
        )

    def get_inventory_reorder_alerts(
        self,
        db: Session,
        filters: AnalyticsFilterParams,
        *,
        include_near_reorder: bool = True,
    ) -> dict[str, Any]:
        """Return snapshot reorder watchlist alerts."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        alerts = compute_reorder_alerts(filtered_df, include_near_reorder=include_near_reorder)
        methodology = alerts.pop("methodology", None)
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            methodology=methodology,
            extra=alerts,
        )

    def get_operations_summary(self, db: Session, filters: AnalyticsFilterParams) -> dict[str, Any]:
        """Return operational order handling and per-employee illustrative summary."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        summary = compute_operations_summary(filtered_df)
        methodology = summary.pop("methodology", None)
        if summary["missing_hours_records"] > 0:
            warnings.append(
                f"{summary['missing_hours_records']} record(s) have missing employee_hours_for_order "
                "and are excluded from hour totals."
            )
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            methodology=methodology,
            extra=summary,
        )

    def get_insights(self, db: Session, filters: AnalyticsFilterParams) -> dict[str, Any]:
        """Return deterministic rule-based business insights."""
        dataset, prepared, filtered_df, warnings = self._load_filtered(db, filters)
        insights = generate_business_insights(prepared.df, filtered_df, filters)
        return self._envelope(
            dataset=dataset,
            filters=filters,
            row_count=len(filtered_df),
            source_row_count=prepared.source_row_count,
            warnings=warnings,
            methodology=(
                "Rule-based deterministic insights derived solely from active dataset aggregates "
                "(non-LLM, non-causal observational rules)."
            ),
            extra={"count": len(insights), "insights": insights},
        )
