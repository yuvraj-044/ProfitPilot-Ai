"""Integration tests for all 12 /api/ml/* REST endpoints."""

from fastapi.testclient import TestClient


def _activate_sample_dataset(client: TestClient) -> int:
    resp = client.post("/api/datasets/sample/load")
    assert resp.status_code == 200, resp.text
    dataset_id = int(resp.json()["dataset"]["id"])
    act_resp = client.post(f"/api/datasets/{dataset_id}/activate")
    assert act_resp.status_code == 200, act_resp.text
    return dataset_id


def test_ml_endpoints_require_active_dataset(client: TestClient) -> None:
    r_status = client.get("/api/ml/status")
    assert r_status.status_code == 200
    assert r_status.json()["active_dataset_available"] is False

    assert client.post("/api/ml/forecast/train").status_code == 404
    assert client.get("/api/ml/customers/inactivity-risk").status_code == 404
    assert client.post("/api/ml/anomalies/detect").status_code == 404
    assert client.post("/api/ml/demand/train").status_code == 404


def test_ml_full_pipeline_across_all_12_endpoints(client: TestClient) -> None:
    dataset_id = _activate_sample_dataset(client)

    # 1. ML Status & Forecast Summary before training
    r_status = client.get("/api/ml/status")
    assert r_status.status_code == 200
    assert r_status.json()["active_dataset_available"] is True
    assert r_status.json()["dataset_id"] == dataset_id

    r_sum_before = client.get("/api/ml/forecast/summary")
    assert r_sum_before.status_code == 200
    assert r_sum_before.json()["trained"] is False
    assert client.get("/api/ml/forecast").status_code == 404

    # 2. Train Sales Forecast (daily) -> predict -> evaluate -> summary
    r_train_fc = client.post("/api/ml/forecast/train", json={"granularity": "daily"})
    assert r_train_fc.status_code == 200, r_train_fc.text
    fc_model_id = r_train_fc.json()["model"]["model_id"]
    assert r_train_fc.json()["model"]["dataset_id"] == dataset_id
    assert "artifact_filename" not in r_train_fc.json()["model"]

    r_sum_after = client.get("/api/ml/forecast/summary")
    assert r_sum_after.status_code == 200
    assert r_sum_after.json()["trained"] is True

    r_fc = client.get("/api/ml/forecast?horizon=14")
    assert r_fc.status_code == 200, r_fc.text
    fc_data = r_fc.json()
    assert len(fc_data["forecast"]) == 14
    assert fc_data["training_period"]["start"] == "2025-01-01"
    assert fc_data["training_period"]["end"] == "2025-12-31"
    assert fc_data["evaluation_metrics"]["rmse"] > 0

    r_eval = client.get("/api/ml/forecast/evaluation")
    assert r_eval.status_code == 200
    assert r_eval.json()["evaluation"]["split_methodology"].startswith("Chronological")

    # 3. Customer Inactivity Risk (including dynamic available_segments and segment filtering)
    r_risk = client.get("/api/ml/customers/inactivity-risk?limit=25")
    assert r_risk.status_code == 200, r_risk.text
    risk_data = r_risk.json()
    assert risk_data["classification_basis"] == "rule_based_inactivity_indicator_not_verified_churn"
    assert risk_data["available_segments"] == ["Loyal", "New", "Regular"]
    assert risk_data["summary"]["total_customers"] == 250
    assert len(risk_data["customers"]) == 25

    r_risk_loyal = client.get("/api/ml/customers/inactivity-risk?segment=Loyal&limit=50")
    assert r_risk_loyal.status_code == 200
    assert len(r_risk_loyal.json()["customers"]) > 0
    assert all(c["customer_segment"] == "Loyal" for c in r_risk_loyal.json()["customers"])

    # Weekly granularity forecast check + granularity mismatch guard
    assert client.get("/api/ml/forecast?horizon=4&granularity=weekly").status_code == 404
    r_train_wk = client.post("/api/ml/forecast/train", json={"granularity": "weekly"})
    assert r_train_wk.status_code == 200, r_train_wk.text
    assert r_train_wk.json()["model"]["parameters"]["trimmed_partial_edge_weeks"] == 2
    r_fc_wk = client.get("/api/ml/forecast?horizon=4&granularity=weekly")
    assert r_fc_wk.status_code == 200
    assert len(r_fc_wk.json()["forecast"]) == 4

    # Bad threshold ordering -> 422
    assert (
        client.get(
            "/api/ml/customers/inactivity-risk?watchlist_days=90&inactivity_risk_days=30&long_inactive_days=120"
        ).status_code
        == 422
    )

    # 4. Anomaly Detection
    r_anom_before = client.get("/api/ml/anomalies")
    assert r_anom_before.status_code == 200
    assert r_anom_before.json()["trained"] is False

    r_anom_detect = client.post(
        "/api/ml/anomalies/detect",
        json={"granularity": "transaction", "contamination": 0.03, "limit": 20},
    )
    assert r_anom_detect.status_code == 200, r_anom_detect.text
    anom_data = r_anom_detect.json()
    assert anom_data["trained"] is True
    assert anom_data["total_evaluated"] == 1500
    assert anom_data["total_flagged"] > 0
    assert len(anom_data["anomalies"]) <= 20

    r_anom_get = client.get("/api/ml/anomalies?limit=10")
    assert r_anom_get.status_code == 200
    assert r_anom_get.json()["trained"] is True
    assert len(r_anom_get.json()["anomalies"]) <= 10

    # 5. Product Demand Forecast
    r_dem_train = client.post("/api/ml/demand/train")
    assert r_dem_train.status_code == 200, r_dem_train.text
    r_dem_get = client.get("/api/ml/demand/forecast?horizon_weeks=4")
    assert r_dem_get.status_code == 200, r_dem_get.text
    dem_data = r_dem_get.json()
    assert dem_data["trained"] is True
    assert len(dem_data["items"]) == 12
    assert len(dem_data["items"][0]["forecast_weeks"]) == 4

    # 6. Model Registry endpoints (4 total: 1 superseded daily + 3 active)
    r_models = client.get("/api/ml/models?active_dataset_only=true")
    assert r_models.status_code == 200
    assert r_models.json()["count"] == 4
    assert sum(1 for m in r_models.json()["items"] if m["is_active"]) == 3

    r_detail = client.get(f"/api/ml/models/{fc_model_id}")
    assert r_detail.status_code == 200
    assert r_detail.json()["model"]["model_id"] == fc_model_id
    assert r_detail.json()["model"]["status"] == "superseded"
    assert r_detail.json()["model"]["artifact_available"] is True

    assert client.get("/api/ml/models/not-a-valid-id").status_code == 404


def test_ml_handles_invalid_parameters_and_insufficient_uploaded_csv(client: TestClient) -> None:
    _activate_sample_dataset(client)
    assert client.get("/api/ml/forecast?horizon=999").status_code == 422

    # Upload sparse small CSV (valid CSV, 5 rows) and activate it -> training fails with 422 & logs failed record
    small_csv = (
        b"order_id,order_date,customer_id,product_id,product_name,revenue_inr,discount_pct,gross_profit_inr,net_profit_inr,quantity\n"
        b"O1,2025-01-01,C1,P1,ItemA,100,0,40,30,1\n"
        b"O2,2025-01-02,C2,P1,ItemA,150,5,60,45,2\n"
        b"O3,2025-01-03,C1,P2,ItemB,200,0,80,60,1\n"
    )
    r_up = client.post(
        "/api/datasets/upload",
        files={"file": ("tiny.csv", small_csv, "text/csv")},
        data={"activate": "true"},
    )
    assert r_up.status_code == 201, r_up.text

    assert client.post("/api/ml/forecast/train", json={"granularity": "daily"}).status_code == 422
    assert client.post("/api/ml/anomalies/detect").status_code == 422
    assert client.post("/api/ml/demand/train").status_code == 422

    # Verify failed training records were logged in registry with status='failed'
    r_models = client.get("/api/ml/models?active_dataset_only=true")
    assert r_models.status_code == 200
    assert all(m["status"] == "failed" and m["failure_reason"] for m in r_models.json()["items"])
