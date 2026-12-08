"""ML data preparation, column validation, and sufficiency error types."""

from dataclasses import dataclass, field

import pandas as pd

from app.analytics.preparation import (
    PreparedAnalyticsData,
    prepare_analytics_dataframe,
    validate_required_columns,
)


class InsufficientDataError(ValueError):
    """Raised when a dataset lacks sufficient records or history to safely train/run an ML model."""


class InvalidMLRequestError(ValueError):
    """Raised when ML request parameters (horizon, level, limits) are out of valid bounds."""


class DuplicateTrainingJobError(RuntimeError):
    """Raised when a concurrent training request is already running for the same dataset and model."""


@dataclass
class PreparedMLInput:
    """Validated ML input frame accompanied by explicit data quality exclusions and warnings."""

    df: pd.DataFrame
    source_row_count: int
    invalid_order_dates_count: int = 0
    invalid_numeric_counts: dict[str, int] = field(default_factory=dict)
    missing_value_counts: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def prepare_ml_dataframe(
    raw_df: pd.DataFrame,
    *,
    required_columns: tuple[str, ...],
    context: str,
) -> PreparedMLInput:
    """Copy and prepare raw dataset rows while enforcing required ML columns."""
    prepared: PreparedAnalyticsData = prepare_analytics_dataframe(raw_df)
    validate_required_columns(prepared.df, required_columns, context)
    return PreparedMLInput(
        df=prepared.df,
        source_row_count=prepared.source_row_count,
        invalid_order_dates_count=prepared.invalid_order_dates_count,
        invalid_numeric_counts=dict(prepared.invalid_numeric_counts),
        missing_value_counts=dict(prepared.missing_value_counts),
        warnings=list(prepared.warnings),
    )


def require_min_samples(count: int, minimum: int, context: str) -> None:
    """Fail cleanly with an informative message when observations fall below minimum threshold."""
    if count < minimum:
        raise InsufficientDataError(
            f"Insufficient data for {context}: found {count} usable observation(s), "
            f"minimum required is {minimum}."
        )
