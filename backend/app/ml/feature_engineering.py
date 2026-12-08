"""Leakage-free time-series aggregation and lag feature engineering helpers."""

from typing import Literal

import numpy as np
import pandas as pd

DAILY_FEATURE_NAMES: tuple[str, ...] = (
    "day_of_week",
    "day_of_month",
    "month",
    "week_of_year",
    "lag_1",
    "lag_7",
    "rolling_mean_7",
    "rolling_std_7",
)

WEEKLY_FEATURE_NAMES: tuple[str, ...] = (
    "month",
    "week_of_year",
    "lag_1",
    "lag_4",
    "rolling_mean_4",
    "rolling_std_4",
)

SKU_WEEKLY_FEATURE_NAMES: tuple[str, ...] = (
    "week_of_year",
    "month",
    "lag_1",
    "lag_2",
    "lag_4",
    "rolling_mean_4",
)


def build_sales_series(
    df: pd.DataFrame,
    *,
    granularity: Literal["daily", "weekly"] = "daily",
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Aggregate revenue chronologically into a continuous daily or weekly calendar series.

    Missing calendar periods inside [min_date, max_date] are filled with 0.0 revenue/orders/units
    and counted explicitly in metadata (no future information is ever referenced).
    """
    work = df.copy()
    if not pd.api.types.is_datetime64_any_dtype(work["order_date"]):
        work["order_date"] = pd.to_datetime(work["order_date"], errors="coerce")
    excluded_missing_dates = int(work["order_date"].isna().sum())
    work = work.dropna(subset=["order_date"]).copy()
    if work.empty:
        return (
            pd.DataFrame(columns=["ds", "revenue", "orders", "units"]),
            {
                "excluded_missing_dates": excluded_missing_dates,
                "excluded_missing_revenue": 0,
                "duplicate_date_records": 0,
                "zero_filled_periods": 0,
                "trimmed_partial_edge_weeks": 0,
                "raw_dated_rows": 0,
            },
        )

    excluded_missing_revenue = int(work["revenue_inr"].isna().sum())
    work = work.dropna(subset=["revenue_inr"]).copy()
    if work.empty:
        return (
            pd.DataFrame(columns=["ds", "revenue", "orders", "units"]),
            {
                "excluded_missing_dates": excluded_missing_dates,
                "excluded_missing_revenue": excluded_missing_revenue,
                "duplicate_date_records": 0,
                "zero_filled_periods": 0,
                "trimmed_partial_edge_weeks": 0,
                "raw_dated_rows": 0,
            },
        )

    work["order_day"] = work["order_date"].dt.floor("D")
    raw_dated_rows = len(work)
    distinct_days = int(work["order_day"].nunique())
    duplicate_date_records = max(0, raw_dated_rows - distinct_days)

    trimmed_partial_edge_weeks = 0
    if granularity == "weekly":
        work["bucket_date"] = work["order_day"].dt.to_period("W-SUN").apply(
            lambda p: p.start_time
        )
        freq = "W-MON"
    else:
        work["bucket_date"] = work["order_day"]
        freq = "D"

    grouped = work.groupby("bucket_date", as_index=True).agg(
        revenue=("revenue_inr", "sum"),
        orders=("order_id", "nunique"),
        units=("quantity", "sum"),
    )
    grouped.index = pd.DatetimeIndex(grouped.index)
    grouped = grouped.sort_index()

    full_index = pd.date_range(
        start=grouped.index.min(),
        end=grouped.index.max(),
        freq=freq,
    )
    reindexed = grouped.reindex(full_index, fill_value=0.0)

    if granularity == "weekly" and work["order_day"].dt.day_of_week.nunique() >= 5:
        min_day = work["order_day"].min()
        max_day = work["order_day"].max()
        trimmed = reindexed
        dropped = 0
        if min_day.day_of_week != 0 and len(trimmed) > 16:
            trimmed = trimmed.iloc[1:]
            dropped += 1
        if max_day.day_of_week != 6 and len(trimmed) > 16:
            trimmed = trimmed.iloc[:-1]
            dropped += 1
        if len(trimmed) >= 16:
            reindexed = trimmed
            trimmed_partial_edge_weeks = dropped

    zero_filled_periods = int((reindexed["orders"] == 0).sum())

    series_df = reindexed.reset_index().rename(columns={"index": "ds"})
    series_df["revenue"] = series_df["revenue"].astype(float)
    series_df["orders"] = series_df["orders"].astype(int)
    series_df["units"] = series_df["units"].astype(int)

    meta = {
        "excluded_missing_dates": excluded_missing_dates,
        "excluded_missing_revenue": excluded_missing_revenue,
        "duplicate_date_records": duplicate_date_records,
        "zero_filled_periods": zero_filled_periods,
        "trimmed_partial_edge_weeks": trimmed_partial_edge_weeks,
        "raw_dated_rows": raw_dated_rows,
    }
    return series_df, meta


def make_lagged_sales_features(
    series_df: pd.DataFrame,
    *,
    granularity: Literal["daily", "weekly"] = "daily",
) -> tuple[pd.DataFrame, list[str]]:
    """Create strictly causal lag and rolling features using .shift(1) before rolling."""
    df = series_df.sort_values("ds").reset_index(drop=True).copy()
    past_rev = df["revenue"].shift(1)

    df["month"] = df["ds"].dt.month.astype(int)
    df["week_of_year"] = df["ds"].dt.isocalendar().week.astype(int)

    if granularity == "weekly":
        df["lag_1"] = past_rev
        df["lag_4"] = df["revenue"].shift(4)
        df["rolling_mean_4"] = past_rev.rolling(window=4, min_periods=4).mean()
        df["rolling_std_4"] = past_rev.rolling(window=4, min_periods=4).std(ddof=0).fillna(0.0)
        feature_cols = list(WEEKLY_FEATURE_NAMES)
    else:
        df["day_of_week"] = df["ds"].dt.day_of_week.astype(int)
        df["day_of_month"] = df["ds"].dt.day.astype(int)
        df["lag_1"] = past_rev
        df["lag_7"] = df["revenue"].shift(7)
        df["rolling_mean_7"] = past_rev.rolling(window=7, min_periods=7).mean()
        df["rolling_std_7"] = past_rev.rolling(window=7, min_periods=7).std(ddof=0).fillna(0.0)
        feature_cols = list(DAILY_FEATURE_NAMES)

    df_model = df.dropna(subset=feature_cols).reset_index(drop=True)
    return df_model, feature_cols


def compute_next_step_sales_features(
    history_revenues: list[float],
    target_date: pd.Timestamp,
    *,
    granularity: Literal["daily", "weekly"] = "daily",
) -> dict[str, float]:
    """Build single future-step feature vector strictly from prior actual/predicted values."""
    if granularity == "weekly":
        window = history_revenues[-4:]
        lag_1 = float(history_revenues[-1])
        lag_4 = float(history_revenues[-4]) if len(history_revenues) >= 4 else float(np.mean(window))
        roll_mean = float(np.mean(window))
        roll_std = float(np.std(window, ddof=0))
        return {
            "month": float(target_date.month),
            "week_of_year": float(target_date.isocalendar().week),
            "lag_1": lag_1,
            "lag_4": lag_4,
            "rolling_mean_4": roll_mean,
            "rolling_std_4": roll_std,
        }

    window = history_revenues[-7:]
    lag_1 = float(history_revenues[-1])
    lag_7 = float(history_revenues[-7]) if len(history_revenues) >= 7 else float(np.mean(window))
    roll_mean = float(np.mean(window))
    roll_std = float(np.std(window, ddof=0))
    return {
        "day_of_week": float(target_date.day_of_week),
        "day_of_month": float(target_date.day),
        "month": float(target_date.month),
        "week_of_year": float(target_date.isocalendar().week),
        "lag_1": lag_1,
        "lag_7": lag_7,
        "rolling_mean_7": roll_mean,
        "rolling_std_7": roll_std,
    }


def build_sku_weekly_series(
    df: pd.DataFrame,
    *,
    product_id: str,
    global_start: pd.Timestamp,
    global_end: pd.Timestamp,
) -> tuple[pd.DataFrame, int]:
    """Aggregate weekly units_sold for one SKU aligned to global calendar weeks."""
    sku_df = df.loc[df["product_id"] == product_id].dropna(subset=["order_date"]).copy()
    if sku_df.empty:
        return pd.DataFrame(columns=["ds", "units"]), 0

    sku_df["week_start"] = (
        sku_df["order_date"].dt.floor("D").dt.to_period("W-SUN").apply(lambda p: p.start_time)
    )
    active_weeks = int(sku_df["week_start"].nunique())

    grouped = sku_df.groupby("week_start", as_index=True)["quantity"].sum()
    grouped.index = pd.DatetimeIndex(grouped.index)

    full_weeks = pd.date_range(
        start=global_start.to_period("W-SUN").start_time,
        end=global_end.to_period("W-SUN").start_time,
        freq="W-MON",
    )
    reindexed = grouped.reindex(full_weeks, fill_value=0.0)
    if df["order_date"].dropna().dt.day_of_week.nunique() >= 5 and len(reindexed) > 22:
        trimmed = reindexed
        if global_start.day_of_week != 0 and len(trimmed) > 20:
            trimmed = trimmed.iloc[1:]
        if global_end.day_of_week != 6 and len(trimmed) > 20:
            trimmed = trimmed.iloc[:-1]
        if len(trimmed) >= 20:
            reindexed = trimmed

    series_df = (
        reindexed.reset_index()
        .rename(columns={"index": "ds", "quantity": "units"})
    )
    series_df["units"] = series_df["units"].astype(float)
    return series_df, active_weeks


def make_lagged_sku_features(series_df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Create strictly causal weekly lag features for SKU demand forecasting."""
    df = series_df.sort_values("ds").reset_index(drop=True).copy()
    past_units = df["units"].shift(1)

    df["week_of_year"] = df["ds"].dt.isocalendar().week.astype(int)
    df["month"] = df["ds"].dt.month.astype(int)
    df["lag_1"] = past_units
    df["lag_2"] = df["units"].shift(2)
    df["lag_4"] = df["units"].shift(4)
    df["rolling_mean_4"] = past_units.rolling(window=4, min_periods=4).mean()

    feature_cols = list(SKU_WEEKLY_FEATURE_NAMES)
    df_model = df.dropna(subset=feature_cols).reset_index(drop=True)
    return df_model, feature_cols


def compute_next_step_sku_features(
    history_units: list[float],
    target_week: pd.Timestamp,
) -> dict[str, float]:
    """Compute single future-week SKU features strictly from prior weekly values."""
    window4 = history_units[-4:]
    return {
        "week_of_year": float(target_week.isocalendar().week),
        "month": float(target_week.month),
        "lag_1": float(history_units[-1]),
        "lag_2": float(history_units[-2]) if len(history_units) >= 2 else float(history_units[-1]),
        "lag_4": float(history_units[-4]) if len(history_units) >= 4 else float(np.mean(window4)),
        "rolling_mean_4": float(np.mean(window4)),
    }
