"""Pydantic schemas for health, root info, and provider status endpoints."""

from typing import Literal

from pydantic import BaseModel, Field


class RootInfoResponse(BaseModel):
    """Basic project metadata returned at root endpoints."""

    name: str
    version: str
    environment: str
    status: str
    docs_url: str
    health_url: str


class ApplicationStatus(BaseModel):
    """Application runtime metadata."""

    name: str
    version: str
    environment: str
    status: Literal["running"]


class BackendStatus(BaseModel):
    """Backend service liveness status."""

    status: Literal["ok"]


class DatabaseStatus(BaseModel):
    """Database connectivity status."""

    status: Literal["ok", "error"]
    connected: bool
    detail: str


class DatasetAvailabilityStatus(BaseModel):
    """Sample dataset and active dataset availability status."""

    available: bool
    registered_in_db: bool
    active_dataset_id: int | None = None
    active_dataset_name: str | None = None
    path: str
    detail: str


class GroqConfigStatus(BaseModel):
    """Sanitized Groq configuration status (never includes secrets)."""

    provider: Literal["groq"] = "groq"
    configured: bool
    api_key_present: bool
    model_configured: bool
    model: str | None = None
    base_url: str
    status: Literal["configured", "partially_configured", "unconfigured"]
    message: str = Field(
        description="Human-readable status description without sensitive data."
    )


class HealthResponse(BaseModel):
    """Composite health check response."""

    status: Literal["ok", "degraded"]
    application: ApplicationStatus
    backend: BackendStatus
    database: DatabaseStatus
    dataset: DatasetAvailabilityStatus
    groq: GroqConfigStatus
