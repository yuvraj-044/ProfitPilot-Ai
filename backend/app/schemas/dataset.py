"""Pydantic schemas for sample dataset inspection, preview, and registration."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class DateRangeSummary(BaseModel):
    """Start and end dates observed in the dataset."""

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
    """Validation and structural summary for the sample dataset."""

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


class DatasetPreviewResponse(BaseModel):
    """Limited preview of sample dataset rows."""

    dataset_name: str
    total_rows: int
    returned_rows: int
    limit: int
    offset: int
    columns: list[str]
    records: list[dict[str, Any]]


class DatasetMetadataResponse(BaseModel):
    """Persisted Dataset metadata record returned after registration."""

    id: int
    name: str
    original_filename: str
    file_type: str
    row_count: int
    column_count: int
    upload_date: datetime
    status: str
    is_sample_dataset: bool
    created_at: datetime
    updated_at: datetime


class SampleDatasetLoadResponse(BaseModel):
    """Response returned when registering the sample dataset in SQLite."""

    success: bool
    created: bool
    message: str
    dataset: DatasetMetadataResponse
    validation_summary: DatasetValidationSummary
