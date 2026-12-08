"""Pydantic v2 schemas for Phase 6 ML & Predictive Intelligence API endpoints."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class RegisteredModelInfo(BaseModel):
    model_id: str
    model_name: str
    model_type: str
    model_version: str
    dataset_id: int
    status: str
    is_active: bool
    training_started_at: str
    training_completed_at: str | None = None
    training_period_start: str | None = None
    training_period_end: str | None = None
    training_sample_count: int
    test_sample_count: int
    features: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    parameters: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    limitations: str | None = None
    artifact_available: bool
    failure_reason: str | None = None


class MLStatusResponse(BaseModel):
    active_dataset_available: bool
    dataset_id: int | None = None
    dataset_name: str | None = None
    detail: str
    models: dict[str, RegisteredModelInfo | None] = Field(default_factory=dict)
    in_progress_jobs: list[str] = Field(default_factory=list)


class ForecastTrainRequest(BaseModel):
    granularity: Literal["daily", "weekly"] = "daily"


class ForecastTrainResponse(BaseModel):
    success: bool
    dataset_id: int
    dataset_name: str
    model: RegisteredModelInfo
    evaluation: dict[str, Any]


class ForecastSummaryResponse(BaseModel):
    trained: bool
    dataset_id: int
    dataset_name: str
    model: RegisteredModelInfo | None = None
    message: str


class ForecastHistoricalPoint(BaseModel):
    date: str
    revenue: float


class ForecastPredictionPoint(BaseModel):
    date: str
    predicted_revenue: float
    lower_bound: float
    upper_bound: float
    step: int


class ForecastTrainingPeriod(BaseModel):
    start: str
    end: str


class SalesForecastResponse(BaseModel):
    dataset_id: int
    dataset_name: str
    model_id: str
    model_name: str
    model_type: str
    model_version: str
    granularity: Literal["daily", "weekly"]
    horizon: int
    training_period: ForecastTrainingPeriod
    historical: list[ForecastHistoricalPoint] = Field(default_factory=list)
    forecast: list[ForecastPredictionPoint] = Field(default_factory=list)
    evaluation_metrics: dict[str, Any]
    baseline_comparison: dict[str, Any] | None = None
    warnings: list[str] = Field(default_factory=list)
    limitations: str
    methodology: str


class ForecastEvaluationResponse(BaseModel):
    dataset_id: int
    dataset_name: str
    model_id: str
    model: RegisteredModelInfo
    evaluation: dict[str, Any]


class CustomerRiskThresholdsInfo(BaseModel):
    source: str
    watchlist_days: float
    inactivity_risk_days: float
    long_inactive_days: float
    observed_gap_count: int
    observed_gap_percentiles: dict[str, float | None] | None = None


class CustomerRiskSummaryCounts(BaseModel):
    total_customers: int
    recently_active_count: int
    watchlist_count: int
    inactivity_risk_count: int
    long_inactive_count: int


class CustomerRiskItem(BaseModel):
    customer_id: str
    customer_segment: str | None = None
    region: str | None = None
    last_purchase_date: str
    days_since_last_purchase: int
    order_count: int
    total_revenue: float
    purchase_frequency_per_month: float | None = None
    avg_days_between_purchases: float | None = None
    risk_category: Literal[
        "Recently Active", "Watchlist", "Inactivity Risk", "Long Inactive"
    ]
    risk_score: float
    reason: str


class CustomerInactivityRiskResponse(BaseModel):
    dataset_id: int
    dataset_name: str
    reference_date: str | None = None
    classification_basis: str
    available_segments: list[str] = Field(default_factory=list)
    thresholds: CustomerRiskThresholdsInfo
    summary: CustomerRiskSummaryCounts
    excluded_missing_customer_id: int
    excluded_missing_dates: int
    warnings: list[str] = Field(default_factory=list)
    methodology: str
    customers: list[CustomerRiskItem] = Field(default_factory=list)


class AnomalyDetectRequest(BaseModel):
    granularity: Literal["transaction", "daily"] = "transaction"
    contamination: float = Field(default=0.03, gt=0.0, le=0.25)
    limit: int = Field(default=50, ge=1, le=200)


class AnomalyObservationItem(BaseModel):
    anomaly_id: str
    granularity: Literal["transaction", "daily"]
    reference: str | None = None
    date: str | None = None
    anomaly_score: float
    raw_decision_score: float
    is_anomaly: bool
    metrics: dict[str, float]
    explanation: str
    product_name: str | None = None
    category: str | None = None
    region: str | None = None
    orders: int = 1


class AnomalyDetectionResponse(BaseModel):
    trained: bool
    dataset_id: int
    dataset_name: str
    model_id: str | None = None
    model_type: str | None = None
    model_version: str | None = None
    granularity: Literal["transaction", "daily"] | None = None
    contamination: float | None = None
    total_evaluated: int = 0
    total_flagged: int = 0
    excluded_missing_feature_rows: int = 0
    anomalies: list[AnomalyObservationItem] = Field(default_factory=list)
    evaluation: dict[str, Any] | None = None
    warnings: list[str] = Field(default_factory=list)
    methodology: str


class DemandTrainResponse(BaseModel):
    success: bool
    dataset_id: int
    dataset_name: str
    model: RegisteredModelInfo
    evaluation: dict[str, Any]
    skipped_skus: list[dict[str, Any]] = Field(default_factory=list)


class DemandHistoricalWeek(BaseModel):
    week_start: str
    units: float


class DemandForecastWeek(BaseModel):
    week_start: str
    predicted_units: float
    baseline_units: float


class DemandForecastItem(BaseModel):
    product_id: str
    product_name: str
    category: str | None = None
    data_sufficiency: Literal["sufficient"]
    selected_model_type: str
    active_weeks: int
    forecast_horizon_weeks: int
    predicted_total_units: float
    baseline_total_units: float
    historical_recent_weeks: list[DemandHistoricalWeek] = Field(default_factory=list)
    forecast_weeks: list[DemandForecastWeek] = Field(default_factory=list)
    evaluation_metrics: dict[str, Any]
    baseline_metrics: dict[str, Any]
    limitations: str


class DemandForecastResponse(BaseModel):
    trained: bool
    dataset_id: int
    dataset_name: str
    model_id: str | None = None
    model_type: str | None = None
    model_version: str | None = None
    horizon_weeks: int
    items: list[DemandForecastItem] = Field(default_factory=list)
    skipped_skus: list[dict[str, Any]] = Field(default_factory=list)
    evaluation: dict[str, Any] | None = None
    warnings: list[str] = Field(default_factory=list)
    methodology: str


class ModelListResponse(BaseModel):
    count: int
    items: list[RegisteredModelInfo] = Field(default_factory=list)


class ModelDetailResponse(BaseModel):
    model: RegisteredModelInfo
