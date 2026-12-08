"""SQLAlchemy ORM model for persisted ML model registry entries."""

from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(UTC)


class MLModelRecord(Base):
    """Metadata and persistence pointer for trained ProfitPilot AI ML models."""

    __tablename__ = "ml_models"
    __table_args__ = (
        CheckConstraint(
            "status IN ('training', 'ready', 'baseline_selected', 'failed', 'superseded')",
            name="ck_ml_models_valid_status",
        ),
        CheckConstraint(
            "training_sample_count >= 0",
            name="ck_ml_models_train_count_non_negative",
        ),
        CheckConstraint(
            "test_sample_count >= 0",
            name="ck_ml_models_test_count_non_negative",
        ),
        Index("ix_ml_models_dataset_name", "dataset_id", "model_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_uid: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    model_name: Mapped[str] = mapped_column(String(64), nullable=False)
    model_type: Mapped[str] = mapped_column(String(128), nullable=False)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.0.0")
    dataset_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ready")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    training_started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    training_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    training_period_start: Mapped[str | None] = mapped_column(String(32), nullable=True)
    training_period_end: Mapped[str | None] = mapped_column(String(32), nullable=True)

    training_sample_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    test_sample_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    features_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    metrics_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    parameters_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    warnings_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    limitations: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Server-controlled filename inside settings.resolved_model_dir (never exposed via API)
    artifact_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
