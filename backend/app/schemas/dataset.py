"""Pydantic schemas for dataset upload, profiling, validation, preview, and management."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class DateRangeSummary(BaseModel):
    """Start and end dates observed in a dataset."""

    start: str | None = None
    end: str | None = None


class MissingValuesSummary(BaseModel):
    """Missing values breakdown across dataset columns."""

    total_missing_cells: int
    columns_with_missing: dict[str, int]


class NumericValidationSummary(BaseModel):
    """Summary of numeric column validation checks."""

    validated_columns: list[str]
    invalid_numeric_values: dict[str, int]
    range_violations: dict[str, int]
    is_valid: bool


class DatasetValidationSummary(BaseModel):
    """Validation and structural summary for the bundled sample dataset."""

    available: bool
    dataset_name: str
    original_filename: str
    file_path: str
    currency: str = "INR"
    row_count: int = 0
    column_count: int = 0
    columns: list[str] = Field(default_factory=list)
    missing_required_columns: list[str] = Field(default_factory=list)
    date_range: DateRangeSummary = Field(default_factory=DateRangeSummary)
    invalid_order_dates: int = 0
    unique_orders: int = 0
    unique_customers: int = 0
    unique_products: int = 0
    unique_employees: int = 0
    unique_categories: int = 0
    unique_regions: int = 0
    unique_sales_channels: int = 0
    marketing_campaign_none_preserved: bool = False
    marketing_campaign_values: dict[str, int] = Field(default_factory=dict)
    missing_values: MissingValuesSummary = Field(
        default_factory=lambda: MissingValuesSummary(
            total_missing_cells=0, columns_with_missing={}
        )
    )
    numeric_validation: NumericValidationSummary = Field(
        default_factory=lambda: NumericValidationSummary(
            validated_columns=[],
            invalid_numeric_values={},
            range_violations={},
            is_valid=False,
        )
    )
    is_valid: bool = False
    registered_in_db: bool = False
    error: str | None = None


class DatasetMetadataResponse(BaseModel):
    """Persisted dataset metadata record (never exposes raw server filesystem paths)."""

    id: int
    name: str
    dataset_name: str
    original_filename: str
    stored_filename: str
    file_size: int
    file_type: str
    file_format: str
    row_count: int
    column_count: int
    upload_date: datetime
    upload_timestamp: datetime
    last_updated_timestamp: datetime
    status: str
    validation_status: str
    dataset_type: str
    is_active: bool
    is_sample_dataset: bool
    created_at: datetime
    updated_at: datetime


class PaginatedDatasetResponse(BaseModel):
    """Paginated list of registered datasets."""

    items: list[DatasetMetadataResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class DatasetPreviewResponse(BaseModel):
    """Bounded preview slice of dataset rows."""

    dataset_id: int | None = None
    dataset_name: str
    total_rows: int
    returned_rows: int
    limit: int
    offset: int
    page: int = 1
    page_size: int = 10
    total_pages: int = 1
    columns: list[str]
    missing_counts_in_slice: dict[str, int] = Field(default_factory=dict)
    records: list[dict[str, Any]]


class ColumnProfile(BaseModel):
    """Profiling metrics for a single CSV column."""

    column_name: str
    inferred_type: Literal["integer", "float", "boolean", "date", "string", "empty"]
    non_null_count: int
    missing_count: int
    missing_pct: float
    unique_count: int
    sample_values: list[str] = Field(default_factory=list)


class DatasetQualitySummary(BaseModel):
    """High-level data quality metrics for a dataset."""

    total_cells: int
    total_missing_cells: int
    completeness_pct: float
    empty_row_count: int
    empty_column_count: int
    duplicate_column_names: list[str] = Field(default_factory=list)
    empty_column_names_count: int = 0


class DatasetProfileResponse(BaseModel):
    """Structured dataset profile response."""

    dataset_id: int
    dataset_name: str
    dataset_type: str
    row_count: int
    column_count: int
    columns: list[ColumnProfile]
    missing_value_summary: MissingValuesSummary
    duplicate_row_count: int
    quality_summary: DatasetQualitySummary


class ValidationIssue(BaseModel):
    """Single validation error or warning entry."""

    code: str
    severity: Literal["error", "warning"]
    column: str | None = None
    message: str
    affected_count: int | None = None


class RetailIntegritySummary(BaseModel):
    """Dynamic formula and integrity checks for retail-schema CSVs (calculated, never hardcoded)."""

    schema_matched: bool
    order_id_duplicates: int = 0
    invalid_order_dates: int = 0
    marketing_campaign_none_preserved: bool = False
    marketing_campaign_none_count: int = 0
    total_revenue_inr: float = 0.0
    total_cogs_inr: float = 0.0
    total_gross_profit_inr: float = 0.0
    total_shipping_cost_inr: float = 0.0
    total_operating_expense_inr: float = 0.0
    total_net_profit_inr: float = 0.0
    total_discount_amount_inr: float = 0.0
    formula_mismatches: dict[str, int] = Field(default_factory=dict)
    data_limitations: list[str] = Field(default_factory=list)


class DatasetValidationReportResponse(BaseModel):
    """Structured dataset validation report."""

    dataset_id: int
    dataset_name: str
    dataset_type: str
    validation_status: Literal["passed", "passed_with_warnings", "failed"]
    errors: list[ValidationIssue] = Field(default_factory=list)
    warnings: list[ValidationIssue] = Field(default_factory=list)
    checks_passed: int
    checks_failed: int
    total_checks: int
    detailed_results: dict[str, Any] = Field(default_factory=dict)


class DatasetUploadResponse(BaseModel):
    """Response returned after secure CSV upload, storage, profiling, and validation."""

    success: bool
    message: str
    dataset_id: int
    dataset: DatasetMetadataResponse
    validation_report: DatasetValidationReportResponse


class SampleDatasetLoadResponse(BaseModel):
    """Response returned when registering the sample dataset in SQLite."""

    success: bool
    created: bool
    message: str
    dataset: DatasetMetadataResponse
    validation_summary: DatasetValidationSummary


class DatasetActivationResponse(BaseModel):
    """Response returned after switching the active dataset."""

    success: bool
    message: str
    active_dataset: DatasetMetadataResponse
    previous_active_dataset_id: int | None = None


class DatasetDeleteResponse(BaseModel):
    """Response returned after safely deleting a dataset."""

    success: bool
    message: str
    deleted_dataset_id: int
    was_active: bool
    file_deleted: bool
