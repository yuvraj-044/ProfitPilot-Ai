"""Shared pytest fixtures for isolated DB, temp upload storage, and FastAPI test client."""

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import REPO_ROOT, Settings
from app.core.database import get_db, init_db
from app.main import create_app


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    """Return isolated test settings pointing to temp SQLite DB, upload dir, and sample CSV."""
    db_file = tmp_path / "test_profitpilot.db"
    upload_dir = tmp_path / "uploads"
    model_dir = tmp_path / "models"
    return Settings(
        APP_NAME="ProfitPilot AI",
        APP_ENV="test",
        DATABASE_URL=f"sqlite:///{db_file}",
        GROQ_API_KEY="",
        GROQ_MODEL="",
        GROQ_BASE_URL="https://api.groq.com/openai/v1",
        SAMPLE_DATASET_PATH=REPO_ROOT / "sample_data" / "profitpilot_retail_business.csv",
        UPLOAD_DIR=upload_dir,
        MODEL_DIR=model_dir,
        MAX_UPLOAD_SIZE_MB=25,
    )


@pytest.fixture()
def db_session(tmp_path: Path) -> Generator[Session, None, None]:
    """Create a fresh SQLite database session per test."""
    db_file = tmp_path / "unit_test.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()

    init_db(target_engine=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def client(
    db_session: Session, test_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> Generator[TestClient, None, None]:
    """Return a FastAPI TestClient wired to an isolated test DB and temp upload directory."""
    from app.api import ai as ai_api
    from app.api import datasets as datasets_api
    from app.api import health as health_api
    from app.api import ml as ml_api
    from app.core import config as config_mod
    from app.core import database as database_mod
    from app.core import groq_client as groq_client_mod
    from app.core.groq_client import GroqClient
    from app.ml.model_service import MLModelService
    from app.services.dataset_service import DatasetService

    monkeypatch.setattr(config_mod, "get_settings", lambda: test_settings)
    monkeypatch.setattr(health_api, "get_settings", lambda: test_settings)
    monkeypatch.setattr(datasets_api, "get_settings", lambda: test_settings)
    monkeypatch.setattr(ml_api, "get_settings", lambda: test_settings)
    monkeypatch.setattr(ai_api, "get_settings", lambda: test_settings)
    monkeypatch.setattr(groq_client_mod, "get_settings", lambda: test_settings)
    monkeypatch.setattr(
        database_mod,
        "check_db_connection",
        lambda target_engine=None: (True, "connected"),
    )
    monkeypatch.setattr(
        health_api,
        "check_db_connection",
        lambda target_engine=None: (True, "connected"),
    )

    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[health_api.get_groq_client] = lambda: GroqClient(
        settings=test_settings
    )
    app.dependency_overrides[datasets_api.get_dataset_service] = (
        lambda: DatasetService(settings=test_settings)
    )
    app.dependency_overrides[ml_api.get_ml_service] = (
        lambda: MLModelService(settings=test_settings)
    )
    app.dependency_overrides[ai_api.get_groq_client] = lambda: GroqClient(
        settings=test_settings
    )

    with TestClient(app) as test_client:
        yield test_client
