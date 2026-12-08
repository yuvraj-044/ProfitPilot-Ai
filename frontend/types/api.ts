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
  invalid_numeric_values: Record<string, number>;
  range_violations: Record<string, number>;
  is_valid: boolean;
}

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

export interface DatasetMetadata {
  id: number;
  name: string;
  original_filename: string;
  file_type: string;
  row_count: number;
  column_count: number;
  upload_date: string;
  status: string;
  is_sample_dataset: boolean;
  created_at: string;
  updated_at: string;
}

export interface SampleDatasetLoadResponse {
  success: boolean;
  created: boolean;
  message: string;
  dataset: DatasetMetadata;
  validation_summary: DatasetValidationSummary;
}

export interface DatasetPreviewResponse {
  dataset_name: string;
  total_rows: number;
  returned_rows: number;
  limit: number;
  offset: number;
  columns: string[];
  records: Record<string, string | number | null>[];
}
