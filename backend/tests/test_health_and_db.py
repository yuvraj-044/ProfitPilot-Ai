"""Tests for FastAPI startup, root metadata, health endpoints, and database connection."""

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session

from app.core.database import Base, check_db_connection, init_db
from app.models.dataset import Dataset


def test_app_startup_and_root_endpoints(client: TestClient) -> None:
    """Verify app starts cleanly and exposes root project metadata."""
    for path in ("/", "/api"):
        resp = client.get(path)
        assert resp.status_code == 200
        body = resp.json()
        assert body["name"] == "ProfitPilot AI"
        assert body["status"] == "running"
        assert body["health_url"] == "/api/health"


def test_health_endpoint_reports_statuses_without_secrets(
    client: TestClient,
) -> None:
    """Verify GET /api/health returns subsystem statuses and never exposes secrets."""
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()

    assert body["status"] == "ok"
    assert body["application"]["name"] == "ProfitPilot AI"
    assert body["application"]["status"] == "running"
    assert body["backend"]["status"] == "ok"
    assert body["database"]["connected"] is True
    assert body["database"]["status"] == "ok"
    assert body["dataset"]["available"] is True
    assert body["dataset"]["registered_in_db"] is False

    groq_status = body["groq"]
    assert groq_status["provider"] == "groq"
    assert groq_status["configured"] is False
    assert groq_status["api_key_present"] is False
    assert groq_status["model_configured"] is False
    assert groq_status["status"] == "unconfigured"
    assert "api_key" not in str(groq_status.get("message", "")).lower() or "GROQ_API_KEY" in groq_status["message"]


def test_groq_status_endpoint_does_not_leak_secret_or_call_llm(
    client: TestClient,
) -> None:
    """Verify GET /api/health/groq checks config without exposing API key."""
    resp = client.get("/api/health/groq")
    assert resp.status_code == 200
    data = resp.json()
    assert data["provider"] == "groq"
    assert data["configured"] is False
    assert "api_key" not in data or isinstance(data.get("api_key"), bool)
    assert "gsk_" not in resp.text


def test_database_connection_and_schema_initialization(tmp_path) -> None:
    """Verify SQLite connection check and Dataset metadata table initialization."""
    db_path = tmp_path / "db_check.sqlite"
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )
    try:
        init_db(target_engine=engine)
        ok, detail = check_db_connection(target_engine=engine)
        assert ok is True
        assert detail == "connected"

        inspector = inspect(engine)
        assert "datasets" in inspector.get_table_names()
        columns = {col["name"] for col in inspector.get_columns("datasets")}
        assert {
            "id",
            "name",
            "original_filename",
            "file_type",
            "row_count",
            "column_count",
            "upload_date",
            "status",
            "is_sample_dataset",
            "created_at",
            "updated_at",
        }.issubset(columns)
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_dataset_model_persistence(db_session: Session) -> None:
    """Verify Dataset ORM model persists and queries cleanly."""
    record = Dataset(
        name="Test Dataset",
        original_filename="test.csv",
        stored_filename="uuid_test.csv",
        file_path="/tmp/uuid_test.csv",
        file_size=128,
        file_type="csv",
        row_count=10,
        column_count=5,
        status="ready",
        validation_status="passed",
        dataset_type="generic_csv",
        is_active=True,
        is_sample_dataset=False,
    )
    db_session.add(record)
    db_session.commit()
    db_session.refresh(record)

    assert record.id is not None
    assert record.dataset_name == "Test Dataset"
    assert record.file_format == "csv"
    assert record.upload_date is not None
    assert record.created_at is not None
    assert record.status == "ready"
    assert record.is_active is True
