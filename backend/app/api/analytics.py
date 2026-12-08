"""FastAPI router exposing deterministic Phase 5 Business Analytics endpoints."""

from collections.abc import Callable
from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.analytics.engine import BusinessAnalyticsEngine
from app.analytics.filters import AnalyticsFilterParams, InvalidFilterError
from app.analytics.preparation import MissingRequiredColumnsError
from app.core.database import get_db
from app.schemas.analytics import (
    CustomersSegmentsResponse,
    CustomersSummaryResponse,
    CustomersTopResponse,
    FilterOptionsResponse,
    FinanceDiscountsResponse,
    FinanceExpensesResponse,
    FinanceSummaryResponse,
    FinanceTrendsResponse,
    InsightsResponse,
    InventoryReorderAlertsResponse,
    InventorySummaryResponse,
    OperationsSummaryResponse,
    OverviewAnalyticsResponse,
    SalesCategoriesResponse,
    SalesChannelsResponse,
    SalesPaymentsResponse,
    SalesProductsResponse,
    SalesRegionsResponse,
    SalesSummaryResponse,
    SalesTrendsResponse,
)
from app.services.active_dataset_service import (
    ActiveDatasetFileMissingError,
    NoActiveDatasetError,
)
from app.services.csv_parser import CSVParseError

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


def get_analytics_engine() -> BusinessAnalyticsEngine:
    """Dependency returning a BusinessAnalyticsEngine backed by ActiveDatasetService."""
    return BusinessAnalyticsEngine()


def parse_analytics_filters(
    start_date: date | None = Query(default=None, description="Inclusive start date (YYYY-MM-DD)"),
    end_date: date | None = Query(default=None, description="Inclusive end date (YYYY-MM-DD)"),
    region: str | None = Query(default=None),
    city: str | None = Query(default=None),
    category: str | None = Query(default=None),
    product: str | None = Query(default=None, description="Product name or product_id"),
    sales_channel: str | None = Query(default=None),
    customer_segment: str | None = Query(default=None),
    payment_method: str | None = Query(default=None),
    marketing_campaign: str | None = Query(default=None),
) -> AnalyticsFilterParams:
    """Parse common query filters into AnalyticsFilterParams."""
    return AnalyticsFilterParams(
        start_date=start_date,
        end_date=end_date,
        region=region,
        city=city,
        category=category,
        product=product,
        sales_channel=sales_channel,
        customer_segment=customer_segment,
        payment_method=payment_method,
        marketing_campaign=marketing_campaign,
    )


def _execute_analytics_call(fn: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    """Run an analytics engine method and map domain exceptions to HTTP responses."""
    try:
        return fn()
    except (NoActiveDatasetError, ActiveDatasetFileMissingError) as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (MissingRequiredColumnsError, InvalidFilterError, CSVParseError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc


@router.get(
    "/filters",
    response_model=FilterOptionsResponse,
    summary="List valid filter options for the active dataset",
)
def get_analytics_filters(
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(lambda: engine.get_filter_options(db))


@router.get(
    "/overview",
    response_model=OverviewAnalyticsResponse,
    summary="Get executive dashboard KPIs, trends, breakdowns, and deterministic insights",
)
def get_analytics_overview(
    granularity: Literal["daily", "weekly", "monthly", "quarterly"] = Query(default="monthly"),
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(
        lambda: engine.get_overview(db, filters, trend_granularity=granularity)
    )


@router.get("/sales/summary", response_model=SalesSummaryResponse, summary="Get sales summary KPIs")
def get_sales_summary(
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(lambda: engine.get_sales_summary(db, filters))


@router.get("/sales/trends", response_model=SalesTrendsResponse, summary="Get sales time trends")
def get_sales_trends(
    granularity: Literal["daily", "weekly", "monthly", "quarterly"] = Query(default="monthly"),
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(
        lambda: engine.get_sales_trends(db, filters, granularity=granularity)
    )


@router.get(
    "/sales/products",
    response_model=SalesProductsResponse,
    summary="Get product performance rankings",
)
def get_sales_products(
    sort_by: Literal["revenue", "profit", "units_sold"] = Query(default="revenue"),
    limit: int | None = Query(default=None, ge=1, le=500),
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(
        lambda: engine.get_sales_products(db, filters, sort_by=sort_by, limit=limit)
    )


@router.get(
    "/sales/categories",
    response_model=SalesCategoriesResponse,
    summary="Get category sales and margin breakdown",
)
def get_sales_categories(
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(lambda: engine.get_sales_categories(db, filters))


@router.get(
    "/sales/regions",
    response_model=SalesRegionsResponse,
    summary="Get region and city sales breakdown",
)
def get_sales_regions(
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(lambda: engine.get_sales_regions(db, filters))


@router.get(
    "/sales/channels",
    response_model=SalesChannelsResponse,
    summary="Get sales channel breakdown",
)
def get_sales_channels(
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(lambda: engine.get_sales_channels(db, filters))


@router.get(
    "/sales/payments",
    response_model=SalesPaymentsResponse,
    summary="Get payment method breakdown",
)
def get_sales_payments(
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(lambda: engine.get_sales_payments(db, filters))


@router.get(
    "/finance/summary",
    response_model=FinanceSummaryResponse,
    summary="Get financial and profitability summary",
)
def get_finance_summary(
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(lambda: engine.get_finance_summary(db, filters))


@router.get(
    "/finance/trends",
    response_model=FinanceTrendsResponse,
    summary="Get financial P&L trend series",
)
def get_finance_trends(
    granularity: Literal["daily", "weekly", "monthly", "quarterly"] = Query(default="monthly"),
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(
        lambda: engine.get_finance_trends(db, filters, granularity=granularity)
    )


@router.get(
    "/finance/expenses",
    response_model=FinanceExpensesResponse,
    summary="Get expense component structure",
)
def get_finance_expenses(
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(lambda: engine.get_finance_expenses(db, filters))


@router.get(
    "/finance/discounts",
    response_model=FinanceDiscountsResponse,
    summary="Get discount structure and threshold tier comparison",
)
def get_finance_discounts(
    threshold_pct: float = Query(default=15.0, ge=0.0, le=100.0),
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(
        lambda: engine.get_finance_discounts(db, filters, threshold_pct=threshold_pct)
    )


@router.get(
    "/customers/summary",
    response_model=CustomersSummaryResponse,
    summary="Get customer base summary and repeat rates",
)
def get_customers_summary(
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(lambda: engine.get_customers_summary(db, filters))


@router.get(
    "/customers/segments",
    response_model=CustomersSegmentsResponse,
    summary="Get customer segment breakdown",
)
def get_customers_segments(
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(lambda: engine.get_customers_segments(db, filters))


@router.get(
    "/customers/top",
    response_model=CustomersTopResponse,
    summary="Get top customers by revenue",
)
def get_customers_top(
    limit: int = Query(default=20, ge=1, le=200),
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(
        lambda: engine.get_customers_top(db, filters, limit=limit)
    )


@router.get(
    "/inventory/summary",
    response_model=InventorySummaryResponse,
    summary="Get illustrative snapshot inventory indicators",
)
def get_inventory_summary(
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(lambda: engine.get_inventory_summary(db, filters))


@router.get(
    "/inventory/reorder-alerts",
    response_model=InventoryReorderAlertsResponse,
    summary="Get snapshot-based reorder alerts",
)
def get_inventory_reorder_alerts(
    include_near_reorder: bool = Query(default=True),
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(
        lambda: engine.get_inventory_reorder_alerts(
            db, filters, include_near_reorder=include_near_reorder
        )
    )


@router.get(
    "/operations/summary",
    response_model=OperationsSummaryResponse,
    summary="Get operational and per-employee illustrative summaries",
)
def get_operations_summary(
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(lambda: engine.get_operations_summary(db, filters))


@router.get(
    "/insights",
    response_model=InsightsResponse,
    summary="Get deterministic rule-based business insights",
)
def get_analytics_insights(
    filters: AnalyticsFilterParams = Depends(parse_analytics_filters),
    db: Session = Depends(get_db),
    engine: BusinessAnalyticsEngine = Depends(get_analytics_engine),
) -> dict[str, Any]:
    return _execute_analytics_call(lambda: engine.get_insights(db, filters))
