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
