"""Central active dataset service for future analytics, ML, and AI modules."""

from pathlib import Path

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.dataset import Dataset
from app.services.csv_parser import read_csv_safely


class NoActiveDatasetError(LookupError):
    """Raised when no dataset is currently marked active."""


class ActiveDatasetFileMissingError(FileNotFoundError):
    """Raised when the active dataset's backing CSV file is missing from storage."""


class ActiveDatasetService:
    """Provides a single entry point for retrieving and loading the active dataset."""

    def get_active_dataset_metadata(self, db: Session) -> Dataset:
        """Return the currently active Dataset ORM record or raise NoActiveDatasetError."""
        active = db.execute(
            select(Dataset).where(Dataset.is_active.is_(True))
        ).scalar_one_or_none()
        if active is None:
            raise NoActiveDatasetError(
                "No active dataset is currently selected. Upload or activate a dataset first."
            )
        return active

    def validate_active_dataset_availability(self, db: Session) -> tuple[bool, str, Dataset | None]:
        """Check whether an active dataset exists and its backing CSV file is readable."""
        try:
            active = self.get_active_dataset_metadata(db)
        except NoActiveDatasetError as exc:
            return False, str(exc), None

        csv_path = Path(active.file_path)
        if not csv_path.is_file():
            return (
                False,
                f"Active dataset '{active.name}' file is missing from storage.",
                active,
            )
        return True, "active_dataset_available", active

    def load_active_dataset(self, db: Session) -> tuple[Dataset, pd.DataFrame]:
        """Load the active dataset CSV safely preserving literal 'None' strings."""
        active = self.get_active_dataset_metadata(db)
        csv_path = Path(active.file_path)
        if not csv_path.is_file():
            raise ActiveDatasetFileMissingError(
                f"Active dataset '{active.name}' CSV file is missing from storage."
            )
        df = read_csv_safely(csv_path)
        return active, df
