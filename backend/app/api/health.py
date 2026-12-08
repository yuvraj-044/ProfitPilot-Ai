"""Health and provider configuration status endpoints."""

from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import check_db_connection, get_db
from app.core.groq_client import GroqClient, get_groq_client
from app.schemas.health import (
    ApplicationStatus,
    BackendStatus,
    DatabaseStatus,
    DatasetAvailabilityStatus,
    GroqConfigStatus,
    HealthResponse,
)
from app.services.dataset_service import DatasetNotFoundError, DatasetService

router = APIRouter(prefix="/api/health", tags=["Health"])


@router.get("", response_model=HealthResponse, summary="Composite system health check")
def get_health(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    groq_client: GroqClient = Depends(get_groq_client),
) -> HealthResponse:
    """Return application, backend, database, dataset, and Groq status without secrets."""
    db_ok, db_detail = check_db_connection()

    dataset_service = DatasetService(settings=settings)
    dataset_available = dataset_service.is_sample_file_available()
    registered_in_db = dataset_service.is_sample_registered(db) if db_ok else False

    active_dataset_id: int | None = None
    active_dataset_name: str | None = None
    if db_ok:
        try:
            active = dataset_service.get_active_dataset(db)
            active_dataset_id = active.id
            active_dataset_name = active.dataset_name
        except DatasetNotFoundError:
            active_dataset_id = None
            active_dataset_name = None

    if dataset_available:
        dataset_detail = (
            "Sample dataset CSV available and registered in database."
            if registered_in_db
            else "Sample dataset CSV available (not yet registered in database)."
        )
    else:
        dataset_detail = (
            f"Sample dataset CSV '{dataset_service.sample_csv_path.name}' is missing."
        )

    groq_status = groq_client.get_config_status()
    overall_status: Literal["ok", "degraded"] = "ok" if db_ok else "degraded"

    return HealthResponse(
        status=overall_status,
        application=ApplicationStatus(
            name=settings.app_name,
            version=settings.api_version,
            environment=settings.app_env,
            status="running",
        ),
        backend=BackendStatus(status="ok"),
        database=DatabaseStatus(
            status="ok" if db_ok else "error",
            connected=db_ok,
            detail=db_detail,
        ),
        dataset=DatasetAvailabilityStatus(
            available=dataset_available,
            registered_in_db=registered_in_db,
            active_dataset_id=active_dataset_id,
            active_dataset_name=active_dataset_name,
            path=dataset_service.sample_csv_path.name,
            detail=dataset_detail,
        ),
        groq=groq_status,
    )


@router.get(
    "/groq",
    response_model=GroqConfigStatus,
    summary="Groq provider configuration status check (no LLM request)",
)
def get_groq_status(
    groq_client: GroqClient = Depends(get_groq_client),
) -> GroqConfigStatus:
    """Check Groq configuration status without making any paid LLM request."""
    return groq_client.get_config_status()
