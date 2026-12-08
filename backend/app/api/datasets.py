"""Dataset upload, management, profiling, validation, preview, and activation endpoints."""

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi import (
    Path as PathParam,
)
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.schemas.dataset import (
    DatasetActivationResponse,
    DatasetDeleteResponse,
    DatasetMetadataResponse,
    DatasetPreviewResponse,
    DatasetProfileResponse,
    DatasetUploadResponse,
    DatasetValidationReportResponse,
    DatasetValidationSummary,
    PaginatedDatasetResponse,
    SampleDatasetLoadResponse,
)
from app.services.csv_parser import CSVParseError
from app.services.dataset_service import (
    DatasetConflictError,
    DatasetNotFoundError,
    DatasetService,
    DatasetValidationError,
)
from app.services.storage_service import (
    StorageIOError,
    StorageSecurityError,
    StorageSizeError,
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
    """Inspect and validate the bundled sample retail CSV without modifying it."""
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
    """Return a limited preview slice of the bundled sample dataset."""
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
    summary="Register the bundled sample dataset in SQLite idempotently",
)
def load_sample_dataset(
    db: Session = Depends(get_db),
    service: DatasetService = Depends(get_dataset_service),
) -> SampleDatasetLoadResponse:
    """Register the bundled sample dataset without creating duplicate records."""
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


@router.post(
    "/upload",
    response_model=DatasetUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload, validate, profile, and register a CSV dataset",
)
async def upload_dataset(
    file: UploadFile = File(..., description="CSV file to upload"),
    dataset_name: str | None = Form(default=None),
    activate: bool = Form(default=False),
    db: Session = Depends(get_db),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetUploadResponse:
    """Accept a CSV file via multipart/form-data, validate safely, and store metadata."""
    try:
        return await service.upload_dataset(
            db=db,
            upload=file,
            requested_name=dataset_name,
            activate=activate,
        )
    except StorageSizeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=str(exc),
        ) from exc
    except (StorageSecurityError, CSVParseError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except StorageIOError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.get(
    "",
    response_model=PaginatedDatasetResponse,
    summary="List registered datasets with pagination",
)
def list_datasets(
    page: int = Query(default=1, ge=1, description="1-based page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page (1-100)"),
    db: Session = Depends(get_db),
    service: DatasetService = Depends(get_dataset_service),
) -> PaginatedDatasetResponse:
    """Return paginated dataset metadata records."""
    return service.list_datasets(db=db, page=page, page_size=page_size)


@router.get(
    "/active",
    response_model=DatasetMetadataResponse,
    summary="Get the currently active dataset",
)
def get_active_dataset(
    db: Session = Depends(get_db),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetMetadataResponse:
    """Return metadata for the currently active dataset."""
    try:
        return service.get_active_dataset(db=db)
    except DatasetNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(
    "/{dataset_id}",
    response_model=DatasetMetadataResponse,
    summary="Get dataset metadata by ID",
)
def get_dataset_details(
    dataset_id: int = PathParam(..., ge=1, description="Numeric dataset ID"),
    db: Session = Depends(get_db),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetMetadataResponse:
    """Return dataset metadata for the specified dataset ID."""
    try:
        return service.get_dataset_metadata(db=db, dataset_id=dataset_id)
    except DatasetNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(
    "/{dataset_id}/preview",
    response_model=DatasetPreviewResponse,
    summary="Get paginated preview rows for a dataset",
)
def get_dataset_preview(
    dataset_id: int = PathParam(..., ge=1, description="Numeric dataset ID"),
    page: int = Query(default=1, ge=1, description="1-based page number"),
    page_size: int = Query(default=10, ge=1, le=50, description="Rows per page (1-50)"),
    db: Session = Depends(get_db),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetPreviewResponse:
    """Return a bounded page of records for the specified dataset."""
    try:
        return service.get_dataset_preview(
            db=db, dataset_id=dataset_id, page=page, page_size=page_size
        )
    except DatasetNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except CSVParseError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.get(
    "/{dataset_id}/profile",
    response_model=DatasetProfileResponse,
    summary="Get column profile and missing/duplicate summary for a dataset",
)
def get_dataset_profile(
    dataset_id: int = PathParam(..., ge=1, description="Numeric dataset ID"),
    db: Session = Depends(get_db),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetProfileResponse:
    """Return inferred types, missing percentages, unique counts, and duplicates."""
    try:
        return service.get_dataset_profile(db=db, dataset_id=dataset_id)
    except (DatasetNotFoundError, FileNotFoundError) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except CSVParseError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.post(
    "/{dataset_id}/validate",
    response_model=DatasetValidationReportResponse,
    summary="Run structural and data quality validation on a dataset",
)
def validate_dataset(
    dataset_id: int = PathParam(..., ge=1, description="Numeric dataset ID"),
    db: Session = Depends(get_db),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetValidationReportResponse:
    """Run validation checks and return a structured validation report."""
    try:
        return service.validate_dataset_by_id(db=db, dataset_id=dataset_id)
    except DatasetNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.post(
    "/{dataset_id}/activate",
    response_model=DatasetActivationResponse,
    summary="Set the specified dataset as the active dataset",
)
def activate_dataset(
    dataset_id: int = PathParam(..., ge=1, description="Numeric dataset ID"),
    db: Session = Depends(get_db),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetActivationResponse:
    """Activate the specified dataset while deactivating any prior active dataset."""
    try:
        return service.activate_dataset(db=db, dataset_id=dataset_id)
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
    except DatasetConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.delete(
    "/{dataset_id}",
    response_model=DatasetDeleteResponse,
    summary="Delete a dataset record and its managed uploaded CSV file",
)
def delete_dataset(
    dataset_id: int = PathParam(..., ge=1, description="Numeric dataset ID"),
    db: Session = Depends(get_db),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetDeleteResponse:
    """Safely delete a dataset record and its stored upload file."""
    try:
        return service.delete_dataset(db=db, dataset_id=dataset_id)
    except DatasetNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except (StorageSecurityError, StorageIOError, DatasetConflictError) as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
