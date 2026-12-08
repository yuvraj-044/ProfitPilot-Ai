"""Sample dataset inspection, preview, and registration endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.schemas.dataset import (
    DatasetPreviewResponse,
    DatasetValidationSummary,
    SampleDatasetLoadResponse,
)
from app.services.dataset_service import (
    DatasetNotFoundError,
    DatasetService,
    DatasetValidationError,
)

router = APIRouter(prefix="/api/datasets", tags=["Datasets"])


def get_dataset_service(settings: Settings = Depends(get_settings)) -> DatasetService:
    """Dependency returning DatasetService bound to application settings."""
    return DatasetService(settings=settings)


@router.get(
    "/sample",
    response_model=DatasetValidationSummary,
    summary="Get sample dataset availability and validation summary",
)
def get_sample_dataset_summary(
    db: Session = Depends(get_db),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetValidationSummary:
    """Inspect and validate the sample retail CSV without modifying it."""
    return service.validate_and_summarize_sample(db=db)


@router.get(
    "/sample/preview",
    response_model=DatasetPreviewResponse,
    summary="Get bounded preview rows from the sample dataset",
)
def get_sample_dataset_preview(
    limit: int = Query(default=10, ge=1, le=50, description="Max rows to return (1-50)"),
    offset: int = Query(default=0, ge=0, description="Zero-based row offset"),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetPreviewResponse:
    """Return a limited preview slice of the sample dataset."""
    try:
        return service.get_sample_preview(limit=limit, offset=offset)
    except DatasetNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.post(
    "/sample/load",
    response_model=SampleDatasetLoadResponse,
    summary="Register the sample dataset in SQLite idempotently",
)
def load_sample_dataset(
    db: Session = Depends(get_db),
    service: DatasetService = Depends(get_dataset_service),
) -> SampleDatasetLoadResponse:
    """Register the sample dataset in the database without duplicating records."""
    try:
        return service.register_sample_dataset(db=db)
    except DatasetNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except DatasetValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
