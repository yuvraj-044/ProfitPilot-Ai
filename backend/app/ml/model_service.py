"""Coordinator service connecting ActiveDatasetService, ML trainers, and ModelRegistry."""

import threading
from datetime import UTC, date, datetime
from typing import Any, ClassVar, Literal

from sqlalchemy.orm import Session

from app.analytics.preparation import MissingRequiredColumnsError
from app.core.config import Settings, get_settings
from app.ml.anomaly_detection import TrainedAnomalyBundle, train_and_detect_anomalies
from app.ml.customer_risk import compute_customer_inactivity_risk
from app.ml.demand_prediction import (
    TrainedDemandBundle,
    generate_sku_demand_forecasts,
    train_product_demand_models,
)
from app.ml.forecasting import (
    TrainedSalesForecastBundle,
    generate_sales_forecast_points,
    train_sales_forecast_model,
    validate_forecast_request,
)
from app.ml.model_registry import (
    ModelArtifactError,
    ModelNotFoundError,
    ModelRegistryService,
)
from app.ml.preprocessing import DuplicateTrainingJobError, InsufficientDataError
from app.services.active_dataset_service import ActiveDatasetService


class MLModelService:
    """High-level orchestration layer for controlled ML training, evaluation, and prediction."""

    _locks_guard: ClassVar[threading.Lock] = threading.Lock()
    _active_jobs: ClassVar[set[tuple[int, str]]] = set()

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        active_dataset_service: ActiveDatasetService | None = None,
        registry: ModelRegistryService | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._active_service = active_dataset_service or ActiveDatasetService()
        self._registry = registry or ModelRegistryService(settings=self._settings)

    def _acquire_job(self, dataset_id: int, model_name: str) -> None:
        key = (dataset_id, model_name)
        with self._locks_guard:
            if key in self._active_jobs:
                raise DuplicateTrainingJobError(
                    f"A training job for '{model_name}' on dataset {dataset_id} is already in progress."
                )
            self._active_jobs.add(key)

    def _release_job(self, dataset_id: int, model_name: str) -> None:
        key = (dataset_id, model_name)
        with self._locks_guard:
            self._active_jobs.discard(key)

    def get_ml_status(self, db: Session) -> dict[str, Any]:
        """Return readiness and trained model status for the active dataset."""
        available, detail, dataset = self._active_service.validate_active_dataset_availability(db)
        if not available or dataset is None:
            return {
                "active_dataset_available": False,
                "dataset_id": dataset.id if dataset else None,
                "dataset_name": dataset.original_filename if dataset else None,
                "detail": detail,
                "models": {},
                "in_progress_jobs": [],
            }

        families = ("sales_forecast", "anomaly_detector", "demand_forecast")
        models_summary: dict[str, Any] = {}
        for fam in families:
            rec = self._registry.get_active_model_record(
                db, dataset_id=dataset.id, model_name=fam
            )
            models_summary[fam] = self._registry.serialize_record(rec) if rec else None

        with self._locks_guard:
            running = [
                name for (ds_id, name) in self._active_jobs if ds_id == dataset.id
            ]

        return {
            "active_dataset_available": True,
            "dataset_id": dataset.id,
            "dataset_name": dataset.original_filename,
            "detail": detail,
            "models": models_summary,
            "in_progress_jobs": running,
        }

    # -------------------------------------------------------------------------
    # Sales Forecasting
    # -------------------------------------------------------------------------

    def train_sales_forecast(
        self,
        db: Session,
        *,
        granularity: Literal["daily", "weekly"] = "daily",
    ) -> dict[str, Any]:
        """Train and evaluate a sales forecast model on the active dataset."""
        dataset, raw_df = self._active_service.load_active_dataset(db)
        started_at = datetime.now(UTC)
        self._acquire_job(dataset.id, "sales_forecast")
        try:
            bundle = train_sales_forecast_model(
                raw_df,
                dataset_id=dataset.id,
                granularity=granularity,
            )
            status = (
                "ready"
                if bundle.selected_winner == "random_forest"
                else "baseline_selected"
            )
            record = self._registry.save_trained_model(
                db,
                dataset_id=dataset.id,
                model_name=bundle.model_name,
                model_type=bundle.model_type,
                model_version=bundle.model_version,
                status=status,
                training_started_at=started_at,
                training_period_start=bundle.training_period_start,
                training_period_end=bundle.training_period_end,
                training_sample_count=bundle.training_sample_count,
                test_sample_count=bundle.test_sample_count,
                features=bundle.feature_names,
                metrics=bundle.evaluation_report,
                parameters=bundle.parameters,
                warnings=bundle.warnings,
                limitations=bundle.evaluation_report["limitations"],
                artifact_object=bundle,
            )
            return {
                "success": True,
                "dataset_id": dataset.id,
                "dataset_name": dataset.original_filename,
                "model": self._registry.serialize_record(record),
                "evaluation": bundle.evaluation_report,
            }
        except (InsufficientDataError, MissingRequiredColumnsError, ValueError) as exc:
            self._registry.record_failed_training(
                db,
                dataset_id=dataset.id,
                model_name="sales_forecast",
                model_type="RandomForestRegressor",
                model_version="1.0.0",
                training_started_at=started_at,
                failure_reason=str(exc),
            )
            raise
        finally:
            self._release_job(dataset.id, "sales_forecast")

    def get_sales_forecast_summary(self, db: Session) -> dict[str, Any]:
        """Return current forecast model readiness without triggering automatic training."""
        dataset, _ = self._active_service.load_active_dataset(db)
        record = self._registry.get_active_model_record(
            db, dataset_id=dataset.id, model_name="sales_forecast"
        )
        if record is None:
            return {
                "trained": False,
                "dataset_id": dataset.id,
                "dataset_name": dataset.original_filename,
                "model": None,
                "message": "No trained sales forecast model exists for the active dataset. Run training first.",
            }
        return {
            "trained": True,
            "dataset_id": dataset.id,
            "dataset_name": dataset.original_filename,
            "model": self._registry.serialize_record(record),
            "message": "Trained sales forecast model is ready.",
        }

    def get_sales_forecast(
        self,
        db: Session,
        *,
        horizon: int = 14,
        granularity: Literal["daily", "weekly"] | None = None,
    ) -> dict[str, Any]:
        """Generate future sales forecast points using the persisted active model."""
        dataset, _ = self._active_service.load_active_dataset(db)
        record = self._registry.get_active_model_record(
            db, dataset_id=dataset.id, model_name="sales_forecast"
        )
        if record is None:
            raise ModelNotFoundError(
                "No trained sales forecast model exists for the active dataset. Train the model first."
            )
        bundle: TrainedSalesForecastBundle = self._registry.load_artifact(record)
        if granularity is not None and granularity != bundle.granularity:
            validate_forecast_request(granularity, horizon)
            raise ModelNotFoundError(
                f"Active trained model uses '{bundle.granularity}' granularity; re-train with "
                f"granularity='{granularity}' to generate {granularity} predictions."
            )

        points, runtime_warnings = generate_sales_forecast_points(bundle, horizon=horizon)
        eval_report = bundle.evaluation_report
        historical = [
            {"date": d, "revenue": r}
            for d, r in zip(
                bundle.history_tail_dates,
                bundle.history_tail_revenues,
                strict=False,
            )
        ]

        return {
            "dataset_id": dataset.id,
            "dataset_name": dataset.original_filename,
            "model_id": record.model_uid,
            "model_name": record.model_name,
            "model_type": bundle.model_type,
            "model_version": bundle.model_version,
            "granularity": bundle.granularity,
            "horizon": horizon,
            "training_period": {
                "start": bundle.training_period_start,
                "end": bundle.training_period_end,
            },
            "historical": historical,
            "forecast": points,
            "evaluation_metrics": eval_report["metrics"],
            "baseline_comparison": eval_report.get("baseline_comparison"),
            "warnings": runtime_warnings,
            "limitations": eval_report["limitations"],
            "methodology": (
                f"Sales forecast uses {bundle.model_type} fitted chronologically on historical "
                f"{bundle.granularity} revenue. Uncertainty bounds reflect empirical out-of-sample "
                "holdout residual spread (+/-1.96 * std * sqrt(step))."
            ),
        }

    def get_sales_forecast_evaluation(self, db: Session) -> dict[str, Any]:
        """Return detailed evaluation metrics and split methodology for active forecast model."""
        dataset, _ = self._active_service.load_active_dataset(db)
        record = self._registry.get_active_model_record(
            db, dataset_id=dataset.id, model_name="sales_forecast"
        )
        if record is None:
            raise ModelNotFoundError(
                "No trained sales forecast model exists for the active dataset."
            )
        serialized = self._registry.serialize_record(record)
        eval_report = serialized["metrics"]
        return {
            "dataset_id": dataset.id,
            "dataset_name": dataset.original_filename,
            "model_id": record.model_uid,
            "model": serialized,
            "evaluation": eval_report,
        }

    # -------------------------------------------------------------------------
    # Customer Inactivity Risk (Rule-Based)
    # -------------------------------------------------------------------------

    def get_customer_inactivity_risk(
        self,
        db: Session,
        *,
        reference_date_override: date | None = None,
        watchlist_days: float | None = None,
        inactivity_risk_days: float | None = None,
        long_inactive_days: float | None = None,
        segment: str | None = None,
        risk_category: str | None = None,
        search: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        """Evaluate customer inactivity risk transparently without inventing churn labels."""
        dataset, raw_df = self._active_service.load_active_dataset(db)
        result = compute_customer_inactivity_risk(
            raw_df,
            dataset_id=dataset.id,
            reference_date_override=reference_date_override,
            watchlist_days=watchlist_days,
            inactivity_risk_days=inactivity_risk_days,
            long_inactive_days=long_inactive_days,
            segment_filter=segment,
            risk_category_filter=risk_category,
            search=search,
            limit=limit,
        )
        result["dataset_name"] = dataset.original_filename
        return result

    # -------------------------------------------------------------------------
    # Anomaly Detection (Isolation Forest)
    # -------------------------------------------------------------------------

    def detect_anomalies(
        self,
        db: Session,
        *,
        granularity: Literal["transaction", "daily"] = "transaction",
        contamination: float = 0.03,
        limit: int = 50,
    ) -> dict[str, Any]:
        """Train Isolation Forest on the active dataset and persist unusual observations."""
        dataset, raw_df = self._active_service.load_active_dataset(db)
        started_at = datetime.now(UTC)
        self._acquire_job(dataset.id, "anomaly_detector")
        try:
            bundle = train_and_detect_anomalies(
                raw_df,
                dataset_id=dataset.id,
                granularity=granularity,
                contamination=contamination,
            )
            record = self._registry.save_trained_model(
                db,
                dataset_id=dataset.id,
                model_name=bundle.model_name,
                model_type=bundle.model_type,
                model_version=bundle.model_version,
                status="ready",
                training_started_at=started_at,
                training_period_start=bundle.training_period_start,
                training_period_end=bundle.training_period_end,
                training_sample_count=bundle.training_sample_count,
                test_sample_count=0,
                features=bundle.feature_names,
                metrics=bundle.evaluation_report,
                parameters=bundle.parameters,
                warnings=bundle.warnings,
                limitations=bundle.evaluation_report["limitations"],
                artifact_object=bundle,
            )
            return self._format_anomaly_response(
                dataset_name=dataset.original_filename,
                record=record,
                bundle=bundle,
                limit=limit,
            )
        except (InsufficientDataError, MissingRequiredColumnsError, ValueError) as exc:
            self._registry.record_failed_training(
                db,
                dataset_id=dataset.id,
                model_name="anomaly_detector",
                model_type="IsolationForest",
                model_version="1.0.0",
                training_started_at=started_at,
                failure_reason=str(exc),
            )
            raise
        finally:
            self._release_job(dataset.id, "anomaly_detector")

    def get_anomalies(self, db: Session, *, limit: int = 50) -> dict[str, Any]:
        """Return persisted unusual observations from the active Isolation Forest model."""
        dataset, _ = self._active_service.load_active_dataset(db)
        record = self._registry.get_active_model_record(
            db, dataset_id=dataset.id, model_name="anomaly_detector"
        )
        if record is None:
            return {
                "trained": False,
                "dataset_id": dataset.id,
                "dataset_name": dataset.original_filename,
                "model_id": None,
                "granularity": None,
                "total_flagged": 0,
                "anomalies": [],
                "evaluation": None,
                "warnings": [
                    "No anomaly detection run exists for the active dataset. Run detection first."
                ],
                "methodology": (
                    "Isolation Forest detects unusual patterns requiring human review; "
                    "not automatically fraud or errors."
                ),
            }
        bundle: TrainedAnomalyBundle = self._registry.load_artifact(record)
        return self._format_anomaly_response(
            dataset_name=dataset.original_filename,
            record=record,
            bundle=bundle,
            limit=limit,
        )

    @staticmethod
    def _format_anomaly_response(
        *,
        dataset_name: str,
        record: Any,
        bundle: TrainedAnomalyBundle,
        limit: int,
    ) -> dict[str, Any]:
        return {
            "trained": True,
            "dataset_id": record.dataset_id,
            "dataset_name": dataset_name,
            "model_id": record.model_uid,
            "model_type": bundle.model_type,
            "model_version": bundle.model_version,
            "granularity": bundle.granularity,
            "contamination": bundle.contamination,
            "total_evaluated": bundle.training_sample_count,
            "total_flagged": bundle.total_flagged,
            "excluded_missing_feature_rows": bundle.excluded_missing_feature_rows,
            "anomalies": bundle.anomalies[:limit] if limit > 0 else bundle.anomalies,
            "evaluation": bundle.evaluation_report,
            "warnings": bundle.warnings,
            "methodology": (
                f"IsolationForest(random_state=42, contamination={bundle.contamination}) fitted on "
                f"StandardScaler-normalized numeric {bundle.granularity} metrics without raw IDs. "
                "Flagged items represent statistical outliers requiring investigation, not causal claims."
            ),
        }

    # -------------------------------------------------------------------------
    # Product Demand Forecasting
    # -------------------------------------------------------------------------

    def train_demand_forecast(self, db: Session) -> dict[str, Any]:
        """Train and evaluate weekly SKU demand predictors on the active dataset."""
        dataset, raw_df = self._active_service.load_active_dataset(db)
        started_at = datetime.now(UTC)
        self._acquire_job(dataset.id, "demand_forecast")
        try:
            bundle = train_product_demand_models(raw_df, dataset_id=dataset.id)
            record = self._registry.save_trained_model(
                db,
                dataset_id=dataset.id,
                model_name=bundle.model_name,
                model_type=bundle.model_type,
                model_version=bundle.model_version,
                status="ready",
                training_started_at=started_at,
                training_period_start=bundle.training_period_start,
                training_period_end=bundle.training_period_end,
                training_sample_count=bundle.training_sample_count,
                test_sample_count=bundle.test_sample_count,
                features=bundle.evaluation_report["features"],
                metrics=bundle.evaluation_report,
                parameters=bundle.parameters,
                warnings=bundle.warnings,
                limitations=bundle.evaluation_report["limitations"],
                artifact_object=bundle,
            )
            return {
                "success": True,
                "dataset_id": dataset.id,
                "dataset_name": dataset.original_filename,
                "model": self._registry.serialize_record(record),
                "evaluation": bundle.evaluation_report,
                "skipped_skus": bundle.skipped_skus,
            }
        except (InsufficientDataError, MissingRequiredColumnsError, ValueError) as exc:
            self._registry.record_failed_training(
                db,
                dataset_id=dataset.id,
                model_name="demand_forecast",
                model_type="PerSKU_RandomForest_or_MovingAverage",
                model_version="1.0.0",
                training_started_at=started_at,
                failure_reason=str(exc),
            )
            raise
        finally:
            self._release_job(dataset.id, "demand_forecast")

    def get_demand_forecast(
        self,
        db: Session,
        *,
        horizon_weeks: int = 4,
        product_id: str | None = None,
    ) -> dict[str, Any]:
        """Return SKU-level weekly demand forecasts from the persisted active demand model."""
        dataset, _ = self._active_service.load_active_dataset(db)
        record = self._registry.get_active_model_record(
            db, dataset_id=dataset.id, model_name="demand_forecast"
        )
        if record is None:
            return {
                "trained": False,
                "dataset_id": dataset.id,
                "dataset_name": dataset.original_filename,
                "model_id": None,
                "horizon_weeks": horizon_weeks,
                "items": [],
                "skipped_skus": [],
                "evaluation": None,
                "warnings": [
                    "No product demand forecast model is trained for the active dataset yet."
                ],
                "methodology": (
                    "Product demand forecasting aggregates weekly order quantities per SKU and evaluates "
                    "RandomForestRegressor vs a 4-week moving average baseline on chronological holdout."
                ),
            }
        bundle: TrainedDemandBundle = self._registry.load_artifact(record)
        forecast_out = generate_sku_demand_forecasts(
            bundle, horizon_weeks=horizon_weeks, product_id=product_id
        )
        return {
            "trained": True,
            "dataset_id": dataset.id,
            "dataset_name": dataset.original_filename,
            "model_id": record.model_uid,
            "model_type": bundle.model_type,
            "model_version": bundle.model_version,
            "horizon_weeks": forecast_out["horizon_weeks"],
            "items": forecast_out["items"],
            "skipped_skus": forecast_out["skipped_skus"],
            "evaluation": bundle.evaluation_report,
            "warnings": forecast_out["warnings"],
            "methodology": (
                "Weekly SKU demand predictions select RandomForestRegressor only where chronological holdout "
                "RMSE outperforms a 4-week moving average baseline. Sparse SKUs are skipped cleanly."
            ),
        }

    # -------------------------------------------------------------------------
    # Model Registry Queries
    # -------------------------------------------------------------------------

    def list_models(
        self,
        db: Session,
        *,
        active_dataset_only: bool = False,
        model_name: str | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        """List registered models from SQLite safely."""
        dataset_id: int | None = None
        if active_dataset_only:
            dataset, _ = self._active_service.load_active_dataset(db)
            dataset_id = dataset.id

        records = self._registry.list_models(
            db, dataset_id=dataset_id, model_name=model_name, limit=limit
        )
        return {
            "count": len(records),
            "items": [self._registry.serialize_record(rec) for rec in records],
        }

    def get_model_details(self, db: Session, *, model_id: str) -> dict[str, Any]:
        """Fetch single registered model metadata and artifact availability."""
        record = self._registry.get_model_by_uid(db, model_id)
        try:
            if record.artifact_filename:
                _ = self._registry.load_artifact(record)
        except ModelArtifactError:
            # Surface missing/corrupt artifact cleanly via artifact_available=False rather than 500
            pass
        return {"model": self._registry.serialize_record(record)}
