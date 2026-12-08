"""Product-level weekly demand prediction with strict data sufficiency guards."""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

from app.analytics.formatting import safe_round
from app.ml.evaluation import build_evaluation_report, evaluate_regression
from app.ml.feature_engineering import (
    build_sku_weekly_series,
    compute_next_step_sku_features,
    make_lagged_sku_features,
)
from app.ml.preprocessing import (
    InvalidMLRequestError,
    prepare_ml_dataframe,
    require_min_samples,
)

DEMAND_REQUIRED_COLUMNS: tuple[str, ...] = (
    "product_id",
    "product_name",
    "order_date",
    "quantity",
)

MIN_ACTIVE_WEEKS_PER_SKU = 12
MIN_TOTAL_WEEKS_TIMELINE = 20
MAX_WEEKLY_HORIZON = 8
MODEL_VERSION = "1.0.0"
RANDOM_STATE = 42


@dataclass
class TrainedSkuModel:
    """Trained per-SKU weekly demand predictor (RF or Moving Average baseline)."""

    product_id: str
    product_name: str
    category: str | None
    selected_model_type: str
    selected_winner: str
    pipeline: Pipeline | None
    feature_names: list[str]
    history_tail_weeks: list[str]
    history_tail_units: list[float]
    holdout_metrics: dict[str, Any]
    baseline_metrics: dict[str, Any]
    train_count: int
    test_count: int
    active_weeks: int


@dataclass
class TrainedDemandBundle:
    """Bundle storing validated per-SKU demand predictors plus insufficient-SKU explanations."""

    model_name: str
    model_type: str
    model_version: str
    sku_models: dict[str, TrainedSkuModel]
    skipped_skus: list[dict[str, Any]]
    last_history_week: str
    training_period_start: str
    training_period_end: str
    training_sample_count: int
    test_sample_count: int
    evaluation_report: dict[str, Any]
    warnings: list[str]
    parameters: dict[str, Any]


def train_product_demand_models(
    raw_df: pd.DataFrame,
    *,
    dataset_id: int,
    random_state: int = RANDOM_STATE,
) -> TrainedDemandBundle:
    """Evaluate and train per-SKU weekly demand models where history sufficiency permits."""
    prepared = prepare_ml_dataframe(
        raw_df,
        required_columns=DEMAND_REQUIRED_COLUMNS,
        context="product demand forecasting",
    )
    df = prepared.df
    warnings = list(prepared.warnings)

    missing_prod = int(df["product_id"].isna().sum())
    missing_dates = int(df["order_date"].isna().sum())
    if missing_prod > 0:
        warnings.append(f"{missing_prod} record(s) with missing product_id excluded.")
    if missing_dates > 0:
        warnings.append(f"{missing_dates} record(s) with missing order_date excluded.")

    work = df.dropna(subset=["product_id", "order_date"]).copy()
    if work.empty:
        require_min_samples(0, 1, "product demand forecasting")

    global_start = work["order_date"].min().floor("D")
    global_end = work["order_date"].max().floor("D")

    sku_meta = (
        work.groupby("product_id", as_index=False)
        .agg(
            product_name=("product_name", "first"),
            category=("category", "first") if "category" in work.columns else ("product_name", "first"),
            total_units=("quantity", "sum"),
        )
        .sort_values("total_units", ascending=False)
    )

    sku_models: dict[str, TrainedSkuModel] = {}
    skipped_skus: list[dict[str, Any]] = []

    rf_params = {
        "n_estimators": 120,
        "max_depth": 6,
        "min_samples_leaf": 2,
        "random_state": random_state,
    }

    total_train_obs = 0
    total_test_obs = 0
    rf_wins = 0
    baseline_wins = 0
    holdout_rmses: list[float] = []
    holdout_maes: list[float] = []

    for _, row in sku_meta.iterrows():
        pid = str(row["product_id"])
        pname = str(row["product_name"]) if pd.notna(row["product_name"]) else pid
        cat = str(row["category"]) if "category" in work.columns and pd.notna(row["category"]) else None

        series_df, active_weeks = build_sku_weekly_series(
            work,
            product_id=pid,
            global_start=global_start,
            global_end=global_end,
        )

        if len(series_df) < MIN_TOTAL_WEEKS_TIMELINE or active_weeks < MIN_ACTIVE_WEEKS_PER_SKU:
            skipped_skus.append(
                {
                    "product_id": pid,
                    "product_name": pname,
                    "category": cat,
                    "data_sufficiency": "insufficient",
                    "active_weeks": active_weeks,
                    "total_timeline_weeks": len(series_df),
                    "reason": (
                        f"Requires >= {MIN_ACTIVE_WEEKS_PER_SKU} active sales weeks and "
                        f">= {MIN_TOTAL_WEEKS_TIMELINE} timeline weeks; found {active_weeks} active "
                        f"week(s) over {len(series_df)} timeline week(s)."
                    ),
                }
            )
            continue

        model_df, feature_cols = make_lagged_sku_features(series_df)
        if len(model_df) < 14:
            skipped_skus.append(
                {
                    "product_id": pid,
                    "product_name": pname,
                    "category": cat,
                    "data_sufficiency": "insufficient",
                    "active_weeks": active_weeks,
                    "total_timeline_weeks": len(series_df),
                    "reason": f"Only {len(model_df)} lagged weekly samples available (minimum 14).",
                }
            )
            continue

        test_size = max(4, round(len(model_df) * 0.2))
        train_size = len(model_df) - test_size
        train_df = model_df.iloc[:train_size]
        test_df = model_df.iloc[train_size:]

        X_train = train_df[feature_cols]
        y_train = train_df["units"].to_numpy(dtype=float)
        X_test = test_df[feature_cols]
        y_test = test_df["units"].to_numpy(dtype=float)

        base_preds = test_df["rolling_mean_4"].to_numpy(dtype=float)
        base_metrics = evaluate_regression(y_test, base_preds)

        candidate = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median")),
                ("regressor", RandomForestRegressor(**rf_params)),
            ]
        )
        candidate.fit(X_train, y_train)
        rf_preds = candidate.predict(X_test)
        rf_metrics = evaluate_regression(y_test, rf_preds)

        if rf_metrics["rmse"] < base_metrics["rmse"]:
            winner = "random_forest"
            model_label = "RandomForestRegressor"
            chosen_metrics = rf_metrics
            rf_wins += 1

            final_pipe = Pipeline(
                steps=[
                    ("imputer", SimpleImputer(strategy="median")),
                    ("regressor", RandomForestRegressor(**rf_params)),
                ]
            )
            final_pipe.fit(model_df[feature_cols], model_df["units"].to_numpy(dtype=float))
        else:
            winner = "moving_average_baseline"
            model_label = "4-Week Moving Average Baseline"
            chosen_metrics = base_metrics
            final_pipe = None
            baseline_wins += 1

        total_train_obs += train_size
        total_test_obs += test_size
        holdout_rmses.append(float(chosen_metrics["rmse"]))
        holdout_maes.append(float(chosen_metrics["mae"]))

        tail_df = series_df.tail(16)
        sku_models[pid] = TrainedSkuModel(
            product_id=pid,
            product_name=pname,
            category=cat,
            selected_model_type=model_label,
            selected_winner=winner,
            pipeline=final_pipe,
            feature_names=feature_cols,
            history_tail_weeks=[d.strftime("%Y-%m-%d") for d in tail_df["ds"]],
            history_tail_units=[safe_round(v, 2) for v in tail_df["units"].tolist()],
            holdout_metrics=chosen_metrics,
            baseline_metrics=base_metrics,
            train_count=train_size,
            test_count=test_size,
            active_weeks=active_weeks,
        )

    if not sku_models:
        require_min_samples(
            0,
            1,
            "product demand forecasting (no SKU met the minimum active-week history threshold)",
        )

    last_week = max(m.history_tail_weeks[-1] for m in sku_models.values())
    warnings.append(
        "Product demand models use historical order_date quantities only; stock_on_hand_at_order "
        "is intentionally excluded because it is not full replenishment history."
    )

    agg_metrics = {
        "eligible_sku_count": len(sku_models),
        "insufficient_sku_count": len(skipped_skus),
        "random_forest_selected_count": rf_wins,
        "baseline_selected_count": baseline_wins,
        "mean_holdout_rmse_units": safe_round(float(np.mean(holdout_rmses)), 2),
        "mean_holdout_mae_units": safe_round(float(np.mean(holdout_maes)), 2),
    }
    limitations = (
        "Weekly SKU demand reflects observed order quantities without price-elasticity or stockout censoring adjustments. "
        "Sparse SKUs with fewer than 12 active weeks are excluded from prediction rather than fabricated."
    )

    eval_report = build_evaluation_report(
        dataset_id=dataset_id,
        model_name="demand_forecast",
        model_type="PerSKU_RandomForest_or_MovingAverage",
        model_version=MODEL_VERSION,
        training_sample_count=total_train_obs,
        test_sample_count=total_test_obs,
        split_methodology=(
            "Per-SKU chronological 80/20 weekly holdout split; RandomForestRegressor is selected for a SKU "
            "only if its holdout RMSE improves on the 4-week Moving Average baseline."
        ),
        features=list(next(iter(sku_models.values())).feature_names),
        metrics=agg_metrics,
        limitations=limitations,
    )

    return TrainedDemandBundle(
        model_name="demand_forecast",
        model_type="PerSKU_RandomForest_or_MovingAverage",
        model_version=MODEL_VERSION,
        sku_models=sku_models,
        skipped_skus=skipped_skus,
        last_history_week=last_week,
        training_period_start=global_start.strftime("%Y-%m-%d"),
        training_period_end=global_end.strftime("%Y-%m-%d"),
        training_sample_count=total_train_obs,
        test_sample_count=total_test_obs,
        evaluation_report=eval_report,
        warnings=warnings,
        parameters={
            "min_active_weeks_per_sku": MIN_ACTIVE_WEEKS_PER_SKU,
            "min_total_weeks_timeline": MIN_TOTAL_WEEKS_TIMELINE,
            "rf_params": rf_params,
        },
    )


def generate_sku_demand_forecasts(
    bundle: TrainedDemandBundle,
    *,
    horizon_weeks: int = 4,
    product_id: str | None = None,
) -> dict[str, Any]:
    """Generate future weekly unit predictions for eligible SKUs using saved models."""
    if horizon_weeks < 1 or horizon_weeks > MAX_WEEKLY_HORIZON:
        raise InvalidMLRequestError(
            f"horizon_weeks must be between 1 and {MAX_WEEKLY_HORIZON}; received {horizon_weeks}."
        )

    target_models = list(bundle.sku_models.values())
    if product_id and product_id.strip():
        pid = product_id.strip()
        if pid in bundle.sku_models:
            target_models = [bundle.sku_models[pid]]
        else:
            skipped_match = [s for s in bundle.skipped_skus if s["product_id"] == pid]
            if skipped_match:
                return {
                    "horizon_weeks": horizon_weeks,
                    "items": [],
                    "skipped_skus": skipped_match,
                    "warnings": [
                        f"Product {pid} could not be modeled due to insufficient weekly history."
                    ],
                }
            raise InvalidMLRequestError(f"Product '{pid}' not found in trained demand bundle.")

    items: list[dict[str, Any]] = []
    for sku in target_models:
        history_units = [float(u) for u in sku.history_tail_units]
        last_week_ts = pd.Timestamp(sku.history_tail_weeks[-1])

        forecast_points: list[dict[str, Any]] = []
        total_predicted = 0.0
        total_baseline = 0.0

        for step in range(1, horizon_weeks + 1):
            next_week_ts = last_week_ts + pd.Timedelta(weeks=step)
            feats = compute_next_step_sku_features(history_units, next_week_ts)
            baseline_step = max(0.0, float(feats["rolling_mean_4"]))

            if sku.selected_winner == "random_forest" and sku.pipeline is not None:
                row_df = pd.DataFrame(
                    [[feats[col] for col in sku.feature_names]], columns=sku.feature_names
                )
                pred_step = max(0.0, float(sku.pipeline.predict(row_df)[0]))
            else:
                pred_step = baseline_step

            forecast_points.append(
                {
                    "week_start": next_week_ts.strftime("%Y-%m-%d"),
                    "predicted_units": safe_round(pred_step, 1),
                    "baseline_units": safe_round(baseline_step, 1),
                }
            )
            total_predicted += pred_step
            total_baseline += baseline_step
            history_units.append(pred_step)

        items.append(
            {
                "product_id": sku.product_id,
                "product_name": sku.product_name,
                "category": sku.category,
                "data_sufficiency": "sufficient",
                "selected_model_type": sku.selected_model_type,
                "active_weeks": sku.active_weeks,
                "forecast_horizon_weeks": horizon_weeks,
                "predicted_total_units": safe_round(total_predicted, 1),
                "baseline_total_units": safe_round(total_baseline, 1),
                "historical_recent_weeks": [
                    {"week_start": w, "units": u}
                    for w, u in zip(sku.history_tail_weeks, sku.history_tail_units, strict=False)
                ],
                "forecast_weeks": forecast_points,
                "evaluation_metrics": sku.holdout_metrics,
                "baseline_metrics": sku.baseline_metrics,
                "limitations": (
                    "Weekly units prediction assumes recent historical order patterns without external stockout censoring."
                ),
            }
        )

    items.sort(key=lambda item: (-item["predicted_total_units"], item["product_id"]))
    return {
        "horizon_weeks": horizon_weeks,
        "items": items,
        "skipped_skus": bundle.skipped_skus,
        "warnings": list(bundle.warnings),
    }
