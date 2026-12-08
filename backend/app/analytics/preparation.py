"""Centralized analytics DataFrame preparation, column verification, and missing-data tracking."""

from dataclasses import dataclass, field

import pandas as pd

NUMERIC_ANALYTICS_COLUMNS: tuple[str, ...] = (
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
    "employee_hours_for_order",
    "employee_monthly_sales_target_inr",
    "stock_on_hand_at_order",
    "reorder_level",
)

STRING_ANALYTICS_COLUMNS: tuple[str, ...] = (
    "order_id",
    "customer_id",
    "customer_segment",
    "product_id",
    "product_name",
    "category",
    "region",
    "city",
    "sales_channel",
    "payment_method",
    "marketing_campaign",
    "employee_id",
    "employee_name",
)


class MissingRequiredColumnsError(ValueError):
    """Raised when the active dataset lacks columns required for an analytics operation."""

    def __init__(self, missing_columns: list[str], context: str) -> None:
        self.missing_columns = missing_columns
        self.context = context
        cols_str = ", ".join(missing_columns)
        super().__init__(
            f"Active dataset is missing required column(s) for {context}: {cols_str}."
        )


@dataclass
class PreparedAnalyticsData:
    """Prepared analytics DataFrame with explicit metadata about exclusions and missingness."""

    df: pd.DataFrame
    source_row_count: int
    invalid_order_dates_count: int = 0
    invalid_numeric_counts: dict[str, int] = field(default_factory=dict)
    missing_value_counts: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def validate_required_columns(
    df: pd.DataFrame, required_columns: tuple[str, ...] | list[str], context: str
) -> None:
    """Verify all required columns exist in the DataFrame or raise a controlled error."""
    present = {str(c).strip() for c in df.columns}
    missing = [col for col in required_columns if col not in present]
    if missing:
        raise MissingRequiredColumnsError(missing, context)


def prepare_analytics_dataframe(raw_df: pd.DataFrame) -> PreparedAnalyticsData:
    """Prepare a copy of the loaded CSV DataFrame for deterministic analytics.

    - Never modifies the source CSV or mutates raw_df in place.
    - Preserves literal 'None' in marketing_campaign as a valid string category.
    - Converts blank/whitespace strings in string dimensions to pd.NA (never '0').
    - Parses order_date and numeric columns safely without dropping rows globally.
    """
    df = raw_df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    source_rows = len(df)

    warnings: list[str] = []
    missing_value_counts: dict[str, int] = {}
    invalid_numeric_counts: dict[str, int] = {}
    invalid_order_dates_count = 0

    # Trim string columns and convert truly empty cells to pd.NA while keeping 'None'
    for col in STRING_ANALYTICS_COLUMNS:
        if col not in df.columns:
            continue
        cleaned = df[col].astype(str).str.strip()
        empty_mask = (cleaned == "") | (df[col].isna())
        miss_count = int(empty_mask.sum())
        if miss_count > 0:
            missing_value_counts[col] = miss_count
        df[col] = cleaned.mask(empty_mask, pd.NA)

    # Parse order_date consistently
    if "order_date" in df.columns:
        raw_dates = df["order_date"].astype(str).str.strip()
        non_empty_date_mask = (raw_dates != "") & (~df["order_date"].isna())
        parsed_dates = pd.to_datetime(raw_dates, errors="coerce")
        invalid_order_dates_count = int((non_empty_date_mask & parsed_dates.isna()).sum())
        empty_dates = int((~non_empty_date_mask).sum())
        if empty_dates > 0:
            missing_value_counts["order_date"] = empty_dates
        if invalid_order_dates_count > 0:
            warnings.append(
                f"Detected {invalid_order_dates_count} unparseable order_date value(s); excluded from date-based aggregations."
            )
        df["order_date"] = parsed_dates

    # Parse numeric columns safely, keeping missing/invalid values as NaN (never 0)
    for col in NUMERIC_ANALYTICS_COLUMNS:
        if col not in df.columns:
            continue
        raw_vals = df[col].astype(str).str.strip()
        non_empty_mask = (raw_vals != "") & (~df[col].isna())
        parsed = pd.to_numeric(raw_vals, errors="coerce")
        invalid_cnt = int((non_empty_mask & parsed.isna()).sum())
        empty_cnt = int((~non_empty_mask).sum())
        if empty_cnt > 0:
            missing_value_counts[col] = empty_cnt
        if invalid_cnt > 0:
            invalid_numeric_counts[col] = invalid_cnt
            warnings.append(
                f"Column '{col}' has {invalid_cnt} non-numeric value(s) treated as missing."
            )
        df[col] = parsed

    if missing_value_counts:
        summary_parts = [f"{k}: {v}" for k, v in sorted(missing_value_counts.items())]
        warnings.append(
            f"Missing values preserved without zero-imputation ({', '.join(summary_parts)})."
        )

    return PreparedAnalyticsData(
        df=df,
        source_row_count=source_rows,
        invalid_order_dates_count=invalid_order_dates_count,
        invalid_numeric_counts=invalid_numeric_counts,
        missing_value_counts=missing_value_counts,
        warnings=warnings,
    )
