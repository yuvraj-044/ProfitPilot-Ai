"""Secure local file storage service for uploaded CSV datasets."""

import re
import shutil
import tempfile
import unicodedata
import uuid
from pathlib import Path, PurePosixPath, PureWindowsPath

from fastapi import UploadFile

from app.core.config import Settings, get_settings
from app.services.csv_parser import CSVParseError, validate_csv_structure_bytes


class StorageSecurityError(ValueError):
    """Raised when an upload fails extension, path, or content security checks."""


class StorageSizeError(ValueError):
    """Raised when an uploaded file exceeds the configured size limit."""


class StorageIOError(RuntimeError):
    """Raised when saving or deleting a managed dataset file fails."""


def sanitize_display_filename(raw_filename: str | None) -> str:
    """Sanitize an uploaded filename for safe metadata display (never used as disk path)."""
    if not raw_filename:
        return "uploaded_dataset.csv"
    # Strip any Windows or POSIX directory components to neutralize path traversal
    posix_name = PurePosixPath(raw_filename).name
    win_name = PureWindowsPath(posix_name).name
    normalized = unicodedata.normalize("NFKC", win_name).strip()
    cleaned = re.sub(r"[\x00-\x1f\x7f/\\]+", "_", normalized)
    return cleaned[:255] or "uploaded_dataset.csv"


def derive_dataset_name(
    requested_name: str | None, display_filename: str
) -> str:
    """Derive a clean human-readable dataset name."""
    if requested_name and requested_name.strip():
        return unicodedata.normalize("NFKC", requested_name.strip())[:200]
    stem = Path(display_filename).stem.strip()
    return (stem or "Uploaded Dataset")[:200]


class StorageService:
    """Manages server-controlled UUID CSV storage with atomic writes and safe deletion."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    @property
    def upload_dir(self) -> Path:
        """Return configured upload storage directory path."""
        return self._settings.resolved_upload_dir

    @property
    def max_upload_size_bytes(self) -> int:
        """Return maximum allowed upload size in bytes."""
        return self._settings.max_upload_size_bytes

    def ensure_upload_dir(self) -> Path:
        """Ensure the managed upload directory exists."""
        target = self.upload_dir
        try:
            target.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise StorageIOError(f"Unable to prepare upload storage: {exc}") from exc
        return target

    async def save_validated_csv_upload(
        self, upload: UploadFile
    ) -> tuple[str, str, Path, int]:
        """Validate and persist an uploaded CSV file using a server-generated UUID filename.

        Returns `(display_filename, stored_filename, stored_path, file_size)`.
        Cleans up temporary files automatically if validation or storage fails.
        """
        display_filename = sanitize_display_filename(upload.filename)
        if not display_filename.lower().endswith(".csv"):
            raise StorageSecurityError(
                "Invalid file extension. Only .csv files are accepted."
            )

        max_bytes = self.max_upload_size_bytes
        chunks: list[bytes] = []
        total_bytes = 0
        chunk_size = 64 * 1024

        try:
            while True:
                chunk = await upload.read(chunk_size)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    max_mb = max_bytes / (1024 * 1024)
                    raise StorageSizeError(
                        f"File exceeds maximum allowed upload size ({max_mb:.1f} MB)."
                    )
                chunks.append(chunk)
        finally:
            await upload.close()

        raw_bytes = b"".join(chunks)
        if total_bytes == 0 or len(raw_bytes.strip()) == 0:
            raise CSVParseError("Uploaded CSV file is empty.")

        # Validate content structure before persisting to managed storage
        validate_csv_structure_bytes(raw_bytes)

        upload_dir = self.ensure_upload_dir()
        stored_filename = f"{uuid.uuid4().hex}.csv"
        final_path = (upload_dir / stored_filename).resolve()

        # Defense-in-depth: guarantee resolved path remains strictly inside upload_dir
        if final_path.parent != upload_dir:
            raise StorageSecurityError("Resolved storage path escaped upload directory.")

        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=upload_dir,
                prefix=".tmp_upload_",
                suffix=".csv",
                delete=False,
            ) as tmp_file:
                tmp_path = Path(tmp_file.name)
                tmp_file.write(raw_bytes)
                tmp_file.flush()

            shutil.move(str(tmp_path), str(final_path))
            tmp_path = None
        except OSError as exc:
            raise StorageIOError(f"Failed to persist uploaded CSV: {exc}") from exc
        finally:
            if tmp_path is not None and tmp_path.exists():
                tmp_path.unlink(missing_ok=True)

        return display_filename, stored_filename, final_path, total_bytes

    def resolve_managed_file(self, stored_path_str: str) -> Path:
        """Resolve a persisted dataset file path strictly within managed storage or sample CSV."""
        candidate = Path(stored_path_str).resolve()
        sample_path = Path(self._settings.sample_dataset_path).resolve()
        upload_dir = self.upload_dir
        if candidate != sample_path and upload_dir not in candidate.parents:
            raise StorageSecurityError(
                "Refusing to access dataset file outside managed storage."
            )
        if not candidate.is_file():
            raise FileNotFoundError("Dataset file is missing from storage.")
        return candidate

    def delete_managed_upload(self, stored_path_str: str) -> bool:
        """Delete a stored uploaded CSV file cleanly without touching sample data."""
        candidate = Path(stored_path_str).resolve()
        sample_path = Path(self._settings.sample_dataset_path).resolve()

        if candidate == sample_path:
            # Never delete the bundled sample CSV from disk
            return False

        upload_dir = self.upload_dir
        if upload_dir not in candidate.parents:
            raise StorageSecurityError(
                "Refusing to delete file outside managed upload storage."
            )

        if not candidate.exists():
            return False

        try:
            candidate.unlink()
            return True
        except OSError as exc:
            raise StorageIOError(f"Failed to delete stored CSV file: {exc}") from exc

    def cleanup_failed_upload(self, stored_path: Path) -> None:
        """Best-effort cleanup if database registration fails after file storage."""
        try:
            upload_dir = self.upload_dir
            resolved = stored_path.resolve()
            if upload_dir in resolved.parents and resolved.exists():
                resolved.unlink(missing_ok=True)
        except OSError:
            pass
