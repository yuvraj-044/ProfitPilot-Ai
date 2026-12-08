"""Integration tests for all 20 /api/analytics/* endpoints and sample CSV reconciliation."""

from fastapi.testclient import TestClient


def _activate_sample_dataset(client: TestClient) -> int:
    resp = client.post("/api/datasets/sample/load")
    assert resp.status_code == 200, resp.text
    dataset_id = int(resp.json()["dataset"]["id"])
    act_resp = client.post(f"/api/datasets/{dataset_id}/activate")
    assert act_resp.status_code == 200, act_resp.text
    return dataset_id


def test_analytics_requires_active_dataset(client: TestClient) -> None:
    resp = client.get("/api/analytics/overview")
    assert resp.status_code == 404


def test_sample_dataset_reconciliation_across_all_20_endpoints(client: TestClient) -> None:
    dataset_id = _activate_sample_dataset(client)

    # 1. Filters
    r_filters = client.get("/api/analytics/filters")
    assert r_filters.status_code == 200
    f_data = r_filters.json()
    assert f_data["dataset_id"] == dataset_id
    assert "None" in f_data["marketing_campaigns"]
    assert f_data["date_bounds"]["min_date"] is not None

    # 2. Overview + exact sample CSV reconciliation
    r_overview = client.get("/api/analytics/overview")
    assert r_overview.status_code == 200
    ov = r_overview.json()
    m = ov["metrics"]
    assert m["row_count"] == 1500
    assert m["total_revenue"] == 3485772.60
    assert m["total_cogs"] == 1911525.00
    assert m["gross_profit"] == 1574247.60
    assert m["shipping_costs"] == 70192.72
    assert m["operating_expenses"] == 59978.28
    assert m["net_profit"] == 1444076.60
    assert m["total_discount_amount"] == 307640.40

    # 3-9. Sales endpoints
    assert client.get("/api/analytics/sales/summary").status_code == 200
    assert client.get("/api/analytics/sales/trends?granularity=monthly").status_code == 200
    r_prod = client.get("/api/analytics/sales/products?sort_by=profit&limit=10")
    assert r_prod.status_code == 200
    assert len(r_prod.json()["items"]) == 10
    assert client.get("/api/analytics/sales/categories").status_code == 200
    r_reg = client.get("/api/analytics/sales/regions")
    assert r_reg.status_code == 200
    assert r_reg.json()["missing_city_records"] == 8
    assert client.get("/api/analytics/sales/channels").status_code == 200
    assert client.get("/api/analytics/sales/payments").status_code == 200

    # 10-13. Finance endpoints
    r_fin = client.get("/api/analytics/finance/summary")
    assert r_fin.status_code == 200
    assert r_fin.json()["kpis"]["net_profit"] == 1444076.60
    assert client.get("/api/analytics/finance/trends?granularity=quarterly").status_code == 200
    assert client.get("/api/analytics/finance/expenses").status_code == 200
    r_disc = client.get("/api/analytics/finance/discounts?threshold_pct=15")
    assert r_disc.status_code == 200
    assert r_disc.json()["total_discount_amount"] == 307640.40

    # 14-16. Customer endpoints
    assert client.get("/api/analytics/customers/summary").status_code == 200
    assert client.get("/api/analytics/customers/segments").status_code == 200
    r_top_cust = client.get("/api/analytics/customers/top?limit=10")
    assert r_top_cust.status_code == 200
    assert len(r_top_cust.json()["items"]) == 10

    # 17-18. Inventory endpoints
    assert client.get("/api/analytics/inventory/summary").status_code == 200
    assert client.get("/api/analytics/inventory/reorder-alerts").status_code == 200

    # 19. Operations endpoint
    r_ops = client.get("/api/analytics/operations/summary")
    assert r_ops.status_code == 200
    assert r_ops.json()["missing_hours_records"] == 5

    # 20. Insights endpoint
    r_ins = client.get("/api/analytics/insights")
    assert r_ins.status_code == 200
    assert r_ins.json()["count"] >= 1


def test_analytics_filtering_and_error_handling(client: TestClient) -> None:
    _activate_sample_dataset(client)

    # Filter with literal "None" marketing campaign
    r_none = client.get("/api/analytics/overview?marketing_campaign=None")
    assert r_none.status_code == 200
    assert r_none.json()["filtered_row_count"] == 684

    # Invalid filter value -> 422
    r_bad_region = client.get("/api/analytics/overview?region=NonExistentRegion")
    assert r_bad_region.status_code == 422

    # Inverted dates -> 422
    r_bad_dates = client.get(
        "/api/analytics/overview?start_date=2025-12-01&end_date=2025-01-01"
    )
    assert r_bad_dates.status_code == 422

    # Valid filter combo yielding 0 rows -> 200 with filtered_row_count == 0
    r_empty = client.get(
        "/api/analytics/overview?start_date=2010-01-01&end_date=2010-01-31"
    )
    assert r_empty.status_code == 200
    assert r_empty.json()["filtered_row_count"] == 0
    assert r_empty.json()["metrics"]["total_revenue"] == 0.0

    # Upload an arbitrary CSV missing required analytics columns, activate it, expect 422
    csv_bytes = b"col_a,col_b\nfoo,1\nbar,2\n"
    r_up = client.post(
        "/api/datasets/upload",
        files={"file": ("minimal_invalid.csv", csv_bytes, "text/csv")},
        data={"activate": "true"},
    )
    assert r_up.status_code == 201, r_up.text
    r_missing_cols = client.get("/api/analytics/overview")
    assert r_missing_cols.status_code == 422
