"""Reusable, leakage-free model evaluation helpers for regression, classification, and anomaly detection."""

from typing import Any

import numpy as np
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)

from app.analytics.formatting import safe_pct, safe_round


def evaluate_regression(
    y_true: np.ndarray | list[float],
    y_pred: np.ndarray | list[float],
) -> dict[str, Any]:
    """Compute regression metrics deterministically on out-of-sample predictions."""
    yt = np.asarray(y_true, dtype=float)
    yp = np.asarray(y_pred, dtype=float)
    if yt.size == 0 or yp.size == 0 or yt.size != yp.size:
        raise ValueError("y_true and y_pred must be non-empty and equal length.")

    mae = safe_round(float(mean_absolute_error(yt, yp)), 2)
    mse = safe_round(float(mean_squared_error(yt, yp)), 2)
    rmse = safe_round(float(np.sqrt(mse)), 2)

    r2: float | None = None
    r2_note: str | None = None
    if yt.size >= 2 and float(np.var(yt)) > 1e-12:
        r2 = safe_round(float(r2_score(yt, yp)), 4)
    else:
        r2_note = "R2 omitted because holdout target has fewer than 2 points or zero variance."

    mape: float | None = None
    mape_note: str | None = None
    if np.all(np.abs(yt) > 1e-9):
        mape_val = float(np.mean(np.abs((yt - yp) / yt)) * 100.0)
        mape = safe_round(mape_val, 2)
    else:
        mape_note = "MAPE omitted because holdout contains zero actual values."

    return {
        "mae": mae,
        "mse": mse,
        "rmse": rmse,
        "r2": r2,
        "mape_pct": mape,
        "r2_note": r2_note,
        "mape_note": mape_note,
    }


def evaluate_classification(
    y_true: np.ndarray | list[int],
    y_pred: np.ndarray | list[int],
    y_prob: np.ndarray | list[float] | None = None,
) -> dict[str, Any]:
    """Reusable binary/multiclass evaluation for future labelled classification problems."""
    yt = np.asarray(y_true)
    yp = np.asarray(y_pred)
    if yt.size == 0 or yp.size == 0 or yt.size != yp.size:
        raise ValueError("y_true and y_pred must be non-empty and equal length.")

    avg_mode = "binary" if np.unique(yt).size <= 2 else "weighted"
    cm = confusion_matrix(yt, yp).tolist()
    precision = safe_round(float(precision_score(yt, yp, average=avg_mode, zero_division=0)), 4)
    recall = safe_round(float(recall_score(yt, yp, average=avg_mode, zero_division=0)), 4)
    f1 = safe_round(float(f1_score(yt, yp, average=avg_mode, zero_division=0)), 4)

    roc_auc: float | None = None
    if y_prob is not None and np.unique(yt).size == 2:
        roc_auc = safe_round(float(roc_auc_score(yt, np.asarray(y_prob, dtype=float))), 4)

    return {
        "confusion_matrix": cm,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "roc_auc": roc_auc,
    }


def evaluate_anomaly_detection(
    decision_scores: np.ndarray | list[float],
    flags: np.ndarray | list[bool],
) -> dict[str, Any]:
    """Descriptive validation metrics for unsupervised anomaly detection (no ground-truth accuracy)."""
    scores = np.asarray(decision_scores, dtype=float)
    flag_arr = np.asarray(flags, dtype=bool)
    total = int(scores.size)
    flagged = int(flag_arr.sum())

    if total == 0:
        return {
            "supervised_accuracy_available": False,
            "total_observations": 0,
            "flagged_count": 0,
            "flagged_rate_pct": 0.0,
            "validation_note": "No observations evaluated.",
        }

    normal_scores = scores[~flag_arr]
    anom_scores = scores[flag_arr]

    return {
        "supervised_accuracy_available": False,
        "total_observations": total,
        "flagged_count": flagged,
        "flagged_rate_pct": safe_pct(flagged, total, decimals=2),
        "score_p05": safe_round(float(np.percentile(scores, 5)), 4),
        "score_median": safe_round(float(np.median(scores)), 4),
        "score_p95": safe_round(float(np.percentile(scores, 95)), 4),
        "mean_normal_score": (
            safe_round(float(np.mean(normal_scores)), 4) if normal_scores.size else None
        ),
        "mean_flagged_score": (
            safe_round(float(np.mean(anom_scores)), 4) if anom_scores.size else None
        ),
        "validation_note": (
            "Unsupervised Isolation Forest has no ground-truth anomaly labels in the dataset; "
            "supervised accuracy/precision/recall are intentionally omitted."
        ),
    }


def build_evaluation_report(
    *,
    dataset_id: int,
    model_name: str,
    model_type: str,
    model_version: str,
    training_sample_count: int,
    test_sample_count: int,
    split_methodology: str,
    features: list[str],
    metrics: dict[str, Any],
    limitations: str,
    baseline_comparison: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a uniform model evaluation report matching audit requirements."""
    return {
        "dataset_id": dataset_id,
        "model_name": model_name,
        "model_type": model_type,
        "model_version": model_version,
        "training_sample_count": int(training_sample_count),
        "test_sample_count": int(test_sample_count),
        "split_methodology": split_methodology,
        "features": list(features),
        "metrics": dict(metrics),
        "baseline_comparison": baseline_comparison,
        "limitations": limitations,
    }
