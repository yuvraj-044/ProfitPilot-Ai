"""Dataset metadata ORM model."""

from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(UTC)


class Dataset(Base):
    """Metadata record for registered sample and user-uploaded datasets."""

    __tablename__ = "datasets"
    __table_args__ = (
        CheckConstraint("row_count >= 0", name="ck_datasets_row_count_non_negative"),
        CheckConstraint(
            "column_count >= 0", name="ck_datasets_column_count_non_negative"
        ),
        CheckConstraint("file_size >= 0", name="ck_datasets_file_size_non_negative"),
        CheckConstraint(
            "status IN ('ready', 'registered', 'uploaded', 'validated', 'invalid', 'error', 'archived')",
            name="ck_datasets_valid_status",
        ),
        CheckConstraint(
            "validation_status IN ('pending', 'passed', 'passed_with_warnings', 'failed')",
            name="ck_datasets_valid_validation_status",
        ),
        Index(
            "uq_datasets_single_active",
            "is_active",
            unique=True,
            sqlite_where=text("is_active = 1"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    file_type: Mapped[str] = mapped_column(String(32), nullable=False, default="csv")
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    column_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ready")
    validation_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending"
    )
    dataset_type: Mapped[str] = mapped_column(
        String(64), nullable=False, default="generic_csv"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_sample_dataset: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    validation_summary_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    upload_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
    )

    @property
    def dataset_name(self) -> str:
        """Alias exposing dataset_name consistently with Phase 4 spec."""
        return self.name

    @property
    def file_format(self) -> str:
        """Alias exposing file_format consistently with Phase 4 spec."""
        return self.file_type

    @property
    def upload_timestamp(self) -> datetime:
        """Alias exposing upload_timestamp consistently with Phase 4 spec."""
        return self.upload_date

    @property
    def last_updated_timestamp(self) -> datetime:
        """Alias exposing last_updated_timestamp consistently with Phase 4 spec."""
        return self.updated_at
