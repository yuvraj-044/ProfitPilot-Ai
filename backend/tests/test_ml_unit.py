"""Unit tests for Phase 6 ML modules: forecasting, customer risk, anomalies, demand, evaluation, registry."""

from datetime import UTC, datetime, timedelta

import numpy as np
import pandas as pd
import pytest
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.ml.anomaly_detection import train_and_detect_anomalies
from app.ml.customer_risk import compute_customer_inactivity_risk
from app.ml.demand_prediction import (
    generate_sku_demand_forecasts,
    train_product_demand_models,
)
from app.ml.evaluation import evaluate_anomaly_detection, evaluate_regression
from app.ml.feature_engineering import build_sales_series, make_lagged_sales_features
from app.ml.forecasting import (
    generate_sales_forecast_points,
    train_sales_forecast_model,
    validate_forecast_request,
)
from app.ml.model_registry import (
    ModelArtifactError,
    ModelNotFoundError,
    ModelRegistryService,
)
from app.ml.preprocessing import InsufficientDataError, InvalidMLRequestError
from app.models.dataset import Dataset


def _make_daily_orders_df(days: int = 60, include_outlier: bool = False) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    start = datetime(2025, 1, 1)
    rows = []
    for i in range(days):
        dt = (start + timedelta(days=i)).strftime("%Y-%m-%d")
        rev = float(1000.0 + (i % 7) * 50.0 + rng.normal(0, 20.0))
        disc = 5.0
        gp = rev * 0.45
        np_val = rev * 0.35
        qty = 2 + (i % 3)
        if include_outlier and i == days - 5:
            rev = 25000.0
            disc = 45.0
            gp = 12000.0
            np_val = 10000.0
            qty = 25
        rows.append(
            {
                "order_id": f"ORD-{i:04d}",
                "order_date": dt,
                "customer_id": f"C-{(i % 8) + 1}",
                "customer_segment": "SMB" if i % 2 == 0 else "Enterprise",
                "product_id": "P1" if i % 4 != 0 else "P2",
                "product_name": "Alpha" if i % 4 != 0 else "Beta",
                "category": "Hardware",
                "region": "West",
                "revenue_inr": round(rev, 2),
                "discount_pct": disc,
                "gross_profit_inr": round(gp, 2),
                "net_profit_inr": round(np_val, 2),
                "quantity": qty,
            }
        )
    return pd.DataFrame(rows)


def test_sales_forecast_features_no_future_leakage_and_evaluation() -> None:
    df = _make_daily_orders_df(60)
    series_a, meta = build_sales_series(df, granularity="daily")
    assert len(series_a) == 60
    assert meta["zero_filled_periods"] == 0

    feat_a, cols = make_lagged_sales_features(series_a, granularity="daily")

    # Mutate future revenue on last day and confirm earlier rows' features are completely unchanged
    df_mut = df.copy()
    df_mut.loc[df_mut.index[-1], "revenue_inr"] = 999999.0
    series_b, _ = build_sales_series(df_mut, granularity="daily")
    feat_b, _ = make_lagged_sales_features(series_b, granularity="daily")

    pd.testing.assert_frame_equal(
        feat_a.iloc[:-1][cols].reset_index(drop=True),
        feat_b.iloc[:-1][cols].reset_index(drop=True),
    )

    bundle = train_sales_forecast_model(df, dataset_id=1, granularity="daily")
    assert bundle.training_sample_count + bundle.test_sample_count == len(feat_a)
    assert bundle.evaluation_report["test_sample_count"] >= 7

    pts, warnings = generate_sales_forecast_points(bundle, horizon=14)
    assert len(pts) == 14
    assert all(p["predicted_revenue"] >= 0 for p in pts)
    assert all(p["lower_bound"] <= p["predicted_revenue"] <= p["upper_bound"] for p in pts)
    assert any("1 year or less" in w or "single-year" in w for w in warnings)


def test_weekly_series_trims_partial_edge_weeks_on_multi_weekday_data() -> None:
    # 2025-01-01 (Wed) to 2025-12-31 (Wed) -> incomplete leading & trailing Mon-Sun weeks trimmed
    df = _make_daily_orders_df(365)
    weekly_series, meta = build_sales_series(df, granularity="weekly")
    assert meta["trimmed_partial_edge_weeks"] == 2
    assert weekly_series["ds"].min().strftime("%Y-%m-%d") == "2025-01-06"
    assert weekly_series["ds"].max().strftime("%Y-%m-%d") == "2025-12-22"
    assert len(weekly_series) == 51


def test_sales_forecast_rejects_insufficient_history_and_invalid_horizon() -> None:
    short_df = _make_daily_orders_df(15)
    with pytest.raises(InsufficientDataError):
        train_sales_forecast_model(short_df, dataset_id=1, granularity="daily")

    with pytest.raises(InvalidMLRequestError):
        validate_forecast_request("daily", horizon=90)

    # Zero target suppresses MAPE safely without division-by-zero
    metrics = evaluate_regression([100.0, 0.0, 200.0], [110.0, 5.0, 190.0])
    assert metrics["mape_pct"] is None
    assert metrics["mape_note"] is not None


def test_customer_inactivity_handles_missing_values_and_thresholds() -> None:
    df = pd.DataFrame(
        [
            {"customer_id": "C1", "order_id": "O1", "order_date": "2025-01-01", "revenue_inr": 500.0, "customer_segment": "SMB", "region": "West"},
            {"customer_id": "C1", "order_id": "O2", "order_date": "2025-04-01", "revenue_inr": 600.0, "customer_segment": "SMB", "region": "West"},
            {"customer_id": "C2", "order_id": "O3", "order_date": "2025-01-10", "revenue_inr": 900.0, "customer_segment": "Enterprise", "region": "North"},
            {"customer_id": "", "order_id": "O4", "order_date": "2025-04-01", "revenue_inr": 300.0, "customer_segment": "SMB", "region": "West"},
            {"customer_id": "C3", "order_id": "O5", "order_date": "invalid-date", "revenue_inr": 400.0, "customer_segment": "SMB", "region": "West"},
        ]
    )
    res = compute_customer_inactivity_risk(df, dataset_id=1)
    assert res["reference_date"] == "2025-04-01"
    assert res["excluded_missing_customer_id"] == 1
    assert res["excluded_missing_dates"] == 1
    assert res["classification_basis"] == "rule_based_inactivity_indicator_not_verified_churn"
    assert res["summary"]["total_customers"] == 2
    by_id = {c["customer_id"]: c for c in res["customers"]}
    assert by_id["C1"]["risk_category"] == "Recently Active"
    assert by_id["C2"]["days_since_last_purchase"] == 81
    assert by_id["C2"]["risk_category"] == "Inactivity Risk"

    with pytest.raises(InvalidMLRequestError):
        compute_customer_inactivity_risk(
            df,
            dataset_id=1,
            watchlist_days=50,
            inactivity_risk_days=30,
            long_inactive_days=90,
        )


def test_anomaly_detection_flags_synthetic_outlier_reproducibly() -> None:
    df = _make_daily_orders_df(45, include_outlier=True)
    # Inject a missing numeric row to verify exclusion tracking
    df.loc[0, "discount_pct"] = None

    b1 = train_and_detect_anomalies(df, dataset_id=1, granularity="transaction", contamination=0.05)
    b2 = train_and_detect_anomalies(df, dataset_id=1, granularity="transaction", contamination=0.05)

    assert b1.excluded_missing_feature_rows == 1
    assert b1.total_flagged >= 1
    assert b1.anomalies[0]["reference"] == "ORD-0040"
    assert "Unusual observation" in b1.anomalies[0]["explanation"]
    assert [a["anomaly_id"] for a in b1.anomalies] == [a["anomaly_id"] for a in b2.anomalies]
    assert b1.evaluation_report["metrics"]["supervised_accuracy_available"] is False

    eval_desc = evaluate_anomaly_detection([-0.2, 0.1, 0.2], [True, False, False])
    assert eval_desc["supervised_accuracy_available"] is False
    assert eval_desc["flagged_count"] == 1

    with pytest.raises(InsufficientDataError):
        train_and_detect_anomalies(df.head(10), dataset_id=1, granularity="transaction")


def test_demand_prediction_handles_sufficient_and_sparse_skus() -> None:
    # 24 weeks of data: P1 active every week (sufficient), P2 active only 3 weeks (sparse)
    start = datetime(2025, 1, 6)
    rows = []
    for wk in range(24):
        dt = (start + timedelta(weeks=wk)).strftime("%Y-%m-%d")
        rows.append(
            {
                "product_id": "P1",
                "product_name": "Steady Widget",
                "category": "Core",
                "order_date": dt,
                "quantity": 10 + (wk % 4),
            }
        )
        if wk < 3:
            rows.append(
                {
                    "product_id": "P2",
                    "product_name": "Sparse Gadget",
                    "category": "Niche",
                    "order_date": dt,
                    "quantity": 2,
                }
            )
    rows.append(
        {
            "product_id": None,
            "product_name": "Unknown",
            "category": "Core",
            "order_date": "2025-02-03",
            "quantity": 1,
        }
    )
    bundle = train_product_demand_models(pd.DataFrame(rows), dataset_id=1)
    assert "P1" in bundle.sku_models
    assert any(s["product_id"] == "P2" and s["data_sufficiency"] == "insufficient" for s in bundle.skipped_skus)

    fc = generate_sku_demand_forecasts(bundle, horizon_weeks=4)
    assert len(fc["items"]) == 1
    assert len(fc["items"][0]["forecast_weeks"]) == 4


def test_model_registry_persistence_and_artifact_security(
    db_session: Session, test_settings: Settings
) -> None:
    ds = Dataset(
        name="unit_ds",
        original_filename="unit_ds.csv",
        stored_filename="unit_ds.csv",
        file_path="unit_ds.csv",
        file_size=100,
        file_type="csv",
        row_count=60,
        column_count=10,
        status="ready",
        validation_status="passed",
        is_active=True,
    )
    db_session.add(ds)
    db_session.commit()
    db_session.refresh(ds)

    registry = ModelRegistryService(settings=test_settings)
    rec = registry.save_trained_model(
        db_session,
        dataset_id=ds.id,
        model_name="sales_forecast",
        model_type="RandomForestRegressor",
        model_version="1.0.0",
        status="ready",
        training_started_at=datetime.now(UTC),
        training_period_start="2025-01-01",
        training_period_end="2025-03-01",
        training_sample_count=40,
        test_sample_count=10,
        features=["lag_1"],
        metrics={"rmse": 12.5},
        parameters={"granularity": "daily"},
        warnings=[],
        limitations="Unit test model",
        artifact_object={"weights": [1, 2, 3]},
    )

    loaded = registry.load_artifact(rec)
    assert loaded == {"weights": [1, 2, 3]}

    serialized = registry.serialize_record(rec)
    assert "artifact_filename" not in serialized
    assert serialized["artifact_available"] is True

    # Missing artifact handled cleanly
    artifact_file = registry.model_dir / f"{rec.model_uid}.joblib"
    artifact_file.unlink()
    with pytest.raises(ModelArtifactError):
        registry.load_artifact(rec)

    # Traversal / malformed UID rejected cleanly
    with pytest.raises(ModelNotFoundError):
        registry.get_model_by_uid(db_session, "../etc/passwd")
