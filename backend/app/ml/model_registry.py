"""Trusted ML model registry and safe local artifact persistence."""

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import joblib
from sqlalchemy import desc, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.ml_model import MLModelRecord

SAFE_ARTIFACT_RE = re.compile(r"^[a-f0-9]{32}\.joblib$")
SAFE_MODEL_UID_RE = re.compile(r"^[a-f0-9]{32}$")


class ModelNotFoundError(LookupError):
    """Raised when a requested trained model record does not exist."""


class ModelArtifactError(RuntimeError):
    """Raised when a model artifact is missing, unreadable, or fails safety validation."""


class ModelRegistryService:
    """Manages SQLite ML model metadata and server-controlled joblib artifact storage."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    @property
    def model_dir(self) -> Path:
        path = self._settings.resolved_model_dir
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _safe_artifact_path(self, filename: str) -> Path:
        if not SAFE_ARTIFACT_RE.match(filename):
            raise ModelArtifactError("Invalid model artifact filename format.")
        root = self.model_dir
        target = (root / filename).resolve()
        if target.parent != root:
            raise ModelArtifactError("Artifact path escapes controlled model directory.")
        return target

    def save_trained_model(
        self,
        db: Session,
        *,
        dataset_id: int,
        model_name: str,
        model_type: str,
        model_version: str,
        status: str,
        training_started_at: datetime,
        training_period_start: str | None,
        training_period_end: str | None,
        training_sample_count: int,
        test_sample_count: int,
        features: list[str],
        metrics: dict[str, Any],
        parameters: dict[str, Any],
        warnings: list[str],
        limitations: str | None,
        artifact_object: Any,
    ) -> MLModelRecord:
        """Persist model artifact atomically and register active metadata in SQLite."""
        model_uid = uuid4().hex
        artifact_filename = f"{model_uid}.joblib"
        final_path = self._safe_artifact_path(artifact_filename)
        tmp_path = final_path.with_suffix(".joblib.tmp")

        try:
            joblib.dump(artifact_object, tmp_path, compress=3)
            tmp_path.replace(final_path)
        except Exception as exc:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            if final_path.exists():
                final_path.unlink(missing_ok=True)
            raise ModelArtifactError(
                f"Failed to serialize ML model artifact: {exc.__class__.__name__}"
            ) from exc

        completed_at = datetime.now(UTC)

        try:
            prior_models = db.scalars(
                select(MLModelRecord).where(
                    MLModelRecord.dataset_id == dataset_id,
                    MLModelRecord.model_name == model_name,
                    MLModelRecord.is_active.is_(True),
                )
            ).all()
            for prior in prior_models:
                prior.is_active = False
                if prior.status in ("ready", "baseline_selected"):
                    prior.status = "superseded"

            record = MLModelRecord(
                model_uid=model_uid,
                model_name=model_name,
                model_type=model_type,
                model_version=model_version,
                dataset_id=dataset_id,
                status=status,
                is_active=True,
                training_started_at=training_started_at,
                training_completed_at=completed_at,
                training_period_start=training_period_start,
                training_period_end=training_period_end,
                training_sample_count=training_sample_count,
                test_sample_count=test_sample_count,
                features_json=json.dumps(features),
                metrics_json=json.dumps(metrics),
                parameters_json=json.dumps(parameters),
                warnings_json=json.dumps(warnings),
                limitations=limitations,
                artifact_filename=artifact_filename,
                failure_reason=None,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return record
        except SQLAlchemyError as exc:
            db.rollback()
            final_path.unlink(missing_ok=True)
            raise ModelArtifactError(
                f"Database error persisting model registry record: {exc.__class__.__name__}"
            ) from exc

    def record_failed_training(
        self,
        db: Session,
        *,
        dataset_id: int,
        model_name: str,
        model_type: str,
        model_version: str,
        training_started_at: datetime,
        failure_reason: str,
    ) -> MLModelRecord:
        """Persist failed training audit entry without fabricating success or leaving artifacts."""
        record = MLModelRecord(
            model_uid=uuid4().hex,
            model_name=model_name,
            model_type=model_type,
            model_version=model_version,
            dataset_id=dataset_id,
            status="failed",
            is_active=False,
            training_started_at=training_started_at,
            training_completed_at=datetime.now(UTC),
            training_sample_count=0,
            test_sample_count=0,
            features_json="[]",
            metrics_json="{}",
            parameters_json="{}",
            warnings_json="[]",
            artifact_filename=None,
            failure_reason=failure_reason,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def get_active_model_record(
        self, db: Session, *, dataset_id: int, model_name: str
    ) -> MLModelRecord | None:
        """Return currently active model record for a dataset and model family."""
        return db.scalar(
            select(MLModelRecord)
            .where(
                MLModelRecord.dataset_id == dataset_id,
                MLModelRecord.model_name == model_name,
                MLModelRecord.is_active.is_(True),
            )
            .order_by(desc(MLModelRecord.created_at), desc(MLModelRecord.id))
        )

    def get_model_by_uid(self, db: Session, model_uid: str) -> MLModelRecord:
        """Fetch a registered model by model_uid or raise ModelNotFoundError."""
        cleaned = model_uid.strip()
        if not SAFE_MODEL_UID_RE.match(cleaned):
            raise ModelNotFoundError(f"Invalid or unknown model_id '{model_uid}'.")
        record = db.scalar(select(MLModelRecord).where(MLModelRecord.model_uid == cleaned))
        if record is None:
            raise ModelNotFoundError(f"Model '{model_uid}' was not found.")
        return record

    def list_models(
        self,
        db: Session,
        *,
        dataset_id: int | None = None,
        model_name: str | None = None,
        limit: int = 50,
    ) -> list[MLModelRecord]:
        """List registered models newest-first with optional dataset/model_name filter."""
        stmt = select(MLModelRecord)
        if dataset_id is not None:
            stmt = stmt.where(MLModelRecord.dataset_id == dataset_id)
        if model_name:
            stmt = stmt.where(MLModelRecord.model_name == model_name)
        stmt = stmt.order_by(desc(MLModelRecord.created_at), desc(MLModelRecord.id)).limit(limit)
        return list(db.scalars(stmt).all())

    def load_artifact(self, record: MLModelRecord) -> Any:
        """Safely load a trusted artifact produced by ProfitPilot AI."""
        if not record.artifact_filename:
            raise ModelArtifactError(
                f"Model '{record.model_uid}' has no persisted artifact (status={record.status})."
            )
        artifact_path = self._safe_artifact_path(record.artifact_filename)
        if not artifact_path.exists():
            raise ModelArtifactError(
                f"Persisted artifact for model '{record.model_uid}' is missing from storage."
            )
        try:
            return joblib.load(artifact_path)
        except Exception as exc:
            raise ModelArtifactError(
                f"Unable to load artifact for model '{record.model_uid}': {exc.__class__.__name__}"
            ) from exc

    def serialize_record(self, record: MLModelRecord) -> dict[str, Any]:
        """Convert ORM record into an API-safe dictionary (never exposing server paths)."""
        artifact_present = False
        if record.artifact_filename and SAFE_ARTIFACT_RE.match(record.artifact_filename):
            artifact_present = (self.model_dir / record.artifact_filename).exists()

        return {
            "model_id": record.model_uid,
            "model_name": record.model_name,
            "model_type": record.model_type,
            "model_version": record.model_version,
            "dataset_id": record.dataset_id,
            "status": record.status,
            "is_active": record.is_active,
            "training_started_at": record.training_started_at.isoformat(),
            "training_completed_at": (
                record.training_completed_at.isoformat()
                if record.training_completed_at
                else None
            ),
            "training_period_start": record.training_period_start,
            "training_period_end": record.training_period_end,
            "training_sample_count": record.training_sample_count,
            "test_sample_count": record.test_sample_count,
            "features": json.loads(record.features_json or "[]"),
            "metrics": json.loads(record.metrics_json or "{}"),
            "parameters": json.loads(record.parameters_json or "{}"),
            "warnings": json.loads(record.warnings_json or "[]"),
            "limitations": record.limitations,
            "artifact_available": artifact_present,
            "failure_reason": record.failure_reason,
        }
