"""Tests for sample dataset validation, preview, API endpoints, and DB registration."""

import hashlib
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import REPO_ROOT, Settings
from app.models.dataset import Dataset
from app.services.dataset_service import DatasetService


def test_sample_dataset_file_exists_and_matches_original() -> None:
    """Verify sample_data/profitpilot_retail_business.csv exists and matches original."""
    sample_path = REPO_ROOT / "sample_data" / "profitpilot_retail_business.csv"
    original_path = REPO_ROOT / "data" / "profitpilot_retail_business.csv"
    assert sample_path.is_file()
    assert original_path.is_file()
    assert (
        hashlib.sha256(sample_path.read_bytes()).hexdigest()
        == hashlib.sha256(original_path.read_bytes()).hexdigest()
    )


def test_missing_sample_dataset_is_reported_clearly(tmp_path: Path) -> None:
    """Missing CSV is reported cleanly without generating fake replacement data."""
    missing_path = tmp_path / "does_not_exist.csv"
    settings = Settings(SAMPLE_DATASET_PATH=missing_path)
    service = DatasetService(settings=settings)

    summary = service.validate_and_summarize_sample()
    assert summary.available is False
    assert summary.is_valid is False
    assert summary.error is not None
    assert "not found" in summary.error.lower()
    assert not missing_path.exists()


def test_sample_dataset_validation_preserves_none_and_stats(db_session: Session) -> None:
    """Validate 1500x29 schema, 2025 dates, INR entities, and 'None' campaign category."""
    sample_path = REPO_ROOT / "sample_data" / "profitpilot_retail_business.csv"
    before_hash = hashlib.sha256(sample_path.read_bytes()).hexdigest()

    service = DatasetService(settings=Settings(SAMPLE_DATASET_PATH=sample_path))
    summary = service.validate_and_summarize_sample(db=db_session)

    assert summary.available is True
    assert summary.is_valid is True
    assert summary.currency == "INR"
    assert summary.row_count == 1500
    assert summary.column_count == 29
    assert summary.missing_required_columns == []
    assert summary.invalid_order_dates == 0
    assert summary.date_range.start == "2025-01-01"
    assert summary.date_range.end == "2025-12-31"
    assert summary.unique_orders == 1500
    assert summary.unique_customers == 250
    assert summary.unique_products == 12
    assert summary.unique_employees == 15
    assert summary.unique_categories == 6
    assert summary.unique_regions == 5
    assert summary.unique_sales_channels == 3

    # Critical: "None" in marketing_campaign must be preserved as a valid category (684 rows)
    assert summary.marketing_campaign_none_preserved is True
    assert summary.marketing_campaign_values.get("None") == 684

    # Only truly empty cells are reported as missing
    assert summary.missing_values.columns_with_missing == {
        "city": 8,
        "marketing_campaign": 6,
        "employee_hours_for_order": 5,
    }
    assert summary.missing_values.total_missing_cells == 19
    assert summary.numeric_validation.is_valid is True

    # Ensure source CSV was never modified
    after_hash = hashlib.sha256(sample_path.read_bytes()).hexdigest()
    assert before_hash == after_hash


def test_get_sample_dataset_endpoint(client: TestClient) -> None:
    """Verify GET /api/datasets/sample returns expected validation summary."""
    resp = client.get("/api/datasets/sample")
    assert resp.status_code == 200
    data = resp.json()

    assert data["available"] is True
    assert data["dataset_name"] == "ProfitPilot Retail Business Sample (INR)"
    assert data["row_count"] == 1500
    assert data["column_count"] == 29
    assert data["date_range"] == {"start": "2025-01-01", "end": "2025-12-31"}
    assert data["unique_customers"] == 250
    assert data["unique_products"] == 12
    assert data["unique_employees"] == 15
    assert data["missing_values"]["total_missing_cells"] == 19
    assert data["marketing_campaign_none_preserved"] is True


def test_get_sample_dataset_preview_is_bounded(client: TestClient) -> None:
    """Verify GET /api/datasets/sample/preview returns a limited slice, never full CSV."""
    resp = client.get("/api/datasets/sample/preview?limit=5&offset=1")
    assert resp.status_code == 200
    data = resp.json()

    assert data["total_rows"] == 1500
    assert data["returned_rows"] == 5
    assert data["limit"] == 5
    assert data["offset"] == 1
    assert len(data["columns"]) == 29
    assert len(data["records"]) == 5
    assert data["records"][0]["order_id"] == "ORD00002"
    assert data["records"][0]["marketing_campaign"] == "None"

    # Reject unbounded limit > 50
    bad_resp = client.get("/api/datasets/sample/preview?limit=1500")
    assert bad_resp.status_code == 422


def test_load_sample_dataset_registers_and_prevents_duplicates(
    client: TestClient, db_session: Session
) -> None:
    """Verify POST /api/datasets/sample/load registers once and is idempotent."""
    first = client.post("/api/datasets/sample/load")
    assert first.status_code == 200
    first_data = first.json()
    assert first_data["success"] is True
    assert first_data["created"] is True
    assert first_data["dataset"]["row_count"] == 1500
    assert first_data["dataset"]["column_count"] == 29
    assert first_data["dataset"]["is_sample_dataset"] is True
    assert first_data["dataset"]["status"] == "registered"

    # Second call must NOT create a duplicate record
    second = client.post("/api/datasets/sample/load")
    assert second.status_code == 200
    second_data = second.json()
    assert second_data["success"] is True
    assert second_data["created"] is False
    assert second_data["dataset"]["id"] == first_data["dataset"]["id"]

    count = db_session.execute(
        select(func.count()).select_from(Dataset).where(Dataset.is_sample_dataset.is_(True))
    ).scalar_one()
    assert count == 1

    # Health endpoint now reflects registered_in_db = True
    health = client.get("/api/health").json()
    assert health["dataset"]["available"] is True
    assert health["dataset"]["registered_in_db"] is True
