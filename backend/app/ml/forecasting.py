"""Chronological, leakage-free sales forecasting module with baseline comparison."""

from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

from app.analytics.formatting import safe_round
from app.ml.evaluation import build_evaluation_report, evaluate_regression
from app.ml.feature_engineering import (
    build_sales_series,
    compute_next_step_sales_features,
    make_lagged_sales_features,
)
from app.ml.preprocessing import (
    InvalidMLRequestError,
    prepare_ml_dataframe,
    require_min_samples,
)

FORECAST_REQUIRED_COLUMNS: tuple[str, ...] = (
    "order_id",
    "order_date",
    "revenue_inr",
    "quantity",
)

MIN_RAW_POINTS = {"daily": 35, "weekly": 16}
MIN_HOLDOUT_POINTS = {"daily": 7, "weekly": 4}
MAX_HORIZON = {"daily": 60, "weekly": 12}
MODEL_VERSION = "1.0.0"
RANDOM_STATE = 42


@dataclass
class TrainedSalesForecastBundle:
    """Serializable forecast bundle saved cleanly to trusted model storage."""

    model_name: str
    model_type: str
    model_version: str
    granularity: Literal["daily", "weekly"]
    feature_names: list[str]
    selected_winner: Literal["random_forest", "moving_average_baseline", "previous_period_baseline"]
    pipeline: Pipeline | None
    last_history_date: str
    history_tail_dates: list[str]
    history_tail_revenues: list[float]
    holdout_residual_std: float
    training_period_start: str
    training_period_end: str
    training_sample_count: int
    test_sample_count: int
    evaluation_report: dict[str, Any]
    warnings: list[str]
    parameters: dict[str, Any]


def validate_forecast_request(
    granularity: Literal["daily", "weekly"],
    horizon: int,
) -> None:
    """Validate granularity and bounded forecast horizon."""
    if granularity not in ("daily", "weekly"):
        raise InvalidMLRequestError(
            f"Unsupported forecast granularity '{granularity}'. Expected 'daily' or 'weekly'."
        )
    max_h = MAX_HORIZON[granularity]
    if horizon < 1 or horizon > max_h:
        raise InvalidMLRequestError(
            f"Invalid {granularity} horizon {horizon}; allowed range is 1 to {max_h}."
        )


def train_sales_forecast_model(
    raw_df: pd.DataFrame,
    *,
    dataset_id: int,
    granularity: Literal["daily", "weekly"] = "daily",
    random_state: int = RANDOM_STATE,
) -> TrainedSalesForecastBundle:
    """Train and chronologically evaluate a sales revenue forecaster against baselines."""
    validate_forecast_request(granularity, horizon=1)
    prepared = prepare_ml_dataframe(
        raw_df,
        required_columns=FORECAST_REQUIRED_COLUMNS,
        context="sales forecasting",
    )

    series_df, prep_meta = build_sales_series(prepared.df, granularity=granularity)
    require_min_samples(
        len(series_df),
        MIN_RAW_POINTS[granularity],
        f"{granularity} sales forecasting",
    )

    model_df, feature_cols = make_lagged_sales_features(series_df, granularity=granularity)
    min_holdout = MIN_HOLDOUT_POINTS[granularity]
    require_min_samples(
        len(model_df),
        min_holdout + 12,
        f"{granularity} lagged feature matrix",
    )

    test_size = max(min_holdout, round(len(model_df) * 0.2))
    train_size = len(model_df) - test_size
    if train_size < 10:
        raise InvalidMLRequestError(
            f"Not enough training points ({train_size}) after reserving {test_size} holdout points."
        )

    train_df = model_df.iloc[:train_size].copy()
    test_df = model_df.iloc[train_size:].copy()

    X_train = train_df[feature_cols]
    y_train = train_df["revenue"].to_numpy(dtype=float)
    X_test = test_df[feature_cols]
    y_test = test_df["revenue"].to_numpy(dtype=float)

    # Baseline 1: Previous-period persistence (lag_1)
    prev_preds = test_df["lag_1"].to_numpy(dtype=float)
    prev_metrics = evaluate_regression(y_test, prev_preds)

    # Baseline 2: Historical moving average (rolling_mean_7 / rolling_mean_4)
    ma_col = "rolling_mean_4" if granularity == "weekly" else "rolling_mean_7"
    ma_preds = test_df[ma_col].to_numpy(dtype=float)
    ma_metrics = evaluate_regression(y_test, ma_preds)

    if ma_metrics["rmse"] <= prev_metrics["rmse"]:
        best_baseline_key: Literal["moving_average_baseline", "previous_period_baseline"] = (
            "moving_average_baseline"
        )
        best_baseline_name = (
            "Historical 4-Week Moving Average"
            if granularity == "weekly"
            else "Historical 7-Day Moving Average"
        )
        best_baseline_metrics = ma_metrics
        best_baseline_preds = ma_preds
    else:
        best_baseline_key = "previous_period_baseline"
        best_baseline_name = "Previous-Period Persistence Baseline"
        best_baseline_metrics = prev_metrics
        best_baseline_preds = prev_preds

    # Candidate ML model: RandomForestRegressor inside Pipeline (preprocessing fitted ONLY on train)
    rf_params = {
        "n_estimators": 150,
        "max_depth": 8,
        "min_samples_leaf": 3,
        "random_state": random_state,
    }
    candidate_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("regressor", RandomForestRegressor(**rf_params)),
        ]
    )
    candidate_pipeline.fit(X_train, y_train)
    rf_preds = candidate_pipeline.predict(X_test)
    rf_metrics = evaluate_regression(y_test, rf_preds)

    warnings = list(prepared.warnings)
    if prep_meta["excluded_missing_dates"] > 0:
        warnings.append(
            f"{prep_meta['excluded_missing_dates']} record(s) without valid order_date were excluded."
        )
    if prep_meta.get("excluded_missing_revenue", 0) > 0:
        warnings.append(
            f"{prep_meta['excluded_missing_revenue']} record(s) with missing revenue_inr were excluded."
        )
    if prep_meta.get("trimmed_partial_edge_weeks", 0) > 0:
        warnings.append(
            f"Excluded {prep_meta['trimmed_partial_edge_weeks']} incomplete boundary Mon-Sun week(s) "
            "to prevent partial-week volume distortion in lag and holdout metrics."
        )
    if prep_meta["zero_filled_periods"] > 0:
        warnings.append(
            f"{prep_meta['zero_filled_periods']} calendar {granularity} period(s) with no orders "
            "inside the dataset range were explicitly filled as 0.0 revenue."
        )

    span_days = int((series_df["ds"].max() - series_df["ds"].min()).days) + 1
    if span_days < 370:
        warnings.append(
            f"Training data spans {span_days} day(s) (~1 year or less); long-term annual seasonality "
            "cannot be reliably verified from single-year history."
        )

    # Compare RF against best baseline strictly on chronological holdout RMSE
    if rf_metrics["rmse"] < best_baseline_metrics["rmse"]:
        selected_winner: Literal[
            "random_forest", "moving_average_baseline", "previous_period_baseline"
        ] = "random_forest"
        selected_type = "RandomForestRegressor"
        selected_metrics = rf_metrics
        selected_preds = rf_preds

        # Refit final pipeline on full causal feature frame (X_all, y_all) for future inference
        final_pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median")),
                ("regressor", RandomForestRegressor(**rf_params)),
            ]
        )
        final_pipeline.fit(model_df[feature_cols], model_df["revenue"].to_numpy(dtype=float))
    else:
        selected_winner = best_baseline_key
        selected_type = best_baseline_name
        selected_metrics = best_baseline_metrics
        selected_preds = best_baseline_preds
        final_pipeline = None
        warnings.append(
            f"RandomForestRegressor holdout RMSE ({rf_metrics['rmse']}) did not outperform "
            f"{best_baseline_name} RMSE ({best_baseline_metrics['rmse']}); "
            "the simpler baseline model was selected automatically."
        )

    residuals = y_test - selected_preds
    residual_std = float(np.std(residuals, ddof=1)) if len(residuals) > 1 else float(np.abs(residuals[0]))

    split_methodology = (
        f"Chronological holdout split without shuffling: earliest {train_size} {granularity} "
        f"feature period(s) used for training, latest {test_size} period(s) reserved for evaluation. "
        "All lag/rolling features shifted by 1 step to eliminate future-data leakage."
    )
    limitations = (
        "Forecasts extrapolate historical revenue patterns assuming business structure remains stable. "
        "Uncertainty bands equal +/-1.96 * holdout residual std * sqrt(step) clamped >= 0 and "
        "reflect historical holdout variance rather than structural shock guarantees."
    )

    baseline_comparison = {
        "previous_period_baseline": prev_metrics,
        "moving_average_baseline": ma_metrics,
        "random_forest_candidate": rf_metrics,
        "selected_model": selected_type,
        "outperformed_baseline": selected_winner == "random_forest",
    }

    eval_report = build_evaluation_report(
        dataset_id=dataset_id,
        model_name="sales_forecast",
        model_type=selected_type,
        model_version=MODEL_VERSION,
        training_sample_count=train_size,
        test_sample_count=test_size,
        split_methodology=split_methodology,
        features=feature_cols,
        metrics=selected_metrics,
        limitations=limitations,
        baseline_comparison=baseline_comparison,
    )

    tail_len = min(len(series_df), 60 if granularity == "daily" else 26)
    tail_df = series_df.tail(tail_len)

    return TrainedSalesForecastBundle(
        model_name="sales_forecast",
        model_type=selected_type,
        model_version=MODEL_VERSION,
        granularity=granularity,
        feature_names=feature_cols,
        selected_winner=selected_winner,
        pipeline=final_pipeline,
        last_history_date=series_df["ds"].max().strftime("%Y-%m-%d"),
        history_tail_dates=[d.strftime("%Y-%m-%d") for d in tail_df["ds"]],
        history_tail_revenues=[safe_round(v, 2) for v in tail_df["revenue"].tolist()],
        holdout_residual_std=safe_round(residual_std, 2),
        training_period_start=series_df["ds"].min().strftime("%Y-%m-%d"),
        training_period_end=series_df["ds"].max().strftime("%Y-%m-%d"),
        training_sample_count=train_size,
        test_sample_count=test_size,
        evaluation_report=eval_report,
        warnings=warnings,
        parameters={
            "granularity": granularity,
            "random_state": random_state,
            "selected_winner": selected_winner,
            "duplicate_date_records": prep_meta["duplicate_date_records"],
            "zero_filled_periods": prep_meta["zero_filled_periods"],
            "trimmed_partial_edge_weeks": prep_meta.get("trimmed_partial_edge_weeks", 0),
            **({"rf_params": rf_params} if selected_winner == "random_forest" else {}),
        },
    )


def generate_sales_forecast_points(
    bundle: TrainedSalesForecastBundle,
    *,
    horizon: int,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Predict future revenue recursively using a trained/validated forecast bundle."""
    validate_forecast_request(bundle.granularity, horizon=horizon)

    warnings = list(bundle.warnings)
    if bundle.granularity == "daily" and horizon > 30:
        warnings.append(
            f"Requested {horizon}-day horizon exceeds 30 days on limited history; uncertainty widens over longer horizons."
        )
    if bundle.granularity == "weekly" and horizon > 8:
        warnings.append(
            f"Requested {horizon}-week horizon exceeds 8 weeks; multi-month uncertainty is high."
        )

    history_vals = [float(v) for v in bundle.history_tail_revenues]
    last_ts = pd.Timestamp(bundle.last_history_date)
    step_delta = pd.Timedelta(weeks=1) if bundle.granularity == "weekly" else pd.Timedelta(days=1)

    predictions: list[dict[str, Any]] = []
    for step in range(1, horizon + 1):
        target_ts = last_ts + (step_delta * step)
        feats = compute_next_step_sales_features(
            history_vals,
            target_ts,
            granularity=bundle.granularity,
        )

        if bundle.selected_winner == "random_forest" and bundle.pipeline is not None:
            row_df = pd.DataFrame([[feats[col] for col in bundle.feature_names]], columns=bundle.feature_names)
            pred_val = float(bundle.pipeline.predict(row_df)[0])
        elif bundle.selected_winner == "moving_average_baseline":
            ma_key = "rolling_mean_4" if bundle.granularity == "weekly" else "rolling_mean_7"
            pred_val = float(feats[ma_key])
        else:
            pred_val = float(feats["lag_1"])

        pred_val = max(0.0, pred_val)
        band = 1.96 * bundle.holdout_residual_std * float(np.sqrt(step))
        lower = max(0.0, pred_val - band)
        upper = pred_val + band

        predictions.append(
            {
                "date": target_ts.strftime("%Y-%m-%d"),
                "predicted_revenue": safe_round(pred_val, 2),
                "lower_bound": safe_round(lower, 2),
                "upper_bound": safe_round(upper, 2),
                "step": step,
            }
        )
        history_vals.append(pred_val)

    return predictions, warnings
