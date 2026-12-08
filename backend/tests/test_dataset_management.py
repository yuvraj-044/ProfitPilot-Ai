"""Phase 4 tests for CSV upload security, profiling, validation, active dataset, and deletion."""

import hashlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.config import REPO_ROOT, Settings
from app.services.active_dataset_service import (
    ActiveDatasetFileMissingError,
    ActiveDatasetService,
    NoActiveDatasetError,
)
from app.services.storage_service import StorageIOError


def test_upload_valid_generic_csv_and_unicode_filename(
    client: TestClient, test_settings: Settings
) -> None:
    """Successful CSV upload saves UUID file, profiles columns, and handles Unicode filenames."""
    csv_bytes = (
        b"date,region,amount,marketing_campaign\n"
        b"2025-01-10,North,120.50,None\n"
        b"2025-01-11,South,200.00,Festive Sale\n"
        b"2025-01-12,,150.25,\n"
    )

    resp = client.post(
        "/api/datasets/upload",
        files={"file": ("../répôrt_sales_2025.csv", csv_bytes, "text/csv")},
        data={"dataset_name": "Regional Sales Upload"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["success"] is True
    ds = body["dataset"]
    assert ds["dataset_name"] == "Regional Sales Upload"
    assert ds["original_filename"] == "répôrt_sales_2025.csv"
    assert ds["stored_filename"].endswith(".csv")
    assert ds["stored_filename"] != ds["original_filename"]
    assert ds["row_count"] == 3
    assert ds["column_count"] == 4
    assert ds["is_active"] is True
    assert ds["is_sample_dataset"] is False
    assert (test_settings.resolved_upload_dir / ds["stored_filename"]).is_file()

    # Check report & 'None' preservation
    report = body["validation_report"]
    assert report["validation_status"] == "passed_with_warnings"
    assert report["detailed_results"]["missing_value_summary"]["total_missing_cells"] == 2

    # Ensure internal path is not leaked in metadata response
    assert "file_path" not in ds


def test_upload_rejects_invalid_extension(client: TestClient) -> None:
    """Non-.csv extensions must be rejected cleanly."""
    resp = client.post(
        "/api/datasets/upload",
        files={"file": ("payload.xlsx", b"a,b\n1,2\n", "application/octet-stream")},
    )
    assert resp.status_code == 400
    assert ".csv" in resp.json()["detail"].lower()


def test_upload_rejects_empty_csv(client: TestClient) -> None:
    """Empty CSV uploads must be rejected without creating DB records."""
    resp = client.post(
        "/api/datasets/upload",
        files={"file": ("empty.csv", b"   \n  ", "text/csv")},
    )
    assert resp.status_code == 400
    assert "empty" in resp.json()["detail"].lower()
    assert client.get("/api/datasets").json()["total"] == 0


def test_upload_rejects_malformed_and_binary_csv(client: TestClient) -> None:
    """Malformed ragged CSV and binary null-byte payloads must be rejected."""
    ragged = b"col_a,col_b\n1,2,3\n"
    r1 = client.post(
        "/api/datasets/upload",
        files={"file": ("ragged.csv", ragged, "text/csv")},
    )
    assert r1.status_code == 400

    binary = b"col_a,col_b\n\x00\x01\x02,bad\n"
    r2 = client.post(
        "/api/datasets/upload",
        files={"file": ("fake.csv", binary, "text/csv")},
    )
    assert r2.status_code == 400


def test_upload_rejects_oversized_file(
    client: TestClient, test_settings: Settings
) -> None:
    """Oversized CSV uploads exceeding MAX_UPLOAD_SIZE_BYTES return 413 and leave no file."""
    test_settings.max_upload_size_bytes_override = 64
    big_csv = b"id,value\n" + (b"1,100\n" * 30)
    resp = client.post(
        "/api/datasets/upload",
        files={"file": ("oversized.csv", big_csv, "text/csv")},
    )
    assert resp.status_code == 413
    assert client.get("/api/datasets").json()["total"] == 0
    if test_settings.resolved_upload_dir.exists():
        assert list(test_settings.resolved_upload_dir.iterdir()) == []


def test_dataset_listing_details_and_pagination(client: TestClient) -> None:
    """Verify paginated dataset listing, single dataset retrieval, and row pagination."""
    for idx in range(3):
        csv_content = (
            "id,metric\n"
            + "\n".join(f"R{r},{r * 10}" for r in range(1, 16))
            + "\n"
        ).encode("utf-8")
        res = client.post(
            "/api/datasets/upload",
            files={"file": (f"ds_{idx}.csv", csv_content, "text/csv")},
            data={"dataset_name": f"Dataset {idx}"},
        )
        assert res.status_code == 201

    list_page1 = client.get("/api/datasets?page=1&page_size=2")
    assert list_page1.status_code == 200
    p1 = list_page1.json()
    assert p1["total"] == 3
    assert p1["total_pages"] == 2
    assert len(p1["items"]) == 2

    target_id = p1["items"][0]["id"]
    details = client.get(f"/api/datasets/{target_id}")
    assert details.status_code == 200
    assert details.json()["id"] == target_id

    preview_p2 = client.get(f"/api/datasets/{target_id}/preview?page=2&page_size=10")
    assert preview_p2.status_code == 200
    prev = preview_p2.json()
    assert prev["total_rows"] == 15
    assert prev["returned_rows"] == 5
    assert prev["total_pages"] == 2
    assert prev["records"][0]["id"] == "R11"


def test_dataset_profiling_missing_duplicates_and_none_category(
    client: TestClient,
) -> None:
    """Verify column profiling, missing counts, duplicate row count, and 'None' preservation."""
    csv_bytes = (
        b"order_id,marketing_campaign,qty,notes\n"
        b"O1,None,2,ok\n"
        b"O1,None,2,ok\n"
        b"O2,,5,\n"
        b"O3,Summer Sale,1,note\n"
    )
    up = client.post(
        "/api/datasets/upload",
        files={"file": ("profile_test.csv", csv_bytes, "text/csv")},
    )
    assert up.status_code == 201
    dataset_id = up.json()["dataset_id"]

    prof_resp = client.get(f"/api/datasets/{dataset_id}/profile")
    assert prof_resp.status_code == 200
    prof = prof_resp.json()
    assert prof["row_count"] == 4
    assert prof["column_count"] == 4
    assert prof["duplicate_row_count"] == 1
    assert prof["missing_value_summary"]["columns_with_missing"] == {
        "marketing_campaign": 1,
        "notes": 1,
    }

    cols = {c["column_name"]: c for c in prof["columns"]}
    assert cols["qty"]["inferred_type"] == "integer"
    assert "None" in cols["marketing_campaign"]["sample_values"]
    assert cols["marketing_campaign"]["missing_count"] == 1


def test_sample_dataset_retail_validation_and_exact_integrity_totals(
    client: TestClient,
) -> None:
    """Validate bundled sample CSV formulas and totals dynamically without modification."""
    load_resp = client.post("/api/datasets/sample/load")
    assert load_resp.status_code == 200
    dataset_id = load_resp.json()["dataset"]["id"]

    val_resp = client.post(f"/api/datasets/{dataset_id}/validate")
    assert val_resp.status_code == 200
    report = val_resp.json()

    assert report["dataset_type"] == "retail_transactions"
    assert report["validation_status"] == "passed_with_warnings"
    assert report["errors"] == []

    retail = report["detailed_results"]["retail_integrity"]
    assert retail["schema_matched"] is True
    assert retail["order_id_duplicates"] == 0
    assert retail["invalid_order_dates"] == 0
    assert retail["marketing_campaign_none_preserved"] is True
    assert retail["marketing_campaign_none_count"] == 684
    assert retail["formula_mismatches"] == {
        "revenue_inr": 0,
        "cogs_inr": 0,
        "gross_profit_inr": 0,
        "net_profit_inr": 0,
    }
    assert retail["total_revenue_inr"] == pytest.approx(3485772.60, abs=0.01)
    assert retail["total_cogs_inr"] == pytest.approx(1911525.00, abs=0.01)
    assert retail["total_gross_profit_inr"] == pytest.approx(1574247.60, abs=0.01)
    assert retail["total_shipping_cost_inr"] == pytest.approx(70192.72, abs=0.01)
    assert retail["total_operating_expense_inr"] == pytest.approx(59978.28, abs=0.01)
    assert retail["total_net_profit_inr"] == pytest.approx(1444076.60, abs=0.01)
    assert retail["total_discount_amount_inr"] == pytest.approx(307640.40, abs=0.01)


def test_active_dataset_selection_switching_and_central_service(
    client: TestClient, db_session: Session
) -> None:
    """Verify active dataset selection, atomic switching, and ActiveDatasetService."""
    active_svc = ActiveDatasetService()
    with pytest.raises(NoActiveDatasetError):
        active_svc.get_active_dataset_metadata(db_session)

    assert client.get("/api/datasets/active").status_code == 404

    sample_load = client.post("/api/datasets/sample/load").json()
    sample_id = sample_load["dataset"]["id"]
    assert sample_load["dataset"]["is_active"] is True

    up = client.post(
        "/api/datasets/upload",
        files={"file": ("second.csv", b"a,b\n1,2\n", "text/csv")},
        data={"dataset_name": "Second Dataset"},
    ).json()
    second_id = up["dataset_id"]
    assert up["dataset"]["is_active"] is False

    # Switch active dataset to second_id
    act = client.post(f"/api/datasets/{second_id}/activate")
    assert act.status_code == 200
    act_body = act.json()
    assert act_body["active_dataset"]["id"] == second_id
    assert act_body["active_dataset"]["is_active"] is True
    assert act_body["previous_active_dataset_id"] == sample_id

    # Verify central ActiveDatasetService reads the switched active dataset
    loaded_meta, loaded_df = active_svc.load_active_dataset(db_session)
    assert loaded_meta.id == second_id
    assert len(loaded_df) == 1
    assert client.get(f"/api/datasets/{sample_id}").json()["is_active"] is False


def test_dataset_deletion_and_sample_file_protection(
    client: TestClient, test_settings: Settings
) -> None:
    """Verify deleting uploaded dataset removes file & clears active state, while sample CSV is preserved."""
    up = client.post(
        "/api/datasets/upload",
        files={"file": ("deletable.csv", b"col1,col2\nx,y\n", "text/csv")},
    ).json()
    up_id = up["dataset_id"]
    stored_path = test_settings.resolved_upload_dir / up["dataset"]["stored_filename"]
    assert stored_path.is_file()

    del_resp = client.delete(f"/api/datasets/{up_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["was_active"] is True
    assert del_resp.json()["file_deleted"] is True
    assert not stored_path.exists()
    assert client.get("/api/datasets/active").status_code == 404

    # Register and delete sample dataset DB record -> source CSV on disk must remain intact
    sample_path = REPO_ROOT / "sample_data" / "profitpilot_retail_business.csv"
    before_hash = hashlib.sha256(sample_path.read_bytes()).hexdigest()

    sample_id = client.post("/api/datasets/sample/load").json()["dataset"]["id"]
    del_sample = client.delete(f"/api/datasets/{sample_id}")
    assert del_sample.status_code == 200
    assert del_sample.json()["file_deleted"] is False
    assert sample_path.is_file()
    assert hashlib.sha256(sample_path.read_bytes()).hexdigest() == before_hash


def test_invalid_dataset_id_returns_404_or_422(client: TestClient) -> None:
    """Missing numeric ID returns 404 and non-numeric ID returns 422."""
    assert client.get("/api/datasets/999999").status_code == 404
    assert client.post("/api/datasets/999999/activate").status_code == 404
    assert client.delete("/api/datasets/999999").status_code == 404
    assert client.get("/api/datasets/not-an-id").status_code == 422


def test_storage_failure_and_db_rollback_cleanup(
    client: TestClient,
    db_session: Session,
    test_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify file cleanup on DB failure and DB preservation when file deletion fails."""
    from app.services import storage_service as storage_mod

    # 1. File storage failure during upload
    def _fail_ensure(self):
        raise StorageIOError("Disk write failed")

    monkeypatch.setattr(storage_mod.StorageService, "ensure_upload_dir", _fail_ensure)
    fail_up = client.post(
        "/api/datasets/upload",
        files={"file": ("good.csv", b"a,b\n1,2\n", "text/csv")},
    )
    assert fail_up.status_code == 500
    monkeypatch.undo()

    # 2. DB commit failure cleans up newly stored file
    def _fail_commit():
        raise OperationalError("COMMIT", {}, Exception("Simulated DB failure"))

    monkeypatch.setattr(db_session, "commit", _fail_commit)
    with pytest.raises(OperationalError):
        client.post(
            "/api/datasets/upload",
            files={"file": ("db_fail.csv", b"a,b\n1,2\n", "text/csv")},
        )
    monkeypatch.undo()
    if test_settings.resolved_upload_dir.exists():
        assert list(test_settings.resolved_upload_dir.iterdir()) == []

    # 3. File deletion failure preserves DB metadata rather than leaving orphan file
    up = client.post(
        "/api/datasets/upload",
        files={"file": ("locked.csv", b"a,b\n1,2\n", "text/csv")},
    ).json()
    ds_id = up["dataset_id"]

    def _fail_delete(self, _path: str) -> bool:
        raise StorageIOError("Permission denied deleting file")

    monkeypatch.setattr(storage_mod.StorageService, "delete_managed_upload", _fail_delete)
    del_err = client.delete(f"/api/datasets/{ds_id}")
    assert del_err.status_code == 500
    monkeypatch.undo()
    assert client.get(f"/api/datasets/{ds_id}").status_code == 200

    # Clean up test file
    assert client.delete(f"/api/datasets/{ds_id}").status_code == 200


def test_active_dataset_missing_file_detected(
    client: TestClient, db_session: Session, test_settings: Settings
) -> None:
    """ActiveDatasetService reports missing backing file cleanly."""
    up = client.post(
        "/api/datasets/upload",
        files={"file": ("vanish.csv", b"a,b\n1,2\n", "text/csv")},
    ).json()
    stored_path = test_settings.resolved_upload_dir / up["dataset"]["stored_filename"]
    stored_path.unlink()

    svc = ActiveDatasetService()
    ok, msg, _ = svc.validate_active_dataset_availability(db_session)
    assert ok is False
    assert "missing" in msg.lower()
    with pytest.raises(ActiveDatasetFileMissingError):
        svc.load_active_dataset(db_session)


def test_upload_supports_multiline_quoted_csv_fields(client: TestClient) -> None:
    """Valid RFC-4180 CSV with embedded newlines inside quoted fields must parse cleanly."""
    csv_bytes = (
        b'id,notes,amount\n'
        b'1,"Line one\nLine two",45.50\n'
        b'2,"Single line",10.00\n'
    )

    resp = client.post(
        "/api/datasets/upload",
        files={"file": ("multiline.csv", csv_bytes, "text/csv")},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["dataset"]["row_count"] == 2
    assert body["validation_report"]["validation_status"] == "passed"


def test_duplicate_and_empty_headers_fail_validation_and_cannot_activate(
    client: TestClient,
) -> None:
    """Duplicate/blank column names mark dataset failed and block activation."""
    bad_csv = b"id,id,,value\n1,2,x,10\n"
    up = client.post(
        "/api/datasets/upload",
        files={"file": ("bad_headers.csv", bad_csv, "text/csv")},
    )
    assert up.status_code == 201
    body = up.json()
    assert body["validation_report"]["validation_status"] == "failed"
    codes = {e["code"] for e in body["validation_report"]["errors"]}
    assert "duplicate_column_names" in codes
    assert "empty_column_names" in codes

    # Activating a failed dataset must return 422
    ds_id = body["dataset_id"]
    act = client.post(f"/api/datasets/{ds_id}/activate")
    assert act.status_code == 422


def test_sample_endpoint_does_not_expose_absolute_server_path(
    client: TestClient,
) -> None:
    """GET /api/datasets/sample must not leak host filesystem directories."""
    resp = client.get("/api/datasets/sample")
    assert resp.status_code == 200
    file_path = resp.json()["file_path"]
    assert not Path(file_path).is_absolute()
    assert file_path == "sample_data/profitpilot_retail_business.csv"
