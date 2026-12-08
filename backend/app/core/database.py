"""SQLAlchemy database engine, session management, and initialization helpers."""

from collections.abc import Generator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """SQLAlchemy declarative base for all ORM models."""


def _build_engine(database_url: str) -> Engine:
    """Create SQLAlchemy engine with SQLite-specific concurrency pragmas when applicable."""
    connect_args = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    engine = create_engine(
        database_url,
        connect_args=connect_args,
        pool_pre_ping=True,
    )

    if database_url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA synchronous=NORMAL;")
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.close()

    return engine


settings = get_settings()
engine = _build_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a scoped database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _migrate_legacy_datasets_table(target_engine: Engine) -> None:
    """Upgrade an existing Phase 1 datasets table in-place if new columns are missing."""
    inspector = inspect(target_engine)
    if "datasets" not in inspector.get_table_names():
        return

    existing_cols = {col["name"] for col in inspector.get_columns("datasets")}
    alters = [
        ("stored_filename", "ALTER TABLE datasets ADD COLUMN stored_filename VARCHAR(255) NOT NULL DEFAULT ''"),
        ("file_path", "ALTER TABLE datasets ADD COLUMN file_path VARCHAR(512) NOT NULL DEFAULT ''"),
        ("file_size", "ALTER TABLE datasets ADD COLUMN file_size INTEGER NOT NULL DEFAULT 0"),
        ("validation_status", "ALTER TABLE datasets ADD COLUMN validation_status VARCHAR(32) NOT NULL DEFAULT 'pending'"),
        ("dataset_type", "ALTER TABLE datasets ADD COLUMN dataset_type VARCHAR(64) NOT NULL DEFAULT 'generic_csv'"),
        ("is_active", "ALTER TABLE datasets ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT 0"),
        ("validation_summary_json", "ALTER TABLE datasets ADD COLUMN validation_summary_json TEXT"),
    ]
    with target_engine.begin() as conn:
        for col_name, ddl in alters:
            if col_name not in existing_cols:
                conn.execute(text(ddl))
        if target_engine.dialect.name == "sqlite":
            conn.execute(
                text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS uq_datasets_single_active "
                    "ON datasets (is_active) WHERE is_active = 1"
                )
            )


def init_db(target_engine: Engine | None = None) -> None:
    """Create all database tables registered on Base metadata."""
    import app.models.conversation
    import app.models.dataset
    import app.models.ml_model  # noqa: F401

    chosen_engine = target_engine or engine
    Base.metadata.create_all(bind=chosen_engine)
    _migrate_legacy_datasets_table(chosen_engine)


def check_db_connection(target_engine: Engine | None = None) -> tuple[bool, str]:
    """Verify database connectivity using a lightweight query."""
    try:
        with (target_engine or engine).connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "connected"
    except SQLAlchemyError as exc:
        return False, f"database_error: {exc.__class__.__name__}"
