"""Read-only Phase 6 Machine Learning tools wrapped safely for AI agents."""

from sqlalchemy.orm import Session

from app.agents.tools.tool_schemas import ToolEvidenceItem, ToolResult
from app.analytics.filters import AnalyticsFilterParams
from app.ml.model_registry import ModelArtifactError, ModelNotFoundError
from app.ml.model_service import MLModelService
from app.services.active_dataset_service import ActiveDatasetService


def tool_get_customer_inactivity_risk(
    db: Session,
    _filters: AnalyticsFilterParams,
    *,
    limit: int = 20,
) -> ToolResult:
    service = MLModelService()
    bounded_limit = max(1, min(int(limit), 50))
    res = service.get_customer_inactivity_risk(db, limit=bounded_limit)
    ds_id = res["dataset_id"]
    src = "Phase 6 ML Engine (compute_customer_inactivity_risk)"
    s = res["summary"]
    return ToolResult(
        tool_name="get_customer_inactivity_risk",
        source=src,
        dataset_id=ds_id,
        dataset_name=res["dataset_name"],
        date_range=f"as_of_{res['reference_date']}" if res.get("reference_date") else None,
        data={
            "classification_basis": res["classification_basis"],
            "reference_date": res["reference_date"],
            "thresholds": res["thresholds"],
            "summary": s,
            "top_at_risk_customers": res["customers"][:15],
        },
        evidence_items=[
            ToolEvidenceItem("Recently Active Customers", s["recently_active_count"], "customers", ds_id, res.get("reference_date"), {}, src),
            ToolEvidenceItem("Watchlist Customers", s["watchlist_count"], "customers", ds_id, res.get("reference_date"), {}, src),
            ToolEvidenceItem("Inactivity Risk Customers", s["inactivity_risk_count"], "customers", ds_id, res.get("reference_date"), {}, src),
            ToolEvidenceItem("Long Inactive Customers", s["long_inactive_count"], "customers", ds_id, res.get("reference_date"), {}, src),
        ],
        warnings=res["warnings"],
        limitations=[res["methodology"]],
    )


def tool_get_sales_forecast(
    db: Session,
    _filters: AnalyticsFilterParams,
    *,
    horizon: int = 14,
) -> ToolResult:
    service = MLModelService()
    bounded_horizon = max(1, min(int(horizon), 30))
    src = "Phase 6 ML Engine (get_sales_forecast)"
    try:
        res = service.get_sales_forecast(db, horizon=bounded_horizon)
    except (ModelNotFoundError, ModelArtifactError) as exc:
        dataset, _ = ActiveDatasetService().load_active_dataset(db)
        return ToolResult(
            tool_name="get_sales_forecast",
            source=src,
            dataset_id=dataset.id,
            dataset_name=dataset.original_filename,
            data={"trained": False, "note": str(exc)},
            warnings=[str(exc)],
            limitations=["Sales forecast model has not been trained yet on the active dataset; ask the user to train it under Predictive Intelligence."],
        )

    ds_id = res["dataset_id"]
    total_proj = round(sum(p["predicted_revenue"] for p in res["forecast"]), 2)
    tp = f"{res['training_period']['start']} to {res['training_period']['end']}"
    return ToolResult(
        tool_name="get_sales_forecast",
        source=src,
        dataset_id=ds_id,
        dataset_name=res["dataset_name"],
        date_range=tp,
        data={
            "trained": True,
            "model_type": res["model_type"],
            "granularity": res["granularity"],
            "horizon": res["horizon"],
            "projected_total_revenue": total_proj,
            "evaluation_metrics": res["evaluation_metrics"],
            "forecast_points": res["forecast"][:14],
        },
        evidence_items=[
            ToolEvidenceItem(
                f"Projected {res['horizon']}-Step Revenue ({res['model_type']})",
                total_proj,
                "INR",
                ds_id,
                tp,
                {},
                src,
            ),
            ToolEvidenceItem(
                "Forecast Holdout RMSE",
                res["evaluation_metrics"]["rmse"],
                "INR",
                ds_id,
                tp,
                {},
                src,
            ),
        ],
        warnings=res["warnings"],
        limitations=[res["limitations"], res["methodology"]],
    )


def tool_get_anomalies(
    db: Session,
    _filters: AnalyticsFilterParams,
    *,
    limit: int = 15,
) -> ToolResult:
    service = MLModelService()
    bounded_limit = max(1, min(int(limit), 30))
    res = service.get_anomalies(db, limit=bounded_limit)
    ds_id = res["dataset_id"]
    src = "Phase 6 ML Engine (get_anomalies)"
    if not res["trained"]:
        return ToolResult(
            tool_name="get_anomalies",
            source=src,
            dataset_id=ds_id,
            dataset_name=res["dataset_name"],
            data={"trained": False, "note": "Anomaly detection has not been run yet on the active dataset."},
            warnings=res["warnings"],
            limitations=[res["methodology"]],
        )
    return ToolResult(
        tool_name="get_anomalies",
        source=src,
        dataset_id=ds_id,
        dataset_name=res["dataset_name"],
        data={
            "trained": True,
            "granularity": res["granularity"],
            "total_evaluated": res["total_evaluated"],
            "total_flagged": res["total_flagged"],
            "top_anomalies": res["anomalies"][:10],
        },
        evidence_items=[
            ToolEvidenceItem("Flagged Unusual Observations", res["total_flagged"], "records", ds_id, None, {}, src),
        ],
        warnings=res["warnings"],
        limitations=[res["methodology"]],
    )


def tool_get_demand_forecast(
    db: Session,
    _filters: AnalyticsFilterParams,
    *,
    horizon_weeks: int = 4,
) -> ToolResult:
    service = MLModelService()
    bounded_weeks = max(1, min(int(horizon_weeks), 8))
    res = service.get_demand_forecast(db, horizon_weeks=bounded_weeks)
    ds_id = res["dataset_id"]
    src = "Phase 6 ML Engine (get_demand_forecast)"
    if not res["trained"]:
        return ToolResult(
            tool_name="get_demand_forecast",
            source=src,
            dataset_id=ds_id,
            dataset_name=res["dataset_name"],
            data={"trained": False, "note": "Product demand model has not been trained yet on the active dataset."},
            warnings=res["warnings"],
            limitations=[res["methodology"]],
        )
    return ToolResult(
        tool_name="get_demand_forecast",
        source=src,
        dataset_id=ds_id,
        dataset_name=res["dataset_name"],
        data={
            "trained": True,
            "horizon_weeks": res["horizon_weeks"],
            "eligible_sku_count": len(res["items"]),
            "skipped_sku_count": len(res["skipped_skus"]),
            "top_demand_skus": [
                {
                    "product_id": it["product_id"],
                    "product_name": it["product_name"],
                    "predicted_total_units": it["predicted_total_units"],
                    "baseline_total_units": it["baseline_total_units"],
                    "selected_model_type": it["selected_model_type"],
                }
                for it in res["items"][:12]
            ],
        },
        evidence_items=[
            ToolEvidenceItem("Demand Forecast Eligible SKUs", len(res["items"]), "SKUs", ds_id, None, {}, src),
        ],
        warnings=res["warnings"],
        limitations=[res["methodology"]],
    )
