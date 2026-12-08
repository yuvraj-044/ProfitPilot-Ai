"""FastAPI router exposing Phase 6 ML & Predictive Intelligence endpoints."""

from collections.abc import Callable
from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.analytics.preparation import MissingRequiredColumnsError
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.ml.model_registry import ModelArtifactError, ModelNotFoundError
from app.ml.model_service import MLModelService
from app.ml.preprocessing import (
    DuplicateTrainingJobError,
    InsufficientDataError,
    InvalidMLRequestError,
)
from app.ml.schemas import (
    AnomalyDetectionResponse,
    AnomalyDetectRequest,
    CustomerInactivityRiskResponse,
    DemandForecastResponse,
    DemandTrainResponse,
    ForecastEvaluationResponse,
    ForecastSummaryResponse,
    ForecastTrainRequest,
    ForecastTrainResponse,
    MLStatusResponse,
    ModelDetailResponse,
    ModelListResponse,
    SalesForecastResponse,
)
from app.services.active_dataset_service import (
    ActiveDatasetFileMissingError,
    NoActiveDatasetError,
)
from app.services.csv_parser import CSVParseError

router = APIRouter(prefix="/api/ml", tags=["Machine Learning"])


def get_ml_service(settings: Settings = Depends(get_settings)) -> MLModelService:
    """Dependency returning MLModelService configured with application settings."""
    return MLModelService(settings=settings)


def _execute_ml_call(fn: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    """Translate ML domain and dataset exceptions into controlled HTTP status codes."""
    try:
        return fn()
    except (
        NoActiveDatasetError,
        ActiveDatasetFileMissingError,
        ModelNotFoundError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except DuplicateTrainingJobError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    except (
        InsufficientDataError,
        InvalidMLRequestError,
        MissingRequiredColumnsError,
        CSVParseError,
        ValueError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    except ModelArtifactError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)
        ) from exc


@router.get("/status", response_model=MLStatusResponse, summary="Get ML readiness and active model status")
def get_ml_status(
    db: Session = Depends(get_db),
    service: MLModelService = Depends(get_ml_service),
) -> dict[str, Any]:
    return _execute_ml_call(lambda: service.get_ml_status(db))


@router.get(
    "/forecast/summary",
    response_model=ForecastSummaryResponse,
    summary="Check sales forecast model availability for the active dataset",
)
def get_forecast_summary(
    db: Session = Depends(get_db),
    service: MLModelService = Depends(get_ml_service),
) -> dict[str, Any]:
    return _execute_ml_call(lambda: service.get_sales_forecast_summary(db))


@router.post(
    "/forecast/train",
    response_model=ForecastTrainResponse,
    summary="Train and chronologically evaluate a sales forecast model",
)
def train_forecast(
    payload: ForecastTrainRequest | None = None,
    db: Session = Depends(get_db),
    service: MLModelService = Depends(get_ml_service),
) -> dict[str, Any]:
    granularity: Literal["daily", "weekly"] = payload.granularity if payload else "daily"
    return _execute_ml_call(
        lambda: service.train_sales_forecast(db, granularity=granularity)
    )


@router.get(
    "/forecast",
    response_model=SalesForecastResponse,
    summary="Generate revenue predictions using the trained sales forecast model",
)
def get_forecast(
    horizon: int = Query(default=14, ge=1, le=60),
    granularity: Literal["daily", "weekly"] | None = Query(default=None),
    db: Session = Depends(get_db),
    service: MLModelService = Depends(get_ml_service),
) -> dict[str, Any]:
    return _execute_ml_call(
        lambda: service.get_sales_forecast(db, horizon=horizon, granularity=granularity)
    )


@router.get(
    "/forecast/evaluation",
    response_model=ForecastEvaluationResponse,
    summary="Inspect evaluation metrics and chronological split details for the trained forecast model",
)
def get_forecast_evaluation(
    db: Session = Depends(get_db),
    service: MLModelService = Depends(get_ml_service),
) -> dict[str, Any]:
    return _execute_ml_call(lambda: service.get_sales_forecast_evaluation(db))


@router.get(
    "/customers/inactivity-risk",
    response_model=CustomerInactivityRiskResponse,
    summary="Evaluate rule-based customer inactivity indicators informed by purchase gap distribution",
)
def get_customer_inactivity_risk(
    reference_date: date | None = Query(default=None),
    watchlist_days: float | None = Query(default=None, gt=0),
    inactivity_risk_days: float | None = Query(default=None, gt=0),
    long_inactive_days: float | None = Query(default=None, gt=0),
    segment: str | None = Query(default=None),
    risk_category: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    service: MLModelService = Depends(get_ml_service),
) -> dict[str, Any]:
    return _execute_ml_call(
        lambda: service.get_customer_inactivity_risk(
            db,
            reference_date_override=reference_date,
            watchlist_days=watchlist_days,
            inactivity_risk_days=inactivity_risk_days,
            long_inactive_days=long_inactive_days,
            segment=segment,
            risk_category=risk_category,
            search=search,
            limit=limit,
        )
    )


@router.get(
    "/anomalies",
    response_model=AnomalyDetectionResponse,
    summary="Get persisted unusual observations from the latest Isolation Forest run",
)
def get_anomalies(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    service: MLModelService = Depends(get_ml_service),
) -> dict[str, Any]:
    return _execute_ml_call(lambda: service.get_anomalies(db, limit=limit))


@router.post(
    "/anomalies/detect",
    response_model=AnomalyDetectionResponse,
    summary="Fit Isolation Forest and detect unusual business observations",
)
def detect_anomalies(
    payload: AnomalyDetectRequest | None = None,
    db: Session = Depends(get_db),
    service: MLModelService = Depends(get_ml_service),
) -> dict[str, Any]:
    cfg = payload or AnomalyDetectRequest()
    return _execute_ml_call(
        lambda: service.detect_anomalies(
            db,
            granularity=cfg.granularity,
            contamination=cfg.contamination,
            limit=cfg.limit,
        )
    )


@router.get(
    "/demand/forecast",
    response_model=DemandForecastResponse,
    summary="Get weekly SKU-level unit demand predictions from trained demand models",
)
def get_demand_forecast(
    horizon_weeks: int = Query(default=4, ge=1, le=8),
    product_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
    service: MLModelService = Depends(get_ml_service),
) -> dict[str, Any]:
    return _execute_ml_call(
        lambda: service.get_demand_forecast(
            db, horizon_weeks=horizon_weeks, product_id=product_id
        )
    )


@router.post(
    "/demand/train",
    response_model=DemandTrainResponse,
    summary="Train and evaluate weekly SKU-level demand prediction models",
)
def train_demand_forecast(
    db: Session = Depends(get_db),
    service: MLModelService = Depends(get_ml_service),
) -> dict[str, Any]:
    return _execute_ml_call(lambda: service.train_demand_forecast(db))


@router.get(
    "/models",
    response_model=ModelListResponse,
    summary="List registered ML models safely without exposing server paths",
)
def list_models(
    active_dataset_only: bool = Query(default=False),
    model_name: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    service: MLModelService = Depends(get_ml_service),
) -> dict[str, Any]:
    return _execute_ml_call(
        lambda: service.list_models(
            db,
            active_dataset_only=active_dataset_only,
            model_name=model_name,
            limit=limit,
        )
    )


@router.get(
    "/models/{model_id}",
    response_model=ModelDetailResponse,
    summary="Inspect metadata and evaluation metrics for a single trained model",
)
def get_model_detail(
    model_id: str,
    db: Session = Depends(get_db),
    service: MLModelService = Depends(get_ml_service),
) -> dict[str, Any]:
    return _execute_ml_call(lambda: service.get_model_details(db, model_id=model_id))
