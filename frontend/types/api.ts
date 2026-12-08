export interface ApplicationStatus {
  name: string;
  version: string;
  environment: string;
  status: "running";
}

export interface BackendStatus {
  status: "ok";
}

export interface DatabaseStatus {
  status: "ok" | "error";
  connected: boolean;
  detail: string;
}

export interface DatasetAvailabilityStatus {
  available: boolean;
  registered_in_db: boolean;
  active_dataset_id: number | null;
  active_dataset_name: string | null;
  path: string;
  detail: string;
}

export interface GroqConfigStatus {
  provider: "groq";
  configured: boolean;
  api_key_present: boolean;
  model_configured: boolean;
  model: string | null;
  base_url: string;
  status: "configured" | "partially_configured" | "unconfigured";
  message: string;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  application: ApplicationStatus;
  backend: BackendStatus;
  database: DatabaseStatus;
  dataset: DatasetAvailabilityStatus;
  groq: GroqConfigStatus;
}

export interface DateRangeSummary {
  start: string | null;
  end: string | null;
}

export interface MissingValuesSummary {
  total_missing_cells: number;
  columns_with_missing: Record<string, number>;
}

export interface NumericValidationSummary {
  validated_columns: string[];
  invalid_numeric_values: dictLike;
  range_violations: dictLike;
  is_valid: boolean;
}

type dictLike = Record<string, number>;

export interface DatasetValidationSummary {
  available: boolean;
  dataset_name: string;
  original_filename: string;
  file_path: string;
  currency: string;
  row_count: number;
  column_count: number;
  columns: string[];
  missing_required_columns: string[];
  date_range: DateRangeSummary;
  invalid_order_dates: number;
  unique_orders: number;
  unique_customers: number;
  unique_products: number;
  unique_employees: number;
  unique_categories: number;
  unique_regions: number;
  unique_sales_channels: number;
  marketing_campaign_none_preserved: boolean;
  marketing_campaign_values: Record<string, number>;
  missing_values: MissingValuesSummary;
  numeric_validation: NumericValidationSummary;
  is_valid: boolean;
  registered_in_db: boolean;
  error: string | null;
}

export interface Dataset {
  id: number;
  name: string;
  dataset_name: string;
  original_filename: string;
  stored_filename: string;
  file_size: number;
  file_type: string;
  file_format: string;
  row_count: number;
  column_count: number;
  upload_date: string;
  upload_timestamp: string;
  last_updated_timestamp: string;
  status: string;
  validation_status: "pending" | "passed" | "passed_with_warnings" | "failed" | string;
  dataset_type: "retail_transactions" | "generic_csv" | string;
  is_active: boolean;
  is_sample_dataset: boolean;
  created_at: string;
  updated_at: string;
}

export interface PaginatedDatasetResponse {
  items: Dataset[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface DatasetPreview {
  dataset_id: number | null;
  dataset_name: string;
  total_rows: number;
  returned_rows: number;
  limit: number;
  offset: number;
  page: number;
  page_size: number;
  total_pages: number;
  columns: string[];
  missing_counts_in_slice: Record<string, number>;
  records: Record<string, string | number | null>[];
}

export type DatasetPreviewResponse = DatasetPreview;

export interface ColumnProfile {
  column_name: string;
  inferred_type: "integer" | "float" | "boolean" | "date" | "string" | "empty";
  non_null_count: number;
  missing_count: number;
  missing_pct: number;
  unique_count: number;
  sample_values: string[];
}

export interface DatasetQualitySummary {
  total_cells: number;
  total_missing_cells: number;
  completeness_pct: number;
  empty_row_count: number;
  empty_column_count: number;
  duplicate_column_names: string[];
  empty_column_names_count: number;
}

export interface DatasetProfile {
  dataset_id: number;
  dataset_name: string;
  dataset_type: string;
  row_count: number;
  column_count: number;
  columns: ColumnProfile[];
  missing_value_summary: MissingValuesSummary;
  duplicate_row_count: number;
  quality_summary: DatasetQualitySummary;
}

export interface ValidationIssue {
  code: string;
  severity: "error" | "warning";
  column: string | null;
  message: string;
  affected_count: number | null;
}

export interface RetailIntegritySummary {
  schema_matched: boolean;
  order_id_duplicates: number;
  invalid_order_dates: number;
  marketing_campaign_none_preserved: boolean;
  marketing_campaign_none_count: number;
  total_revenue_inr: number;
  total_cogs_inr: number;
  total_gross_profit_inr: number;
  total_shipping_cost_inr: number;
  total_operating_expense_inr: number;
  total_net_profit_inr: number;
  total_discount_amount_inr: number;
  formula_mismatches: Record<string, number>;
  data_limitations: string[];
}

export interface DatasetValidationReport {
  dataset_id: number;
  dataset_name: string;
  dataset_type: string;
  validation_status: "passed" | "passed_with_warnings" | "failed";
  errors: ValidationIssue[];
  warnings: ValidationIssue[];
  checks_passed: number;
  checks_failed: number;
  total_checks: number;
  detailed_results: {
    row_count?: number;
    column_count?: number;
    duplicate_row_count?: number;
    missing_value_summary?: MissingValuesSummary;
    quality_summary?: DatasetQualitySummary;
    retail_integrity?: RetailIntegritySummary;
  };
}

export interface DatasetUploadResponse {
  success: boolean;
  message: string;
  dataset_id: number;
  dataset: Dataset;
  validation_report: DatasetValidationReport;
}

export interface SampleDatasetLoadResponse {
  success: boolean;
  created: boolean;
  message: string;
  dataset: Dataset;
  validation_summary: DatasetValidationSummary;
}

export interface DatasetActivationResponse {
  success: boolean;
  message: string;
  active_dataset: Dataset;
  previous_active_dataset_id: number | null;
}

export interface DatasetDeleteResponse {
  success: boolean;
  message: string;
  deleted_dataset_id: number;
  was_active: boolean;
  file_deleted: boolean;
}

// =============================================================================
// Phase 5: Business Analytics Engine Contracts
// =============================================================================

export type TrendGranularity = "daily" | "weekly" | "monthly" | "quarterly";
export type ProductSortBy = "revenue" | "profit" | "units_sold";

export interface AnalyticsFilterState {
  start_date: string | null;
  end_date: string | null;
  region: string | null;
  city: string | null;
  category: string | null;
  product: string | null;
  sales_channel: string | null;
  customer_segment: string | null;
  payment_method: string | null;
  marketing_campaign: string | null;
}

export interface AnalyticsEnvelope {
  dataset_id: number;
  dataset_name: string;
  generated_at: string;
  applied_filters: AnalyticsFilterState;
  filtered_row_count: number;
  source_row_count: number;
  warnings: string[];
  methodology?: string | null;
}

export interface FilterDateBounds {
  min_date: string | null;
  max_date: string | null;
}

export interface FilterProductOption {
  product_id: string;
  product_name: string;
}

export interface FilterOptionsResponse extends AnalyticsEnvelope {
  date_bounds: FilterDateBounds;
  regions: string[];
  cities: string[];
  categories: string[];
  products: FilterProductOption[];
  sales_channels: string[];
  customer_segments: string[];
  payment_methods: string[];
  marketing_campaigns: string[];
}

export interface ExecutiveMetrics {
  row_count: number;
  total_revenue: number;
  total_cogs: number;
  gross_profit: number;
  shipping_costs: number;
  operating_expenses: number;
  net_profit: number;
  gross_profit_margin_pct: number;
  net_profit_margin_pct: number;
  total_discount_amount: number;
  average_discount_pct: number;
  total_orders: number;
  total_units_sold: number;
  average_order_value: number;
  average_selling_price: number;
  number_of_products: number;
  number_of_customers: number;
  number_of_regions: number;
  revenue_per_order: number;
  gross_profit_per_order: number;
  net_profit_per_order: number;
}

export interface PeriodWindow {
  start: string | null;
  end: string | null;
}

export interface PeriodMetricDelta {
  current: number;
  previous: number;
  absolute_delta: number;
  pct_delta: number | null;
}

export interface PeriodComparison {
  available: boolean;
  current_period: PeriodWindow | null;
  previous_period: PeriodWindow | null;
  incomplete_period_warning: string | null;
  deltas: Record<string, PeriodMetricDelta>;
  methodology: string | null;
}

export interface SalesTrendPoint {
  period: string;
  revenue: number;
  gross_profit: number;
  net_profit: number;
  orders: number;
  units_sold: number;
}

export interface ProductPerformanceItem {
  product_id: string;
  product_name: string;
  category: string | null;
  revenue: number;
  units_sold: number;
  orders: number;
  gross_profit: number;
  net_profit: number;
  gross_margin_pct: number;
  net_margin_pct: number;
  average_selling_price: number;
  revenue_share_pct: number;
}

export interface CategoryPerformanceItem {
  category: string;
  revenue: number;
  cogs: number;
  gross_profit: number;
  net_profit: number;
  gross_margin_pct: number;
  net_margin_pct: number;
  orders: number;
  units_sold: number;
  revenue_share_pct: number;
}

export interface RegionPerformanceItem {
  region: string;
  revenue: number;
  gross_profit: number;
  net_profit: number;
  net_margin_pct: number;
  orders: number;
  revenue_share_pct: number;
}

export interface CityPerformanceItem {
  city: string;
  region: string;
  revenue: number;
  net_profit: number;
  orders: number;
  revenue_share_pct: number;
}

export interface BusinessInsightItem {
  id: string;
  category: string;
  severity: "critical" | "warning" | "positive" | "info";
  title: string;
  summary: string;
  metric_label: string;
  metric_value: string;
  evidence: Record<string, unknown>;
  recommendation: string;
}

export interface OverviewAnalyticsResponse extends AnalyticsEnvelope {
  metrics: ExecutiveMetrics;
  period_comparison: PeriodComparison;
  trend_granularity: TrendGranularity;
  trends: SalesTrendPoint[];
  categories: CategoryPerformanceItem[];
  regions: RegionPerformanceItem[];
  top_products: ProductPerformanceItem[];
  insights: BusinessInsightItem[];
}

export interface SalesSummaryData {
  total_revenue: number;
  total_orders: number;
  total_units_sold: number;
  average_order_value: number;
  average_selling_price: number;
  average_discount_pct: number;
  total_discount_amount: number;
  number_of_products: number;
  number_of_customers: number;
  number_of_regions: number;
}

export interface SalesSummaryResponse extends AnalyticsEnvelope {
  summary: SalesSummaryData;
}

export interface SalesTrendsResponse extends AnalyticsEnvelope {
  granularity: TrendGranularity;
  excluded_missing_dates: number;
  points: SalesTrendPoint[];
}

export interface SalesProductsResponse extends AnalyticsEnvelope {
  sort_by: ProductSortBy;
  limit: number | null;
  items: ProductPerformanceItem[];
}

export interface SalesCategoriesResponse extends AnalyticsEnvelope {
  items: CategoryPerformanceItem[];
}

export interface SalesRegionsResponse extends AnalyticsEnvelope {
  regions: RegionPerformanceItem[];
  cities: CityPerformanceItem[];
  missing_city_records: number;
  missing_region_records: number;
}

export interface ChannelPerformanceItem {
  sales_channel: string;
  revenue: number;
  gross_profit: number;
  net_profit: number;
  net_margin_pct: number;
  orders: number;
  revenue_share_pct: number;
}

export interface SalesChannelsResponse extends AnalyticsEnvelope {
  items: ChannelPerformanceItem[];
}

export interface PaymentPerformanceItem {
  payment_method: string;
  revenue: number;
  orders: number;
  revenue_share_pct: number;
  order_share_pct: number;
}

export interface SalesPaymentsResponse extends AnalyticsEnvelope {
  items: PaymentPerformanceItem[];
}

export interface FinanceKpisData {
  revenue: number;
  cogs: number;
  gross_profit: number;
  shipping_expenses: number;
  operating_expenses: number;
  net_profit: number;
  gross_profit_margin_pct: number;
  net_profit_margin_pct: number;
  discount_amount: number;
  average_discount_pct: number;
  profit_per_order: number;
  revenue_per_order: number;
}

export interface FinanceSummaryResponse extends AnalyticsEnvelope {
  kpis: FinanceKpisData;
  revenue_vs_cogs: {
    revenue: number;
    cogs: number;
    gross_profit: number;
  };
  profit_by_category: CategoryPerformanceItem[];
  profit_by_region: RegionPerformanceItem[];
  disclaimer: string;
}

export interface FinanceTrendPoint {
  period: string;
  revenue: number;
  cogs: number;
  gross_profit: number;
  shipping_cost: number;
  operating_expense: number;
  net_profit: number;
  gross_margin_pct: number;
  net_margin_pct: number;
}

export interface FinanceTrendsResponse extends AnalyticsEnvelope {
  granularity: TrendGranularity;
  excluded_missing_dates: number;
  points: FinanceTrendPoint[];
}

export interface ExpenseBreakdownItem {
  component: string;
  amount: number;
  pct_of_revenue: number;
  pct_of_total_costs: number;
}

export interface FinanceExpensesResponse extends AnalyticsEnvelope {
  total_revenue: number;
  total_costs: number;
  net_profit: number;
  breakdown: ExpenseBreakdownItem[];
}

export interface DiscountBucketItem {
  bucket: string;
  orders: number;
  revenue_after_discounts: number;
  discount_amount: number;
  average_discount_pct: number;
  net_profit: number;
  net_margin_pct: number;
}

export interface FinanceDiscountsResponse extends AnalyticsEnvelope {
  threshold_pct: number;
  total_discount_amount: number;
  average_discount_pct: number;
  revenue_after_discounts: number;
  gross_revenue_before_discounts: number;
  discount_share_of_gross_revenue_pct: number;
  discounted_orders: number;
  zero_discount_orders: number;
  buckets: DiscountBucketItem[];
}

export interface CustomerSummaryData {
  total_customers: number;
  repeat_customers: number;
  one_time_customers: number;
  repeat_customer_rate_pct: number;
  total_orders: number;
  total_revenue: number;
  total_net_profit: number;
  revenue_per_customer: number;
  orders_per_customer: number;
  reference_date: string | null;
  missing_customer_id_records: number;
}

export interface CustomersSummaryResponse extends AnalyticsEnvelope {
  summary: CustomerSummaryData;
}

export interface CustomerSegmentItem {
  customer_segment: string;
  customers: number;
  repeat_customers: number;
  repeat_rate_pct: number;
  orders: number;
  units_sold: number;
  revenue: number;
  gross_profit: number;
  net_profit: number;
  net_margin_pct: number;
  average_order_value: number;
  revenue_per_customer: number;
  revenue_share_pct: number;
}

export interface CustomersSegmentsResponse extends AnalyticsEnvelope {
  items: CustomerSegmentItem[];
}

export interface TopCustomerItem {
  customer_id: string;
  customer_segment: string | null;
  region: string | null;
  orders: number;
  units_sold: number;
  revenue: number;
  gross_profit: number;
  net_profit: number;
  average_order_value: number;
  is_repeat_customer: boolean;
  last_order_date: string | null;
  days_since_last_order: number | null;
}

export interface CustomersTopResponse extends AnalyticsEnvelope {
  reference_date: string | null;
  limit: number;
  items: TopCustomerItem[];
}

export interface InventorySnapshotItem {
  product_id: string;
  product_name: string;
  category: string | null;
  snapshot_order_id: string | null;
  snapshot_order_date: string | null;
  stock_on_hand_at_order: number | null;
  reorder_level: number | null;
  stock_gap_to_reorder: number | null;
  snapshot_status: string;
  units_sold_in_scope: number;
  revenue_in_scope: number;
  orders_in_scope: number;
}

export interface InventorySummaryResponse extends AnalyticsEnvelope {
  products_tracked: number;
  out_of_stock_count: number;
  below_reorder_count: number;
  near_reorder_count: number;
  healthy_count: number;
  unknown_snapshot_count: number;
  total_snapshot_units: number;
  latest_snapshot_date: string | null;
  same_date_tie_products: number;
  same_date_tie_rows: number;
  missing_stock_records: number;
  missing_reorder_records: number;
  snapshots: InventorySnapshotItem[];
}

export interface InventoryReorderAlertsResponse extends AnalyticsEnvelope {
  alert_count: number;
  out_of_stock_count: number;
  below_reorder_count: number;
  near_reorder_count: number;
  same_date_tie_products: number;
  missing_stock_records: number;
  alerts: InventorySnapshotItem[];
}

export interface EmployeeOperationsItem {
  employee_id: string;
  employee_name: string;
  orders: number;
  units_sold: number;
  revenue: number;
  gross_profit: number;
  net_profit: number;
  net_margin_pct: number;
  recorded_hours: number;
  missing_hours_records: number;
  illustrative_revenue_per_hour: number;
  revenue_share_pct: number;
}

export interface OperationsSummaryResponse extends AnalyticsEnvelope {
  total_employees: number;
  total_orders: number;
  total_units_sold: number;
  total_revenue: number;
  total_gross_profit: number;
  total_net_profit: number;
  total_recorded_hours: number;
  average_hours_per_order: number;
  illustrative_revenue_per_recorded_hour: number;
  missing_hours_records: number;
  missing_employee_records: number;
  employees: EmployeeOperationsItem[];
}

export interface InsightsResponse extends AnalyticsEnvelope {
  count: number;
  insights: BusinessInsightItem[];
}

