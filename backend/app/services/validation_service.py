"""Dataset profiling, structural validation, and retail schema consistency engine."""

import csv
import re
from pathlib import Path
from typing import Any, Literal

import pandas as pd

from app.schemas.dataset import (
    ColumnProfile,
    DatasetProfileResponse,
    DatasetQualitySummary,
    DatasetValidationReportResponse,
    MissingValuesSummary,
    RetailIntegritySummary,
    ValidationIssue,
)
from app.services.csv_parser import CSVParseError, read_csv_safely

RETAIL_REQUIRED_COLUMNS: tuple[str, ...] = (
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

RETAIL_NUMERIC_RULES: dict[str, tuple[float | None, float | None]] = {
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

RETAIL_DATA_LIMITATIONS: list[str] = [
    "stock_on_hand_at_order is an illustrative stock snapshot, not a complete inventory movement history.",
    "employee_hours_for_order contains simulated allocations.",
    "employee_monthly_sales_target_inr is transaction-level data and must not be summed as a monthly employee target.",
    "Missing city and marketing_campaign values remain visible in quality reports.",
    "The literal string 'None' in marketing_campaign is preserved as a valid no-campaign category.",
]

FORMULA_TOLERANCE = 0.02
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2})?.*)?$")
BOOL_LITERALS = {"true", "false", "yes", "no"}
NON_NEGATIVE_HINTS = ("quantity", "qty", "price", "cost", "stock", "reorder", "count")
PERCENT_HINTS = ("pct", "percent", "percentage")
DATE_NAME_HINTS = ("date", "_at", "timestamp")


def _extract_raw_headers(csv_path: Path) -> list[str]:
    """Read raw header row directly so duplicate/empty header names are detected accurately."""
    raw = csv_path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            text = raw.decode(encoding)
            lines = [line for line in text.splitlines() if line.strip() != ""]
            if not lines:
                return []
            return next(csv.reader([lines[0]]))
        except UnicodeDecodeError:
            continue
    return []


def _infer_column_type(
    non_empty: pd.Series,
) -> Literal["integer", "float", "boolean", "date", "string", "empty"]:
    """Infer semantic data type from non-empty string values."""
    if non_empty.empty:
        return "empty"

    stripped = non_empty.astype(str).str.strip()
    lowered = stripped.str.lower()

    if lowered.isin(BOOL_LITERALS).all():
        return "boolean"

    numeric = pd.to_numeric(stripped, errors="coerce")
    if numeric.notna().all():
        # Check whether all parsed numeric values are exact integers
        if (numeric % 1 == 0).all() and not stripped.str.contains(r"\.").any():
            return "integer"
        return "float"

    if stripped.str.match(DATE_PATTERN).all():
        parsed = pd.to_datetime(stripped, errors="coerce")
        if parsed.notna().all():
            return "date"

    return "string"


def _compute_missing_summary(df: pd.DataFrame) -> MissingValuesSummary:
    """Count truly empty/whitespace cells per column without coercing 'None'."""
    columns_with_missing: dict[str, int] = {}
    total_missing = 0
    for col in df.columns:
        missing_count = int((df[col].astype(str).str.strip() == "").sum())
        if missing_count > 0:
            columns_with_missing[str(col)] = missing_count
            total_missing += missing_count
    return MissingValuesSummary(
        total_missing_cells=total_missing,
        columns_with_missing=columns_with_missing,
    )


def _detect_retail_schema(raw_headers: list[str]) -> bool:
    """Return True when all expected retail dataset columns are present."""
    header_set = {h.strip() for h in raw_headers}
    return all(col in header_set for col in RETAIL_REQUIRED_COLUMNS)


class ValidationService:
    """Dedicated CSV profiling and validation engine."""

    def profile_dataframe(
        self,
        *,
        dataset_id: int,
        dataset_name: str,
        csv_path: Path,
        df: pd.DataFrame | None = None,
    ) -> DatasetProfileResponse:
        """Compute structural profile, missing-value breakdown, and duplicates."""
        raw_headers = _extract_raw_headers(csv_path)
        frame = df if df is not None else read_csv_safely(csv_path)
        row_count = len(frame)
        col_count = len(frame.columns)

        # Detect duplicate and empty header names from raw CSV header
        seen_headers: set[str] = set()
        duplicate_headers: list[str] = []
        empty_header_count = 0
        for h in raw_headers:
            cleaned = h.strip()
            if cleaned == "":
                empty_header_count += 1
                continue
            if cleaned in seen_headers and cleaned not in duplicate_headers:
                duplicate_headers.append(cleaned)
            seen_headers.add(cleaned)

        columns_profile: list[ColumnProfile] = []
        empty_column_count = 0

        for col in frame.columns:
            series = frame[col].astype(str).str.strip()
            non_empty = series[series != ""]
            non_null_count = len(non_empty)
            missing_count = int(row_count - non_null_count)
            missing_pct = (
                round((missing_count / row_count) * 100.0, 2) if row_count > 0 else 0.0
            )
            if non_null_count == 0:
                empty_column_count += 1

            inferred = _infer_column_type(non_empty)
            unique_count = int(non_empty.nunique())
            sample_values = [str(v) for v in non_empty.drop_duplicates().head(5).tolist()]

            columns_profile.append(
                ColumnProfile(
                    column_name=str(col),
                    inferred_type=inferred,
                    non_null_count=non_null_count,
                    missing_count=missing_count,
                    missing_pct=missing_pct,
                    unique_count=unique_count,
                    sample_values=sample_values,
                )
            )

        missing_summary = _compute_missing_summary(frame)

        # Count completely empty rows and completely duplicate rows (never deleting any)
        if row_count > 0 and col_count > 0:
            stripped_df = frame.apply(lambda s: s.astype(str).str.strip())
            empty_row_count = int((stripped_df == "").all(axis=1).sum())
            duplicate_row_count = int(stripped_df.duplicated(keep="first").sum())
        else:
            empty_row_count = 0
            duplicate_row_count = 0

        total_cells = row_count * col_count
        completeness_pct = (
            round(
                ((total_cells - missing_summary.total_missing_cells) / total_cells)
                * 100.0,
                2,
            )
            if total_cells > 0
            else 0.0
        )

        dataset_type = (
            "retail_transactions"
            if _detect_retail_schema(raw_headers)
            else "generic_csv"
        )

        return DatasetProfileResponse(
            dataset_id=dataset_id,
            dataset_name=dataset_name,
            dataset_type=dataset_type,
            row_count=row_count,
            column_count=col_count,
            columns=columns_profile,
            missing_value_summary=missing_summary,
            duplicate_row_count=duplicate_row_count,
            quality_summary=DatasetQualitySummary(
                total_cells=total_cells,
                total_missing_cells=missing_summary.total_missing_cells,
                completeness_pct=completeness_pct,
                empty_row_count=empty_row_count,
                empty_column_count=empty_column_count,
                duplicate_column_names=duplicate_headers,
                empty_column_names_count=empty_header_count,
            ),
        )

    def validate_dataset(
        self,
        *,
        dataset_id: int,
        dataset_name: str,
        csv_path: Path,
    ) -> DatasetValidationReportResponse:
        """Run file, structural, generic quality, and retail-specific validation checks."""
        errors: list[ValidationIssue] = []
        warnings: list[ValidationIssue] = []
        checks_passed = 0
        checks_failed = 0

        # A. File validation
        if not csv_path.is_file():
            errors.append(
                ValidationIssue(
                    code="file_missing",
                    severity="error",
                    message="Dataset file does not exist at expected storage path.",
                )
            )
            return DatasetValidationReportResponse(
                dataset_id=dataset_id,
                dataset_name=dataset_name,
                dataset_type="generic_csv",
                validation_status="failed",
                errors=errors,
                warnings=warnings,
                checks_passed=0,
                checks_failed=1,
                total_checks=1,
                detailed_results={"file_exists": False},
            )
        checks_passed += 1

        try:
            frame = read_csv_safely(csv_path)
            checks_passed += 1
        except (CSVParseError, FileNotFoundError, OSError) as exc:
            errors.append(
                ValidationIssue(
                    code="csv_parse_error",
                    severity="error",
                    message=str(exc),
                )
            )
            checks_failed += 1
            return DatasetValidationReportResponse(
                dataset_id=dataset_id,
                dataset_name=dataset_name,
                dataset_type="generic_csv",
                validation_status="failed",
                errors=errors,
                warnings=warnings,
                checks_passed=checks_passed,
                checks_failed=checks_failed,
                total_checks=checks_passed + checks_failed,
                detailed_results={"file_readable": False},
            )

        profile = self.profile_dataframe(
            dataset_id=dataset_id,
            dataset_name=dataset_name,
            csv_path=csv_path,
            df=frame,
        )
        qs = profile.quality_summary

        # B. Structural checks
        if profile.row_count == 0:
            errors.append(
                ValidationIssue(
                    code="empty_dataset",
                    severity="error",
                    message="CSV contains headers but zero data rows.",
                )
            )
            checks_failed += 1
        else:
            checks_passed += 1

        if qs.duplicate_column_names:
            errors.append(
                ValidationIssue(
                    code="duplicate_column_names",
                    severity="error",
                    message=f"Duplicate column names found: {', '.join(qs.duplicate_column_names)}.",
                    affected_count=len(qs.duplicate_column_names),
                )
            )
            checks_failed += 1
        else:
            checks_passed += 1

        if qs.empty_column_names_count > 0:
            errors.append(
                ValidationIssue(
                    code="empty_column_names",
                    severity="error",
                    message=f"Found {qs.empty_column_names_count} blank column header(s).",
                    affected_count=qs.empty_column_names_count,
                )
            )
            checks_failed += 1
        else:
            checks_passed += 1

        if qs.empty_column_count > 0:
            warnings.append(
                ValidationIssue(
                    code="empty_columns",
                    severity="warning",
                    message=f"{qs.empty_column_count} column(s) have no non-empty values.",
                    affected_count=qs.empty_column_count,
                )
            )

        if qs.empty_row_count > 0:
            warnings.append(
                ValidationIssue(
                    code="empty_rows",
                    severity="warning",
                    message=f"{qs.empty_row_count} completely empty row(s) detected.",
                    affected_count=qs.empty_row_count,
                )
            )

        # D. Duplicate detection (report only, never auto-delete)
        if profile.duplicate_row_count > 0:
            warnings.append(
                ValidationIssue(
                    code="duplicate_rows",
                    severity="warning",
                    message=f"{profile.duplicate_row_count} completely duplicate row(s) detected.",
                    affected_count=profile.duplicate_row_count,
                )
            )

        # E. Generic data quality checks
        for col, miss_count in profile.missing_value_summary.columns_with_missing.items():
            warnings.append(
                ValidationIssue(
                    code="missing_values",
                    severity="warning",
                    column=col,
                    message=f"Column '{col}' contains {miss_count} missing value(s).",
                    affected_count=miss_count,
                )
            )

        is_retail = profile.dataset_type == "retail_transactions"

        if not is_retail:
            # Generic type-consistency, negative-value, percentage, and date checks
            for col_prof in profile.columns:
                col = col_prof.column_name
                raw_col = frame[col].astype(str).str.strip()
                non_empty = raw_col[raw_col != ""]
                if non_empty.empty:
                    continue

                lower_name = col.lower()
                parsed_num = pd.to_numeric(non_empty, errors="coerce")
                num_ratio = float(parsed_num.notna().mean())

                if 0.7 <= num_ratio < 1.0:
                    bad_count = int(parsed_num.isna().sum())
                    warnings.append(
                        ValidationIssue(
                            code="inconsistent_numeric_type",
                            severity="warning",
                            column=col,
                            message=f"Column '{col}' appears numeric but has {bad_count} non-numeric value(s).",
                            affected_count=bad_count,
                        )
                    )

                if num_ratio >= 0.9:
                    valid_nums = parsed_num.dropna()
                    if any(h in lower_name for h in NON_NEGATIVE_HINTS) and "profit" not in lower_name:
                        neg_count = int((valid_nums < 0).sum())
                        if neg_count > 0:
                            warnings.append(
                                ValidationIssue(
                                    code="negative_value",
                                    severity="warning",
                                    column=col,
                                    message=f"Column '{col}' has {neg_count} negative value(s).",
                                    affected_count=neg_count,
                                )
                            )
                    if any(h in lower_name for h in PERCENT_HINTS):
                        out_pct = int(((valid_nums < 0) | (valid_nums > 100)).sum())
                        if out_pct > 0:
                            warnings.append(
                                ValidationIssue(
                                    code="invalid_percentage",
                                    severity="warning",
                                    column=col,
                                    message=f"Column '{col}' has {out_pct} percentage value(s) outside 0–100.",
                                    affected_count=out_pct,
                                )
                            )

                if any(h in lower_name for h in DATE_NAME_HINTS) or (
                    non_empty.str.match(DATE_PATTERN).mean() >= 0.7
                ):
                    parsed_dates = pd.to_datetime(non_empty, errors="coerce")
                    bad_dates = int(parsed_dates.isna().sum())
                    if bad_dates > 0:
                        warnings.append(
                            ValidationIssue(
                                code="invalid_dates",
                                severity="warning",
                                column=col,
                                message=f"Column '{col}' contains {bad_dates} invalid date value(s).",
                                affected_count=bad_dates,
                            )
                        )

        retail_summary: RetailIntegritySummary | None = None
        if is_retail:
            retail_summary, retail_errors, retail_warnings, r_pass, r_fail = (
                self._validate_retail_schema(frame)
            )
            errors.extend(retail_errors)
            warnings.extend(retail_warnings)
            checks_passed += r_pass
            checks_failed += r_fail

        validation_status: Literal["passed", "passed_with_warnings", "failed"]
        if errors:
            validation_status = "failed"
        elif warnings:
            validation_status = "passed_with_warnings"
        else:
            validation_status = "passed"

        detailed_results: dict[str, Any] = {
            "row_count": profile.row_count,
            "column_count": profile.column_count,
            "duplicate_row_count": profile.duplicate_row_count,
            "missing_value_summary": profile.missing_value_summary.model_dump(),
            "quality_summary": profile.quality_summary.model_dump(),
        }
        if retail_summary is not None:
            detailed_results["retail_integrity"] = retail_summary.model_dump()

        return DatasetValidationReportResponse(
            dataset_id=dataset_id,
            dataset_name=dataset_name,
            dataset_type=profile.dataset_type,
            validation_status=validation_status,
            errors=errors,
            warnings=warnings,
            checks_passed=checks_passed,
            checks_failed=checks_failed,
            total_checks=checks_passed + checks_failed,
            detailed_results=detailed_results,
        )

    def _validate_retail_schema(
        self, frame: pd.DataFrame
    ) -> tuple[
        RetailIntegritySummary,
        list[ValidationIssue],
        list[ValidationIssue],
        int,
        int,
    ]:
        """Run retail-specific schema, bounds, and financial formula consistency checks."""
        errors: list[ValidationIssue] = []
        warnings: list[ValidationIssue] = []
        passed = 0
        failed = 0

        # 1. order_id uniqueness expectation (report only, never delete)
        order_ids = frame["order_id"].astype(str).str.strip()
        dup_orders = int(order_ids[order_ids != ""].duplicated().sum())
        if dup_orders > 0:
            warnings.append(
                ValidationIssue(
                    code="duplicate_order_id",
                    severity="warning",
                    column="order_id",
                    message=f"Found {dup_orders} duplicate order_id value(s).",
                    affected_count=dup_orders,
                )
            )
        else:
            passed += 1

        # 2. order_date validity
        raw_dates = frame["order_date"].astype(str).str.strip()
        parsed_dates = pd.to_datetime(raw_dates, format="%Y-%m-%d", errors="coerce")
        invalid_dates = int(parsed_dates.isna().sum())
        if invalid_dates > 0:
            errors.append(
                ValidationIssue(
                    code="invalid_order_date",
                    severity="error",
                    column="order_date",
                    message=f"Found {invalid_dates} invalid order_date value(s).",
                    affected_count=invalid_dates,
                )
            )
            failed += 1
        else:
            passed += 1

        # 3. Numeric parseability and domain bounds
        numeric_cols: dict[str, pd.Series] = {}
        for col, (min_val, max_val) in RETAIL_NUMERIC_RULES.items():
            raw_series = frame[col].astype(str).str.strip()
            non_empty_mask = raw_series != ""
            parsed = pd.to_numeric(raw_series[non_empty_mask], errors="coerce")
            invalid_cnt = int(parsed.isna().sum())
            if invalid_cnt > 0:
                errors.append(
                    ValidationIssue(
                        code="invalid_numeric_value",
                        severity="error",
                        column=col,
                        message=f"Column '{col}' contains {invalid_cnt} non-numeric value(s).",
                        affected_count=invalid_cnt,
                    )
                )
                failed += 1
            else:
                passed += 1

            valid_vals = parsed.dropna()
            out_of_bounds = 0
            if min_val is not None:
                out_of_bounds += int((valid_vals < min_val).sum())
            if max_val is not None:
                out_of_bounds += int((valid_vals > max_val).sum())
            if out_of_bounds > 0:
                errors.append(
                    ValidationIssue(
                        code="out_of_range",
                        severity="error",
                        column=col,
                        message=f"Column '{col}' has {out_of_bounds} value(s) outside expected bounds.",
                        affected_count=out_of_bounds,
                    )
                )
                failed += 1
            else:
                passed += 1

            numeric_cols[col] = pd.to_numeric(raw_series, errors="coerce")

        # 4. Preserve 'None' in marketing_campaign
        campaigns = frame["marketing_campaign"].astype(str).str.strip()
        none_count = int((campaigns == "None").sum())
        none_preserved = none_count > 0

        # 5. Financial formula consistency checks (calculated dynamically, never hardcoded)
        formula_mismatches: dict[str, int] = {}
        qty = numeric_cols["quantity"]
        unit_price = numeric_cols["unit_price_inr"]
        disc_amt = numeric_cols["discount_amount_inr"]
        rev = numeric_cols["revenue_inr"]
        unit_cost = numeric_cols["unit_cost_inr"]
        cogs = numeric_cols["cogs_inr"]
        gp = numeric_cols["gross_profit_inr"]
        ship = numeric_cols["shipping_cost_inr"]
        opex = numeric_cols["operating_expense_inr"]
        np_col = numeric_cols["net_profit_inr"]

        rev_expected = qty * unit_price - disc_amt
        rev_mismatch = int(((rev - rev_expected).abs() > FORMULA_TOLERANCE).fillna(False).sum())
        formula_mismatches["revenue_inr"] = rev_mismatch

        cogs_expected = qty * unit_cost
        cogs_mismatch = int(((cogs - cogs_expected).abs() > FORMULA_TOLERANCE).fillna(False).sum())
        formula_mismatches["cogs_inr"] = cogs_mismatch

        gp_expected = rev - cogs
        gp_mismatch = int(((gp - gp_expected).abs() > FORMULA_TOLERANCE).fillna(False).sum())
        formula_mismatches["gross_profit_inr"] = gp_mismatch

        np_expected = gp - ship - opex
        np_mismatch = int(((np_col - np_expected).abs() > FORMULA_TOLERANCE).fillna(False).sum())
        formula_mismatches["net_profit_inr"] = np_mismatch

        for field_name, mismatch_count in formula_mismatches.items():
            if mismatch_count > 0:
                warnings.append(
                    ValidationIssue(
                        code="financial_formula_mismatch",
                        severity="warning",
                        column=field_name,
                        message=f"Found {mismatch_count} row(s) where '{field_name}' differs from formula expectations.",
                        affected_count=mismatch_count,
                    )
                )
                failed += 1
            else:
                passed += 1

        summary = RetailIntegritySummary(
            schema_matched=True,
            order_id_duplicates=dup_orders,
            invalid_order_dates=invalid_dates,
            marketing_campaign_none_preserved=none_preserved,
            marketing_campaign_none_count=none_count,
            total_revenue_inr=round(float(rev.sum()), 2),
            total_cogs_inr=round(float(cogs.sum()), 2),
            total_gross_profit_inr=round(float(gp.sum()), 2),
            total_shipping_cost_inr=round(float(ship.sum()), 2),
            total_operating_expense_inr=round(float(opex.sum()), 2),
            total_net_profit_inr=round(float(np_col.sum()), 2),
            total_discount_amount_inr=round(float(disc_amt.sum()), 2),
            formula_mismatches=formula_mismatches,
            data_limitations=list(RETAIL_DATA_LIMITATIONS),
        )

        return summary, errors, warnings, passed, failed
