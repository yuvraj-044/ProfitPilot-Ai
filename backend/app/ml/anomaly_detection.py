"""Unsupervised Isolation Forest anomaly detection with human-readable explanations."""

from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.analytics.formatting import safe_int, safe_round
from app.ml.evaluation import build_evaluation_report, evaluate_anomaly_detection
from app.ml.preprocessing import (
    InvalidMLRequestError,
    prepare_ml_dataframe,
    require_min_samples,
)

ANOMALY_REQUIRED_COLUMNS: tuple[str, ...] = (
    "order_id",
    "order_date",
    "revenue_inr",
    "discount_pct",
    "gross_profit_inr",
    "net_profit_inr",
    "quantity",
)

TRANSACTION_FEATURES: tuple[str, ...] = (
    "revenue_inr",
    "discount_pct",
    "gross_profit_inr",
    "net_profit_inr",
    "quantity",
)

DAILY_FEATURES: tuple[str, ...] = (
    "daily_revenue",
    "order_volume",
    "avg_discount_pct",
    "gross_profit",
    "net_profit",
)

MODEL_VERSION = "1.0.0"
RANDOM_STATE = 42
MIN_ANOMALY_SAMPLES = {"transaction": 30, "daily": 21}


@dataclass
class TrainedAnomalyBundle:
    """Trained Isolation Forest artifact and scored unusual observations."""

    model_name: str
    model_type: str
    model_version: str
    granularity: Literal["transaction", "daily"]
    feature_names: list[str]
    pipeline: Pipeline
    contamination: float
    training_period_start: str | None
    training_period_end: str | None
    training_sample_count: int
    evaluation_report: dict[str, Any]
    anomalies: list[dict[str, Any]]
    total_flagged: int
    excluded_missing_feature_rows: int
    warnings: list[str]
    parameters: dict[str, Any]


def _explain_row(
    row_values: dict[str, float],
    medians: dict[str, float],
    stds: dict[str, float],
    feature_names: list[str],
) -> str:
    """Explain flagged observation strictly via observed numeric deviations (non-causal)."""
    reasons: list[tuple[float, str]] = []
    for col in feature_names:
        val = row_values[col]
        med = medians[col]
        std = stds[col]
        if std <= 1e-9:
            continue
        z = (val - med) / std
        if abs(z) >= 1.5:
            direction = "above" if z > 0 else "below"
            reasons.append(
                (
                    abs(z),
                    f"{col} ({val:,.2f}) is {abs(z):.1f}x std {direction} typical median ({med:,.2f})",
                )
            )
    reasons.sort(key=lambda item: -item[0])
    if not reasons:
        return (
            "Unusual multi-feature combination detected by Isolation Forest relative to overall "
            "distribution; inspect recorded transaction metrics."
        )
    top_reasons = "; ".join(msg for _, msg in reasons[:2])
    return f"Unusual observation requiring review: {top_reasons}."


def train_and_detect_anomalies(
    raw_df: pd.DataFrame,
    *,
    dataset_id: int,
    granularity: Literal["transaction", "daily"] = "transaction",
    contamination: float = 0.03,
    random_state: int = RANDOM_STATE,
) -> TrainedAnomalyBundle:
    """Fit Isolation Forest on strictly numeric business metrics and rank unusual observations."""
    if granularity not in ("transaction", "daily"):
        raise InvalidMLRequestError(
            f"Invalid granularity '{granularity}'. Expected 'transaction' or 'daily'."
        )
    if contamination <= 0.0 or contamination > 0.25:
        raise InvalidMLRequestError(
            f"Contamination must be between (0.0, 0.25]; received {contamination}."
        )

    prepared = prepare_ml_dataframe(
        raw_df,
        required_columns=ANOMALY_REQUIRED_COLUMNS,
        context="anomaly detection",
    )
    df = prepared.df
    warnings = list(prepared.warnings)

    if granularity == "daily":
        dated = df.dropna(subset=["order_date"]).copy()
        excluded_missing = int(df["order_date"].isna().sum())
        if excluded_missing > 0:
            warnings.append(
                f"{excluded_missing} record(s) without valid order_date excluded from daily anomaly aggregation."
            )
        dated["order_day"] = dated["order_date"].dt.floor("D")
        work = (
            dated.groupby("order_day", as_index=False)
            .agg(
                daily_revenue=("revenue_inr", "sum"),
                order_volume=("order_id", "nunique"),
                avg_discount_pct=("discount_pct", "mean"),
                gross_profit=("gross_profit_inr", "sum"),
                net_profit=("net_profit_inr", "sum"),
            )
            .sort_values("order_day")
            .reset_index(drop=True)
        )
        feature_names = list(DAILY_FEATURES)
        excluded_missing_feature_rows = excluded_missing
        period_start = work["order_day"].min().strftime("%Y-%m-%d") if not work.empty else None
        period_end = work["order_day"].max().strftime("%Y-%m-%d") if not work.empty else None
    else:
        feature_names = list(TRANSACTION_FEATURES)
        valid_mask = df[feature_names].notna().all(axis=1)
        excluded_missing_feature_rows = int((~valid_mask).sum())
        if excluded_missing_feature_rows > 0:
            warnings.append(
                f"{excluded_missing_feature_rows} transaction(s) with missing numeric features were excluded."
            )
        work = df.loc[valid_mask].copy().reset_index(drop=True)
        valid_dates = work["order_date"].dropna()
        period_start = valid_dates.min().strftime("%Y-%m-%d") if not valid_dates.empty else None
        period_end = valid_dates.max().strftime("%Y-%m-%d") if not valid_dates.empty else None

    require_min_samples(
        len(work),
        MIN_ANOMALY_SAMPLES[granularity],
        f"{granularity} Isolation Forest anomaly detection",
    )

    # Strictly numeric feature matrix — never pass raw IDs (order_id, customer_id, etc.)
    X = work[feature_names].astype(float)

    iso_params = {
        "n_estimators": 150,
        "contamination": contamination,
        "random_state": random_state,
    }
    pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("iso", IsolationForest(**iso_params)),
        ]
    )
    pipeline.fit(X)

    raw_preds = pipeline.predict(X)  # -1 anomaly, 1 normal
    decision_scores = pipeline.decision_function(X)  # lower = more anomalous
    flags = raw_preds == -1

    medians = {col: float(X[col].median()) for col in feature_names}
    stds = {col: float(X[col].std(ddof=0)) for col in feature_names}

    flagged_rows: list[dict[str, Any]] = []
    for idx in np.where(flags)[0]:
        row = work.iloc[int(idx)]
        row_metrics = {col: safe_round(float(row[col]), 2) for col in feature_names}
        explanation = _explain_row(
            {col: float(row[col]) for col in feature_names},
            medians,
            stds,
            feature_names,
        )
        if granularity == "daily":
            ref_str = row["order_day"].strftime("%Y-%m-%d")
            anom_id = f"DAY-{ref_str}"
            date_str = ref_str
        else:
            order_ref = str(row["order_id"]) if pd.notna(row["order_id"]) else f"ROW-{idx}"
            anom_id = f"TXN-{order_ref}-{idx}"
            date_str = (
                row["order_date"].strftime("%Y-%m-%d") if pd.notna(row["order_date"]) else None
            )

        flagged_rows.append(
            {
                "anomaly_id": anom_id,
                "granularity": granularity,
                "reference": str(row["order_id"]) if granularity == "transaction" else date_str,
                "date": date_str,
                "anomaly_score": safe_round(float(-decision_scores[idx]), 4),
                "raw_decision_score": safe_round(float(decision_scores[idx]), 4),
                "is_anomaly": True,
                "metrics": row_metrics,
                "explanation": explanation,
                "product_name": (
                    str(row["product_name"])
                    if "product_name" in row and pd.notna(row["product_name"])
                    else None
                ),
                "category": (
                    str(row["category"])
                    if "category" in row and pd.notna(row["category"])
                    else None
                ),
                "region": (
                    str(row["region"])
                    if "region" in row and pd.notna(row["region"])
                    else None
                ),
                "orders": safe_int(row["order_volume"]) if granularity == "daily" else 1,
            }
        )

    flagged_rows.sort(key=lambda item: (-item["anomaly_score"], item["anomaly_id"]))

    eval_metrics = evaluate_anomaly_detection(decision_scores, flags)
    limitations = (
        "Isolation Forest flags statistical outliers relative to the observed dataset distribution. "
        "Flagged records are unusual observations requiring domain review, not confirmed fraud or errors."
    )
    eval_report = build_evaluation_report(
        dataset_id=dataset_id,
        model_name="anomaly_detector",
        model_type="IsolationForest",
        model_version=MODEL_VERSION,
        training_sample_count=len(work),
        test_sample_count=0,
        split_methodology=(
            "Unsupervised outlier fit on full validated numeric feature matrix using StandardScaler + "
            "IsolationForest(random_state=42); ground-truth labels absent."
        ),
        features=feature_names,
        metrics=eval_metrics,
        limitations=limitations,
    )

    return TrainedAnomalyBundle(
        model_name="anomaly_detector",
        model_type="IsolationForest",
        model_version=MODEL_VERSION,
        granularity=granularity,
        feature_names=feature_names,
        pipeline=pipeline,
        contamination=contamination,
        training_period_start=period_start,
        training_period_end=period_end,
        training_sample_count=len(work),
        evaluation_report=eval_report,
        anomalies=flagged_rows,
        total_flagged=len(flagged_rows),
        excluded_missing_feature_rows=excluded_missing_feature_rows,
        warnings=warnings,
        parameters={"granularity": granularity, **iso_params},
    )
