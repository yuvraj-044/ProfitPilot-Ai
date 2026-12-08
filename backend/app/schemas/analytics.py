"""Pydantic v2 response schemas for the Phase 5 Business Analytics API."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class AnalyticsFilterState(BaseModel):
    """Applied analytics query filter parameters."""

    start_date: str | None = None
    end_date: str | None = None
    region: str | None = None
    city: str | None = None
    category: str | None = None
    product: str | None = None
    sales_channel: str | None = None
    customer_segment: str | None = None
    payment_method: str | None = None
    marketing_campaign: str | None = None


class AnalyticsEnvelope(BaseModel):
    """Common envelope shared by all analytics responses."""

    dataset_id: int
    dataset_name: str
    generated_at: str
    applied_filters: AnalyticsFilterState
    filtered_row_count: int
    source_row_count: int
    warnings: list[str] = Field(default_factory=list)
    methodology: str | None = None


class FilterDateBounds(BaseModel):
    min_date: str | None = None
    max_date: str | None = None


class FilterProductOption(BaseModel):
    product_id: str
    product_name: str


class FilterOptionsResponse(AnalyticsEnvelope):
    date_bounds: FilterDateBounds
    regions: list[str] = Field(default_factory=list)
    cities: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    products: list[FilterProductOption] = Field(default_factory=list)
    sales_channels: list[str] = Field(default_factory=list)
    customer_segments: list[str] = Field(default_factory=list)
    payment_methods: list[str] = Field(default_factory=list)
    marketing_campaigns: list[str] = Field(default_factory=list)


class ExecutiveMetrics(BaseModel):
    row_count: int
    total_revenue: float
    total_cogs: float
    gross_profit: float
    shipping_costs: float
    operating_expenses: float
    net_profit: float
    gross_profit_margin_pct: float
    net_profit_margin_pct: float
    total_discount_amount: float
    average_discount_pct: float
    total_orders: int
    total_units_sold: int
    average_order_value: float
    average_selling_price: float
    number_of_products: int
    number_of_customers: int
    number_of_regions: int
    revenue_per_order: float
    gross_profit_per_order: float
    net_profit_per_order: float


class PeriodWindow(BaseModel):
    start: str | None = None
    end: str | None = None


class PeriodMetricDelta(BaseModel):
    current: float
    previous: float
    absolute_delta: float
    pct_delta: float | None = None


class PeriodComparison(BaseModel):
    available: bool
    current_period: PeriodWindow | None = None
    previous_period: PeriodWindow | None = None
    incomplete_period_warning: str | None = None
    deltas: dict[str, PeriodMetricDelta] = Field(default_factory=dict)
    methodology: str | None = None


class SalesTrendPoint(BaseModel):
    period: str
    revenue: float
    gross_profit: float
    net_profit: float
    orders: int
    units_sold: int


class ProductPerformanceItem(BaseModel):
    product_id: str
    product_name: str
    category: str | None = None
    revenue: float
    units_sold: int
    orders: int
    gross_profit: float
    net_profit: float
    gross_margin_pct: float
    net_margin_pct: float
    average_selling_price: float
    revenue_share_pct: float


class CategoryPerformanceItem(BaseModel):
    category: str
    revenue: float
    cogs: float
    gross_profit: float
    net_profit: float
    gross_margin_pct: float
    net_margin_pct: float
    orders: int
    units_sold: int
    revenue_share_pct: float


class RegionPerformanceItem(BaseModel):
    region: str
    revenue: float
    gross_profit: float
    net_profit: float
    net_margin_pct: float
    orders: int
    revenue_share_pct: float


class CityPerformanceItem(BaseModel):
    city: str
    region: str
    revenue: float
    net_profit: float
    orders: int
    revenue_share_pct: float


class BusinessInsightItem(BaseModel):
    id: str
    category: str
    severity: Literal["critical", "warning", "positive", "info"]
    title: str
    summary: str
    metric_label: str
    metric_value: str
    evidence: dict[str, Any] = Field(default_factory=dict)
    recommendation: str


class OverviewAnalyticsResponse(AnalyticsEnvelope):
    metrics: ExecutiveMetrics
    period_comparison: PeriodComparison
    trend_granularity: Literal["daily", "weekly", "monthly", "quarterly"]
    trends: list[SalesTrendPoint] = Field(default_factory=list)
    categories: list[CategoryPerformanceItem] = Field(default_factory=list)
    regions: list[RegionPerformanceItem] = Field(default_factory=list)
    top_products: list[ProductPerformanceItem] = Field(default_factory=list)
    insights: list[BusinessInsightItem] = Field(default_factory=list)


class SalesSummaryData(BaseModel):
    total_revenue: float
    total_orders: int
    total_units_sold: int
    average_order_value: float
    average_selling_price: float
    average_discount_pct: float
    total_discount_amount: float
    number_of_products: int
    number_of_customers: int
    number_of_regions: int


class SalesSummaryResponse(AnalyticsEnvelope):
    summary: SalesSummaryData


class SalesTrendsResponse(AnalyticsEnvelope):
    granularity: Literal["daily", "weekly", "monthly", "quarterly"]
    excluded_missing_dates: int
    points: list[SalesTrendPoint] = Field(default_factory=list)


class SalesProductsResponse(AnalyticsEnvelope):
    sort_by: Literal["revenue", "profit", "units_sold"]
    limit: int | None = None
    items: list[ProductPerformanceItem] = Field(default_factory=list)


class SalesCategoriesResponse(AnalyticsEnvelope):
    items: list[CategoryPerformanceItem] = Field(default_factory=list)


class SalesRegionsResponse(AnalyticsEnvelope):
    regions: list[RegionPerformanceItem] = Field(default_factory=list)
    cities: list[CityPerformanceItem] = Field(default_factory=list)
    missing_city_records: int
    missing_region_records: int


class ChannelPerformanceItem(BaseModel):
    sales_channel: str
    revenue: float
    gross_profit: float
    net_profit: float
    net_margin_pct: float
    orders: int
    revenue_share_pct: float


class SalesChannelsResponse(AnalyticsEnvelope):
    items: list[ChannelPerformanceItem] = Field(default_factory=list)


class PaymentPerformanceItem(BaseModel):
    payment_method: str
    revenue: float
    orders: int
    revenue_share_pct: float
    order_share_pct: float


class SalesPaymentsResponse(AnalyticsEnvelope):
    items: list[PaymentPerformanceItem] = Field(default_factory=list)


class FinanceKpisData(BaseModel):
    revenue: float
    cogs: float
    gross_profit: float
    shipping_expenses: float
    operating_expenses: float
    net_profit: float
    gross_profit_margin_pct: float
    net_profit_margin_pct: float
    discount_amount: float
    average_discount_pct: float
    profit_per_order: float
    revenue_per_order: float


class RevenueVsCogsData(BaseModel):
    revenue: float
    cogs: float
    gross_profit: float


class FinanceSummaryResponse(AnalyticsEnvelope):
    kpis: FinanceKpisData
    revenue_vs_cogs: RevenueVsCogsData
    profit_by_category: list[CategoryPerformanceItem] = Field(default_factory=list)
    profit_by_region: list[RegionPerformanceItem] = Field(default_factory=list)
    disclaimer: str


class FinanceTrendPoint(BaseModel):
    period: str
    revenue: float
    cogs: float
    gross_profit: float
    shipping_cost: float
    operating_expense: float
    net_profit: float
    gross_margin_pct: float
    net_margin_pct: float


class FinanceTrendsResponse(AnalyticsEnvelope):
    granularity: Literal["daily", "weekly", "monthly", "quarterly"]
    excluded_missing_dates: int
    points: list[FinanceTrendPoint] = Field(default_factory=list)


class ExpenseBreakdownItem(BaseModel):
    component: str
    amount: float
    pct_of_revenue: float
    pct_of_total_costs: float


class FinanceExpensesResponse(AnalyticsEnvelope):
    total_revenue: float
    total_costs: float
    net_profit: float
    breakdown: list[ExpenseBreakdownItem] = Field(default_factory=list)


class DiscountBucketItem(BaseModel):
    bucket: str
    orders: int
    revenue_after_discounts: float
    discount_amount: float
    average_discount_pct: float
    net_profit: float
    net_margin_pct: float


class FinanceDiscountsResponse(AnalyticsEnvelope):
    threshold_pct: float
    total_discount_amount: float
    average_discount_pct: float
    revenue_after_discounts: float
    gross_revenue_before_discounts: float
    discount_share_of_gross_revenue_pct: float
    discounted_orders: int
    zero_discount_orders: int
    buckets: list[DiscountBucketItem] = Field(default_factory=list)


class CustomerSummaryData(BaseModel):
    total_customers: int
    repeat_customers: int
    one_time_customers: int
    repeat_customer_rate_pct: float
    total_orders: int
    total_revenue: float
    total_net_profit: float
    revenue_per_customer: float
    orders_per_customer: float
    reference_date: str | None = None
    missing_customer_id_records: int


class CustomersSummaryResponse(AnalyticsEnvelope):
    summary: CustomerSummaryData


class CustomerSegmentItem(BaseModel):
    customer_segment: str
    customers: int
    repeat_customers: int
    repeat_rate_pct: float
    orders: int
    units_sold: int
    revenue: float
    gross_profit: float
    net_profit: float
    net_margin_pct: float
    average_order_value: float
    revenue_per_customer: float
    revenue_share_pct: float


class CustomersSegmentsResponse(AnalyticsEnvelope):
    items: list[CustomerSegmentItem] = Field(default_factory=list)


class TopCustomerItem(BaseModel):
    customer_id: str
    customer_segment: str | None = None
    region: str | None = None
    orders: int
    units_sold: int
    revenue: float
    gross_profit: float
    net_profit: float
    average_order_value: float
    is_repeat_customer: bool
    last_order_date: str | None = None
    days_since_last_order: int | None = None


class CustomersTopResponse(AnalyticsEnvelope):
    reference_date: str | None = None
    limit: int
    items: list[TopCustomerItem] = Field(default_factory=list)


class InventorySnapshotItem(BaseModel):
    product_id: str
    product_name: str
    category: str | None = None
    snapshot_order_id: str | None = None
    snapshot_order_date: str | None = None
    stock_on_hand_at_order: int | None = None
    reorder_level: int | None = None
    stock_gap_to_reorder: int | None = None
    snapshot_status: str
    units_sold_in_scope: int
    revenue_in_scope: float
    orders_in_scope: int


class InventorySummaryResponse(AnalyticsEnvelope):
    products_tracked: int
    out_of_stock_count: int
    below_reorder_count: int
    near_reorder_count: int
    healthy_count: int
    unknown_snapshot_count: int
    total_snapshot_units: int
    latest_snapshot_date: str | None = None
    same_date_tie_products: int
    same_date_tie_rows: int
    missing_stock_records: int
    missing_reorder_records: int
    snapshots: list[InventorySnapshotItem] = Field(default_factory=list)


class InventoryReorderAlertsResponse(AnalyticsEnvelope):
    alert_count: int
    out_of_stock_count: int
    below_reorder_count: int
    near_reorder_count: int
    same_date_tie_products: int
    missing_stock_records: int
    alerts: list[InventorySnapshotItem] = Field(default_factory=list)


class EmployeeOperationsItem(BaseModel):
    employee_id: str
    employee_name: str
    orders: int
    units_sold: int
    revenue: float
    gross_profit: float
    net_profit: float
    net_margin_pct: float
    recorded_hours: float
    missing_hours_records: int
    illustrative_revenue_per_hour: float
    revenue_share_pct: float


class OperationsSummaryResponse(AnalyticsEnvelope):
    total_employees: int
    total_orders: int
    total_units_sold: int
    total_revenue: float
    total_gross_profit: float
    total_net_profit: float
    total_recorded_hours: float
    average_hours_per_order: float
    illustrative_revenue_per_recorded_hour: float
    missing_hours_records: int
    missing_employee_records: int
    employees: list[EmployeeOperationsItem] = Field(default_factory=list)


class InsightsResponse(AnalyticsEnvelope):
    count: int
    insights: list[BusinessInsightItem] = Field(default_factory=list)
