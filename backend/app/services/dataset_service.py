"""Service for reading, validating, previewing, and registering the sample dataset."""

from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.dataset import Dataset
from app.schemas.dataset import (
    DatasetMetadataResponse,
    DatasetPreviewResponse,
    DatasetValidationSummary,
    DateRangeSummary,
    MissingValuesSummary,
    NumericValidationSummary,
    SampleDatasetLoadResponse,
)

SAMPLE_DATASET_NAME = "ProfitPilot Retail Business Sample (INR)"

REQUIRED_COLUMNS: tuple[str, ...] = (
    "order_id",
    "order_date",
    "customer_id",
    "customer_segment",
    "product_id",
    "product_name",
    "category",
    "region",
    "city",
    "sales_channel",
    "quantity",
    "unit_price_inr",
    "discount_pct",
    "discount_amount_inr",
    "revenue_inr",
    "unit_cost_inr",
    "cogs_inr",
    "gross_profit_inr",
    "shipping_cost_inr",
    "operating_expense_inr",
    "net_profit_inr",
    "payment_method",
    "marketing_campaign",
    "employee_id",
    "employee_name",
    "employee_hours_for_order",
    "employee_monthly_sales_target_inr",
    "stock_on_hand_at_order",
    "reorder_level",
)

NUMERIC_FIELD_RULES: dict[str, tuple[float | None, float | None]] = {
    "quantity": (1.0, None),
    "unit_price_inr": (0.0, None),
    "discount_pct": (0.0, 100.0),
    "discount_amount_inr": (0.0, None),
    "revenue_inr": (0.0, None),
    "unit_cost_inr": (0.0, None),
    "cogs_inr": (0.0, None),
    "gross_profit_inr": (None, None),
    "shipping_cost_inr": (0.0, None),
    "operating_expense_inr": (0.0, None),
    "net_profit_inr": (None, None),
    "employee_hours_for_order": (0.0, None),
    "employee_monthly_sales_target_inr": (0.0, None),
    "stock_on_hand_at_order": (0.0, None),
    "reorder_level": (0.0, None),
}


class DatasetNotFoundError(FileNotFoundError):
    """Raised when the sample CSV file is missing."""


class DatasetValidationError(ValueError):
    """Raised when the sample CSV fails required structural validation."""


def _read_csv_preserving_none_category(csv_path: Path) -> pd.DataFrame:
    """Read CSV safely while preserving literal 'None' strings (e.g. marketing_campaign).

    Using keep_default_na=False ensures 'None' is not coerced into NaN, while empty
    cells remain '' so missing-value accounting reflects truly blank entries.
    """
    return pd.read_csv(csv_path, dtype=str, keep_default_na=False)


def _count_missing_cells(df: pd.DataFrame) -> MissingValuesSummary:
    """Count empty/whitespace-only cells per column without treating 'None' as missing."""
    columns_with_missing: dict[str, int] = {}
    total_missing = 0
    for col in df.columns:
        missing_count = int((df[col].astype(str).str.strip() == "").sum())
        if missing_count > 0:
            columns_with_missing[col] = missing_count
            total_missing += missing_count
    return MissingValuesSummary(
        total_missing_cells=total_missing,
        columns_with_missing=columns_with_missing,
    )


def _validate_numeric_fields(df: pd.DataFrame) -> NumericValidationSummary:
    """Validate numeric fields for parseability and expected domain bounds."""
    validated_columns: list[str] = []
    invalid_numeric_values: dict[str, int] = {}
    range_violations: dict[str, int] = {}

    for col, (min_val, max_val) in NUMERIC_FIELD_RULES.items():
        if col not in df.columns:
            continue
        validated_columns.append(col)
        raw_series = df[col].astype(str).str.strip()
        non_empty_mask = raw_series != ""
        non_empty = raw_series[non_empty_mask]
        parsed = pd.to_numeric(non_empty, errors="coerce")

        invalid_count = int(parsed.isna().sum())
        if invalid_count > 0:
            invalid_numeric_values[col] = invalid_count

        valid_nums = parsed.dropna()
        violations = 0
        if min_val is not None:
            violations += int((valid_nums < min_val).sum())
        if max_val is not None:
            violations += int((valid_nums > max_val).sum())
        if violations > 0:
            range_violations[col] = violations

    is_valid = len(invalid_numeric_values) == 0 and len(range_violations) == 0
    return NumericValidationSummary(
        validated_columns=validated_columns,
        invalid_numeric_values=invalid_numeric_values,
        range_violations=range_violations,
        is_valid=is_valid,
    )


def _format_preview_value(col: str, raw_val: str) -> Any:
    """Convert raw CSV string cell into typed JSON-safe value for preview responses."""
    cleaned = raw_val.strip()
    if cleaned == "":
        return None
    if col == "quantity" or col in ("stock_on_hand_at_order", "reorder_level"):
        try:
            return int(float(cleaned))
        except ValueError:
            return cleaned
    if col in NUMERIC_FIELD_RULES:
        try:
            return round(float(cleaned), 2)
        except ValueError:
            return cleaned
    return cleaned


class DatasetService:
    """Encapsulates sample dataset inspection, validation, preview, and DB registration."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    @property
    def sample_csv_path(self) -> Path:
        """Return configured path to the primary sample CSV."""
        return Path(self._settings.sample_dataset_path)

    def is_sample_file_available(self) -> bool:
        """Return True iff the sample CSV file exists and is a regular file."""
        return self.sample_csv_path.is_file()

    def is_sample_registered(self, db: Session) -> bool:
        """Return True if the sample dataset is already registered in SQLite."""
        stmt = select(Dataset.id).where(Dataset.is_sample_dataset.is_(True))
        return db.execute(stmt).first() is not None

    def validate_and_summarize_sample(
        self, db: Session | None = None
    ) -> DatasetValidationSummary:
        """Read and validate the sample CSV without modifying the source file."""
        csv_path = self.sample_csv_path
        registered = self.is_sample_registered(db) if db is not None else False

        if not csv_path.is_file():
            return DatasetValidationSummary(
                available=False,
                dataset_name=SAMPLE_DATASET_NAME,
                original_filename=csv_path.name,
                file_path=str(csv_path),
                registered_in_db=registered,
                is_valid=False,
                error=f"Sample dataset CSV not found at {csv_path}.",
            )

        try:
            df = _read_csv_preserving_none_category(csv_path)
        except Exception as exc:  # pragma: no cover - defensive file I/O guard
            return DatasetValidationSummary(
                available=True,
                dataset_name=SAMPLE_DATASET_NAME,
                original_filename=csv_path.name,
                file_path=str(csv_path),
                registered_in_db=registered,
                is_valid=False,
                error=f"Failed to read sample CSV: {exc}",
            )

        columns = [str(c) for c in df.columns]
        missing_required = [col for col in REQUIRED_COLUMNS if col not in columns]
        missing_values = _count_missing_cells(df)
        numeric_validation = _validate_numeric_fields(df)

        # Parse order_date safely
        date_start: str | None = None
        date_end: str | None = None
        invalid_order_dates = 0
        if "order_date" in df.columns:
            raw_dates = df["order_date"].astype(str).str.strip()
            parsed_dates = pd.to_datetime(raw_dates, format="%Y-%m-%d", errors="coerce")
            invalid_order_dates = int(parsed_dates.isna().sum())
            valid_dates = parsed_dates.dropna()
            if not valid_dates.empty:
                date_start = valid_dates.min().strftime("%Y-%m-%d")
                date_end = valid_dates.max().strftime("%Y-%m-%d")

        def _nunique_non_empty(col_name: str) -> int:
            if col_name not in df.columns:
                return 0
            series = df[col_name].astype(str).str.strip()
            return int(series[series != ""].nunique())

        campaign_counts: dict[str, int] = {}
        none_preserved = False
        if "marketing_campaign" in df.columns:
            series = df["marketing_campaign"].astype(str).str.strip()
            non_empty = series[series != ""]
            campaign_counts = {
                str(k): int(v) for k, v in non_empty.value_counts().items()
            }
            none_preserved = campaign_counts.get("None", 0) > 0

        is_valid = (
            len(missing_required) == 0
            and invalid_order_dates == 0
            and numeric_validation.is_valid
            and len(df) > 0
        )

        return DatasetValidationSummary(
            available=True,
            dataset_name=SAMPLE_DATASET_NAME,
            original_filename=csv_path.name,
            file_path=str(csv_path),
            currency="INR",
            row_count=int(len(df)),
            column_count=int(len(columns)),
            columns=columns,
            missing_required_columns=missing_required,
            date_range=DateRangeSummary(start=date_start, end=date_end),
            invalid_order_dates=invalid_order_dates,
            unique_orders=_nunique_non_empty("order_id"),
            unique_customers=_nunique_non_empty("customer_id"),
            unique_products=_nunique_non_empty("product_id"),
            unique_employees=_nunique_non_empty("employee_id"),
            unique_categories=_nunique_non_empty("category"),
            unique_regions=_nunique_non_empty("region"),
            unique_sales_channels=_nunique_non_empty("sales_channel"),
            marketing_campaign_none_preserved=none_preserved,
            marketing_campaign_values=campaign_counts,
            missing_values=missing_values,
            numeric_validation=numeric_validation,
            is_valid=is_valid,
            registered_in_db=registered,
        )

    def get_sample_preview(
        self, limit: int = 10, offset: int = 0
    ) -> DatasetPreviewResponse:
        """Return a bounded slice of rows from the sample dataset."""
        csv_path = self.sample_csv_path
        if not csv_path.is_file():
            raise DatasetNotFoundError(
                f"Sample dataset CSV not found at {csv_path}."
            )

        df = _read_csv_preserving_none_category(csv_path)
        total_rows = int(len(df))
        sliced = df.iloc[offset : offset + limit]

        records: list[dict[str, Any]] = []
        for _, row in sliced.iterrows():
            record = {
                str(col): _format_preview_value(str(col), str(row[col]))
                for col in df.columns
            }
            records.append(record)

        return DatasetPreviewResponse(
            dataset_name=SAMPLE_DATASET_NAME,
            total_rows=total_rows,
            returned_rows=len(records),
            limit=limit,
            offset=offset,
            columns=[str(c) for c in df.columns],
            records=records,
        )

    def register_sample_dataset(self, db: Session) -> SampleDatasetLoadResponse:
        """Register the sample dataset in SQLite idempotently without duplicates."""
        summary = self.validate_and_summarize_sample(db=db)
        if not summary.available:
            raise DatasetNotFoundError(
                summary.error or f"Sample dataset CSV not found at {self.sample_csv_path}."
            )
        if not summary.is_valid:
            raise DatasetValidationError(
                "Sample dataset failed structural or numeric validation."
            )

        existing = db.execute(
            select(Dataset).where(Dataset.is_sample_dataset.is_(True))
        ).scalar_one_or_none()

        if existing is not None:
            summary.registered_in_db = True
            return SampleDatasetLoadResponse(
                success=True,
                created=False,
                message="Sample dataset is already registered in the database.",
                dataset=DatasetMetadataResponse.model_validate(
                    existing, from_attributes=True
                ),
                validation_summary=summary,
            )

        dataset = Dataset(
            name=summary.dataset_name,
            original_filename=summary.original_filename,
            file_type="csv",
            row_count=summary.row_count,
            column_count=summary.column_count,
            status="registered",
            is_sample_dataset=True,
        )
        db.add(dataset)
        try:
            db.commit()
            db.refresh(dataset)
            created = True
            message = "Sample dataset registered successfully."
        except IntegrityError:
            db.rollback()
            dataset = db.execute(
                select(Dataset).where(Dataset.name == summary.dataset_name)
            ).scalar_one()
            created = False
            message = "Sample dataset is already registered in the database."

        summary.registered_in_db = True
        return SampleDatasetLoadResponse(
            success=True,
            created=created,
            message=message,
            dataset=DatasetMetadataResponse.model_validate(
                dataset, from_attributes=True
            ),
            validation_summary=summary,
        )
