"""Dataset management service orchestrating upload, listing, preview, profiling, validation, activation, and deletion."""

import json
import math
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import UploadFile
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.dataset import Dataset
from app.schemas.dataset import (
    DatasetActivationResponse,
    DatasetDeleteResponse,
    DatasetMetadataResponse,
    DatasetPreviewResponse,
    DatasetProfileResponse,
    DatasetUploadResponse,
    DatasetValidationReportResponse,
    DatasetValidationSummary,
    DateRangeSummary,
    MissingValuesSummary,
    NumericValidationSummary,
    PaginatedDatasetResponse,
    SampleDatasetLoadResponse,
)
from app.services.csv_parser import CSVParseError, read_csv_safely
from app.services.storage_service import (
    StorageService,
    derive_dataset_name,
)
from app.services.validation_service import (
    RETAIL_NUMERIC_RULES,
    RETAIL_REQUIRED_COLUMNS,
    ValidationService,
)

SAMPLE_DATASET_NAME = "ProfitPilot Retail Business Sample (INR)"


class DatasetNotFoundError(LookupError):
    """Raised when a requested dataset record or sample file does not exist."""


class DatasetValidationError(ValueError):
    """Raised when a dataset fails required structural validation."""


class DatasetConflictError(RuntimeError):
    """Raised on duplicate/conflicting dataset operations."""


def _format_preview_value(col: str, raw_val: str) -> Any:
    """Convert raw CSV string cell into typed JSON-safe value for preview responses."""
    cleaned = raw_val.strip()
    if cleaned == "":
        return None
    if col in ("quantity", "stock_on_hand_at_order", "reorder_level"):
        try:
            return int(float(cleaned))
        except ValueError:
            return cleaned
    if col in RETAIL_NUMERIC_RULES:
        try:
            return round(float(cleaned), 2)
        except ValueError:
            return cleaned
    return cleaned


def _to_metadata_response(dataset: Dataset) -> DatasetMetadataResponse:
    """Convert Dataset ORM model into safe API metadata response."""
    return DatasetMetadataResponse(
        id=dataset.id,
        name=dataset.name,
        dataset_name=dataset.name,
        original_filename=dataset.original_filename,
        stored_filename=dataset.stored_filename,
        file_size=dataset.file_size,
        file_type=dataset.file_type,
        file_format=dataset.file_type,
        row_count=dataset.row_count,
        column_count=dataset.column_count,
        upload_date=dataset.upload_date,
        upload_timestamp=dataset.upload_date,
        last_updated_timestamp=dataset.updated_at,
        status=dataset.status,
        validation_status=dataset.validation_status,
        dataset_type=dataset.dataset_type,
        is_active=dataset.is_active,
        is_sample_dataset=dataset.is_sample_dataset,
        created_at=dataset.created_at,
        updated_at=dataset.updated_at,
    )


class DatasetService:
    """Central service for sample and uploaded dataset lifecycle management."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._storage = StorageService(settings=self._settings)
        self._validator = ValidationService()

    @property
    def sample_csv_path(self) -> Path:
        """Return configured path to the bundled sample CSV."""
        return Path(self._settings.sample_dataset_path)

    def is_sample_file_available(self) -> bool:
        """Return True iff the bundled sample CSV exists on disk."""
        return self.sample_csv_path.is_file()

    def is_sample_registered(self, db: Session) -> bool:
        """Return True if the sample dataset metadata record exists in SQLite."""
        stmt = select(Dataset.id).where(Dataset.is_sample_dataset.is_(True))
        return db.execute(stmt).first() is not None

    def _get_dataset_or_raise(self, db: Session, dataset_id: int) -> Dataset:
        dataset = db.get(Dataset, dataset_id)
        if dataset is None:
            raise DatasetNotFoundError(f"Dataset with ID {dataset_id} was not found.")
        return dataset

    def _unique_dataset_name(self, db: Session, base_name: str) -> str:
        """Ensure uploaded dataset name does not collide with existing DB records."""
        candidate = base_name
        suffix = 2
        while (
            db.execute(select(Dataset.id).where(Dataset.name == candidate)).first()
            is not None
        ):
            candidate = f"{base_name[:190]} ({suffix})"
            suffix += 1
        return candidate

    def validate_and_summarize_sample(
        self, db: Session | None = None
    ) -> DatasetValidationSummary:
        """Read and validate the bundled sample CSV without modifying the source file."""
        csv_path = self.sample_csv_path
        registered = self.is_sample_registered(db) if db is not None else False

        if not csv_path.is_file():
            return DatasetValidationSummary(
                available=False,
                dataset_name=SAMPLE_DATASET_NAME,
                original_filename=csv_path.name,
                file_path=csv_path.name,
                registered_in_db=registered,
                is_valid=False,
                error=f"Sample dataset CSV not found at {csv_path}.",
            )

        try:
            df = read_csv_safely(csv_path)
        except (CSVParseError, OSError, ValueError) as exc:
            return DatasetValidationSummary(
                available=True,
                dataset_name=SAMPLE_DATASET_NAME,
                original_filename=csv_path.name,
                file_path=csv_path.name,
                registered_in_db=registered,
                is_valid=False,
                error=f"Failed to read sample CSV: {exc}",
            )

        columns = [str(c) for c in df.columns]
        missing_required = [col for col in RETAIL_REQUIRED_COLUMNS if col not in columns]

        columns_with_missing: dict[str, int] = {}
        total_missing = 0
        for col in df.columns:
            miss = int((df[col].astype(str).str.strip() == "").sum())
            if miss > 0:
                columns_with_missing[str(col)] = miss
                total_missing += miss
        missing_values = MissingValuesSummary(
            total_missing_cells=total_missing,
            columns_with_missing=columns_with_missing,
        )

        validated_columns: list[str] = []
        invalid_numeric_values: dict[str, int] = {}
        range_violations: dict[str, int] = {}
        for col, (min_val, max_val) in RETAIL_NUMERIC_RULES.items():
            if col not in df.columns:
                continue
            validated_columns.append(col)
            raw_series = df[col].astype(str).str.strip()
            non_empty = raw_series[raw_series != ""]
            parsed = pd.to_numeric(non_empty, errors="coerce")
            invalid_cnt = int(parsed.isna().sum())
            if invalid_cnt > 0:
                invalid_numeric_values[col] = invalid_cnt
            valid_nums = parsed.dropna()
            violations = 0
            if min_val is not None:
                violations += int((valid_nums < min_val).sum())
            if max_val is not None:
                violations += int((valid_nums > max_val).sum())
            if violations > 0:
                range_violations[col] = violations

        numeric_validation = NumericValidationSummary(
            validated_columns=validated_columns,
            invalid_numeric_values=invalid_numeric_values,
            range_violations=range_violations,
            is_valid=len(invalid_numeric_values) == 0 and len(range_violations) == 0,
        )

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
            row_count=len(df),
            column_count=len(columns),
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

    def _build_preview_from_path(
        self,
        *,
        csv_path: Path,
        dataset_name: str,
        limit: int,
        offset: int,
        dataset_id: int | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> DatasetPreviewResponse:
        if not csv_path.is_file():
            raise DatasetNotFoundError(
                f"Dataset CSV file is missing for '{dataset_name}'."
            )

        df = read_csv_safely(csv_path)
        total_rows = len(df)
        sliced = df.iloc[offset : offset + limit]

        missing_counts_in_slice: dict[str, int] = {}
        records: list[dict[str, Any]] = []
        for _, row in sliced.iterrows():
            record: dict[str, Any] = {}
            for col in df.columns:
                col_str = str(col)
                raw_val = str(row[col])
                formatted = _format_preview_value(col_str, raw_val)
                if formatted is None:
                    missing_counts_in_slice[col_str] = (
                        missing_counts_in_slice.get(col_str, 0) + 1
                    )
                record[col_str] = formatted
            records.append(record)

        total_pages = max(1, math.ceil(total_rows / max(1, page_size)))
        return DatasetPreviewResponse(
            dataset_id=dataset_id,
            dataset_name=dataset_name,
            total_rows=total_rows,
            returned_rows=len(records),
            limit=limit,
            offset=offset,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            columns=[str(c) for c in df.columns],
            missing_counts_in_slice=missing_counts_in_slice,
            records=records,
        )

    def get_sample_preview(
        self, limit: int = 10, offset: int = 0
    ) -> DatasetPreviewResponse:
        """Return a bounded preview slice from the bundled sample CSV."""
        page = (offset // max(1, limit)) + 1
        return self._build_preview_from_path(
            csv_path=self.sample_csv_path,
            dataset_name=SAMPLE_DATASET_NAME,
            limit=limit,
            offset=offset,
            page=page,
            page_size=limit,
        )

    def register_sample_dataset(self, db: Session) -> SampleDatasetLoadResponse:
        """Register the bundled sample dataset idempotently without duplicating records."""
        summary = self.validate_and_summarize_sample(db=db)
        if not summary.available:
            raise DatasetNotFoundError(
                summary.error
                or f"Sample dataset CSV not found at {self.sample_csv_path}."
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
                dataset=_to_metadata_response(existing),
                validation_summary=summary,
            )

        has_active = (
            db.execute(
                select(Dataset.id).where(Dataset.is_active.is_(True))
            ).first()
            is not None
        )
        csv_path = self.sample_csv_path
        file_size = csv_path.stat().st_size

        dataset = Dataset(
            name=summary.dataset_name,
            original_filename=summary.original_filename,
            stored_filename=csv_path.name,
            file_path=str(csv_path.resolve()),
            file_size=file_size,
            file_type="csv",
            row_count=summary.row_count,
            column_count=summary.column_count,
            status="registered",
            validation_status="pending",
            dataset_type="retail_transactions",
            is_active=not has_active,
            is_sample_dataset=True,
        )
        db.add(dataset)
        try:
            db.flush()
            report = self._validator.validate_dataset(
                dataset_id=dataset.id,
                dataset_name=dataset.name,
                csv_path=csv_path,
            )
            dataset.validation_status = report.validation_status
            dataset.validation_summary_json = report.model_dump_json()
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
            dataset=_to_metadata_response(dataset),
            validation_summary=summary,
        )

    async def upload_dataset(
        self,
        db: Session,
        upload: UploadFile,
        *,
        requested_name: str | None = None,
        activate: bool = False,
    ) -> DatasetUploadResponse:
        """Persist an uploaded CSV securely, profile & validate it, and register metadata."""
        display_filename, stored_filename, stored_path, file_size = (
            await self._storage.save_validated_csv_upload(upload)
        )

        try:
            df = read_csv_safely(stored_path)
            base_name = derive_dataset_name(requested_name, display_filename)
            unique_name = self._unique_dataset_name(db, base_name)

            # Determine initial active state safely inside transaction
            if activate:
                db.execute(
                    update(Dataset)
                    .where(Dataset.is_active.is_(True))
                    .values(is_active=False)
                )
                should_activate = True
            else:
                has_active = (
                    db.execute(
                        select(Dataset.id).where(Dataset.is_active.is_(True))
                    ).first()
                    is not None
                )
                should_activate = not has_active

            dataset = Dataset(
                name=unique_name,
                original_filename=display_filename,
                stored_filename=stored_filename,
                file_path=str(stored_path),
                file_size=file_size,
                file_type="csv",
                row_count=len(df),
                column_count=len(df.columns),
                status="uploaded",
                validation_status="pending",
                dataset_type="generic_csv",
                is_active=should_activate,
                is_sample_dataset=False,
            )
            db.add(dataset)
            db.flush()

            report = self._validator.validate_dataset(
                dataset_id=dataset.id,
                dataset_name=dataset.name,
                csv_path=stored_path,
            )
            dataset.dataset_type = report.dataset_type
            dataset.validation_status = report.validation_status
            dataset.status = (
                "invalid" if report.validation_status == "failed" else "validated"
            )
            dataset.validation_summary_json = report.model_dump_json()

            db.commit()
            db.refresh(dataset)
        except Exception:
            db.rollback()
            self._storage.cleanup_failed_upload(stored_path)
            raise

        return DatasetUploadResponse(
            success=True,
            message=f"Dataset '{dataset.name}' uploaded and validated ({report.validation_status}).",
            dataset_id=dataset.id,
            dataset=_to_metadata_response(dataset),
            validation_report=report,
        )

    def list_datasets(
        self, db: Session, page: int = 1, page_size: int = 20
    ) -> PaginatedDatasetResponse:
        """Return paginated dataset metadata ordered with active dataset first, then newest."""
        total = int(db.execute(select(func.count()).select_from(Dataset)).scalar_one())
        total_pages = max(1, math.ceil(total / page_size))
        offset = (page - 1) * page_size

        stmt = (
            select(Dataset)
            .order_by(Dataset.is_active.desc(), Dataset.upload_date.desc(), Dataset.id.desc())
            .offset(offset)
            .limit(page_size)
        )
        rows = db.execute(stmt).scalars().all()

        return PaginatedDatasetResponse(
            items=[_to_metadata_response(r) for r in rows],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_dataset_metadata(
        self, db: Session, dataset_id: int
    ) -> DatasetMetadataResponse:
        """Return metadata for a single dataset by ID."""
        dataset = self._get_dataset_or_raise(db, dataset_id)
        return _to_metadata_response(dataset)

    def get_dataset_preview(
        self, db: Session, dataset_id: int, page: int = 1, page_size: int = 10
    ) -> DatasetPreviewResponse:
        """Return a bounded page of records for any registered dataset."""
        dataset = self._get_dataset_or_raise(db, dataset_id)
        offset = (page - 1) * page_size
        return self._build_preview_from_path(
            csv_path=Path(dataset.file_path),
            dataset_name=dataset.name,
            limit=page_size,
            offset=offset,
            dataset_id=dataset.id,
            page=page,
            page_size=page_size,
        )

    def get_dataset_profile(
        self, db: Session, dataset_id: int
    ) -> DatasetProfileResponse:
        """Compute and return column profile and missing/duplicate summary."""
        dataset = self._get_dataset_or_raise(db, dataset_id)
        csv_path = self._storage.resolve_managed_file(dataset.file_path)
        return self._validator.profile_dataframe(
            dataset_id=dataset.id,
            dataset_name=dataset.name,
            csv_path=csv_path,
        )

    def validate_dataset_by_id(
        self, db: Session, dataset_id: int
    ) -> DatasetValidationReportResponse:
        """Re-run dataset validation and update persisted validation status."""
        dataset = self._get_dataset_or_raise(db, dataset_id)
        csv_path = Path(dataset.file_path)
        report = self._validator.validate_dataset(
            dataset_id=dataset.id,
            dataset_name=dataset.name,
            csv_path=csv_path,
        )
        dataset.dataset_type = report.dataset_type
        dataset.validation_status = report.validation_status
        if not dataset.is_sample_dataset:
            dataset.status = (
                "invalid" if report.validation_status == "failed" else "validated"
            )
        dataset.validation_summary_json = report.model_dump_json()
        db.commit()
        db.refresh(dataset)
        return report

    def get_active_dataset(self, db: Session) -> DatasetMetadataResponse:
        """Return currently active dataset metadata or raise DatasetNotFoundError."""
        active = db.execute(
            select(Dataset).where(Dataset.is_active.is_(True))
        ).scalar_one_or_none()
        if active is None:
            raise DatasetNotFoundError("No active dataset is currently selected.")
        return _to_metadata_response(active)

    def activate_dataset(
        self, db: Session, dataset_id: int
    ) -> DatasetActivationResponse:
        """Switch active dataset atomically inside a database transaction."""
        target = self._get_dataset_or_raise(db, dataset_id)
        csv_path = Path(target.file_path)
        if not csv_path.is_file():
            raise DatasetNotFoundError(
                f"Cannot activate '{target.name}': backing CSV file is missing."
            )

        previous_active = db.execute(
            select(Dataset).where(Dataset.is_active.is_(True))
        ).scalar_one_or_none()
        previous_id = previous_active.id if previous_active is not None else None

        if previous_id == target.id:
            return DatasetActivationResponse(
                success=True,
                message=f"Dataset '{target.name}' is already active.",
                active_dataset=_to_metadata_response(target),
                previous_active_dataset_id=previous_id,
            )

        try:
            if previous_active is not None:
                previous_active.is_active = False
                db.flush()
            target.is_active = True
            db.commit()
            db.refresh(target)
        except SQLAlchemyError as exc:
            db.rollback()
            raise DatasetConflictError(
                f"Failed to switch active dataset: {exc.__class__.__name__}"
            ) from exc

        return DatasetActivationResponse(
            success=True,
            message=f"Activated dataset '{target.name}'.",
            active_dataset=_to_metadata_response(target),
            previous_active_dataset_id=previous_id,
        )

    def delete_dataset(
        self, db: Session, dataset_id: int
    ) -> DatasetDeleteResponse:
        """Delete a dataset record and its managed uploaded CSV file safely.

        Deletes the uploaded file from storage before removing DB metadata so an
        unmanaged orphan file is never left behind if file deletion fails.
        """
        target = self._get_dataset_or_raise(db, dataset_id)
        was_active = bool(target.is_active)

        file_deleted = False
        if not target.is_sample_dataset:
            file_deleted = self._storage.delete_managed_upload(target.file_path)

        try:
            db.delete(target)
            db.commit()
        except SQLAlchemyError as exc:
            db.rollback()
            raise DatasetConflictError(
                f"Failed to delete dataset metadata: {exc.__class__.__name__}"
            ) from exc

        return DatasetDeleteResponse(
            success=True,
            message=f"Deleted dataset '{target.name}'.",
            deleted_dataset_id=dataset_id,
            was_active=was_active,
            file_deleted=file_deleted,
        )

    def get_validation_report_json(self, dataset: Dataset) -> dict[str, Any] | None:
        """Deserialize cached validation summary JSON if present."""
        if not dataset.validation_summary_json:
            return None
        try:
            return json.loads(dataset.validation_summary_json)
        except json.JSONDecodeError:
            return None
