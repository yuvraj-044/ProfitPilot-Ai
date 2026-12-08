"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve repository root: backend/app/core/config.py -> ProfitPilotAi/
REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Environment-driven application settings."""

    model_config = SettingsConfigDict(
        env_file=(
            str(BACKEND_DIR / ".env"),
            str(REPO_ROOT / ".env"),
        ),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="ProfitPilot AI", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    api_version: str = Field(default="0.1.0", alias="API_VERSION")

    database_url: str = Field(
        default="sqlite:///./profitpilot.db",
        alias="DATABASE_URL",
    )

    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    groq_model: str = Field(default="", alias="GROQ_MODEL")
    groq_base_url: str = Field(
        default="https://api.groq.com/openai/v1",
        alias="GROQ_BASE_URL",
    )
    groq_timeout_seconds: float = Field(default=30.0, alias="GROQ_TIMEOUT_SECONDS")
    groq_max_retries: int = Field(default=2, alias="GROQ_MAX_RETRIES")

    frontend_url: str = Field(default="http://localhost:3000", alias="FRONTEND_URL")
    backend_host: str = Field(default="127.0.0.1", alias="BACKEND_HOST")
    backend_port: int = Field(default=8000, alias="BACKEND_PORT")

    sample_dataset_path: Path = Field(
        default=REPO_ROOT / "sample_data" / "profitpilot_retail_business.csv",
        alias="SAMPLE_DATASET_PATH",
    )
    upload_dir: Path = Field(
        default=BACKEND_DIR / "storage" / "uploads",
        alias="UPLOAD_DIR",
    )
    model_dir: Path = Field(
        default=BACKEND_DIR / "storage" / "models",
        alias="MODEL_DIR",
    )
    max_upload_size_mb: int = Field(default=25, alias="MAX_UPLOAD_SIZE_MB")
    max_upload_size_bytes_override: int | None = Field(
        default=None, alias="MAX_UPLOAD_SIZE_BYTES"
    )

    @property
    def resolved_upload_dir(self) -> Path:
        """Return absolute path to the backend upload storage directory."""
        path = Path(self.upload_dir)
        if not path.is_absolute():
            return (BACKEND_DIR / path).resolve()
        return path.resolve()

    @property
    def resolved_model_dir(self) -> Path:
        """Return absolute path to the trusted backend ML model artifact directory."""
        path = Path(self.model_dir)
        if not path.is_absolute():
            return (BACKEND_DIR / path).resolve()
        return path.resolve()

    @property
    def max_upload_size_bytes(self) -> int:
        """Return configured maximum CSV upload size in bytes."""
        if (
            self.max_upload_size_bytes_override is not None
            and self.max_upload_size_bytes_override > 0
        ):
            return int(self.max_upload_size_bytes_override)
        return max(1, int(self.max_upload_size_mb)) * 1024 * 1024

    @property
    def cors_origins(self) -> list[str]:
        """Return deduplicated allowed CORS origins for local and configured frontends."""
        candidates = [
            self.frontend_url.rstrip("/"),
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
        seen: list[str] = []
        for origin in candidates:
            if origin and origin not in seen:
                seen.append(origin)
        return seen


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
