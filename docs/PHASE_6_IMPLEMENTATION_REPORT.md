# Phase 6 Implementation Report — Machine Learning & Predictive Intelligence Engine

**Phase**: 6.1 — ProfitPilot AI Machine Learning & Predictive Intelligence Engine  
**Status**: Completed & Verified

---

## 1. ML Architecture & Modules Implemented (`backend/app/ml/`)

| Module | Responsibility |
|---|---|
| [preprocessing.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/preprocessing.py) | Input preparation via `prepare_analytics_dataframe`, required column checks, minimum observation guards (`InsufficientDataError`), parameter bounds (`InvalidMLRequestError`), concurrency guard (`DuplicateTrainingJobError`). |
| [feature_engineering.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/feature_engineering.py) | Continuous daily/weekly calendar series aggregation (`build_sales_series`, `build_sku_weekly_series`), causal `.shift(1)` lag and rolling window features, and recursive next-step feature generation. |
| [forecasting.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/forecasting.py) | Chronological 80/20 holdout training comparing `RandomForestRegressor` (`n_estimators=150, max_depth=8, min_samples_leaf=3, random_state=42`) against `PreviousPeriodBaseline` and `MovingAverageBaseline`; empirical holdout residual uncertainty bounds. |
| [customer_risk.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/customer_risk.py) | Rule-based customer inactivity indicators (`Recently Active`, `Watchlist`, `Inactivity Risk`, `Long Inactive`) using observed inter-purchase gap percentiles (`p50`, `p75`, `p90`) or fallback thresholds (`30/60/90` days) relative to dataset `reference_date`. |
| [anomaly_detection.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/anomaly_detection.py) | Unsupervised `IsolationForest(n_estimators=150, random_state=42)` in a `SimpleImputer + StandardScaler` `Pipeline` over strictly numeric transaction or daily aggregate features, generating metric-deviation explanations. |
| [demand_prediction.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/demand_prediction.py) | Per-SKU weekly quantity prediction evaluating `RandomForestRegressor` vs 4-week moving average baseline chronologically, enforcing `>= 12` active weeks and `>= 20` timeline weeks. |
| [evaluation.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/evaluation.py) | Regression (`MAE`, `MSE`, `RMSE`, variance-guarded `R²`, zero-guarded `MAPE`), reusable classification metrics, descriptive unsupervised anomaly metrics, and structured evaluation reports. |
| [model_registry.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/model_registry.py) | SQLite `MLModelRecord` persistence (`ml_models` table) and server-controlled atomic `joblib` artifact storage under `settings.resolved_model_dir` without exposing filesystem paths. |
| [model_service.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/model_service.py) | Coordinates `ActiveDatasetService`, thread-safe concurrency locking, controlled training, failed-run auditing, and inference endpoints. |
| [schemas.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/schemas.py) | Pydantic v2 contracts for all 12 `/api/ml/*` endpoints. |

---

## 2. Models Trained, Features, and Holdout Methodology

1. **Sales Forecasting (`sales_forecast`)**
   - **Models Evaluated**: `PreviousPeriodBaseline` (`lag_1`), `MovingAverageBaseline` (`rolling_mean_7` daily / `rolling_mean_4` weekly), and candidate `Pipeline(SimpleImputer + RandomForestRegressor(random_state=42))`.
   - **Selection Criterion**: `RandomForestRegressor` is promoted only if holdout `RMSE` beats the best baseline; otherwise the winning baseline is persisted with `status="baseline_selected"` and an explicit notice.
   - **Features**: Daily (`day_of_week`, `day_of_month`, `month`, `week_of_year`, `lag_1`, `lag_7`, `rolling_mean_7`, `rolling_std_7`) and Weekly (`month`, `week_of_year`, `lag_1`, `lag_4`, `rolling_mean_4`, `rolling_std_4`).
2. **Customer Inactivity Risk (Rule-Based)**
   - **Method**: Deterministic recency scoring against dataset `reference_date` (`2025-12-31` on sample CSV). **No supervised churn model was trained** because no ground-truth churn label exists in the dataset.
3. **Anomaly Detection (`anomaly_detector`)**
   - **Model**: `IsolationForest(n_estimators=150, contamination=0.03, random_state=42)` after `SimpleImputer(median)` + `StandardScaler()`.
   - **Features**: Transaction (`revenue_inr`, `discount_pct`, `gross_profit_inr`, `net_profit_inr`, `quantity`) or Daily (`daily_revenue`, `order_volume`, `avg_discount_pct`, `gross_profit`, `net_profit`). Raw identifiers are never passed into the model.
4. **Product Demand Prediction (`demand_forecast`)**
   - **Models**: Per-SKU `RandomForestRegressor` vs `4-Week Moving Average Baseline` (`week_of_year`, `month`, `lag_1`, `lag_2`, `lag_4`, `rolling_mean_4`).

---

## 3. Data Leakage Prevention & Model Persistence

- Zero random train/test splitting for time-series data (`daily`/`weekly` sales and weekly SKU demand always use chronological prefix train / suffix holdout).
- Every lag and rolling metric applies `.shift(1)` prior to window aggregation; verified via unit test mutation check ensuring future target changes cannot affect past feature rows.
- Preprocessing (`SimpleImputer`, `StandardScaler`) is wrapped inside Scikit-learn `Pipeline` and fitted strictly on training slices.
- Trained bundles persist atomically to `backend/storage/models/<32-hex-uuid>.joblib` via temporary file replacement, backed by `MLModelRecord` in SQLite with automatic artifact cleanup on DB failure and no server path disclosure in API JSON.

---

## 4. API Endpoints & Frontend Integration

- **Backend Router**: [ml.py](file:///Users/yuvii/ProfitPilotAi/backend/app/api/ml.py) mounted in [main.py](file:///Users/yuvii/ProfitPilotAi/backend/app/main.py) exposing 12 routes under `/api/ml/*`.
- **Frontend**:
  - Contracts & Client: [api.ts](file:///Users/yuvii/ProfitPilotAi/frontend/types/api.ts), [api.ts](file:///Users/yuvii/ProfitPilotAi/frontend/lib/api.ts)
  - Workspace Route: `/predictions` ([page.tsx](file:///Users/yuvii/ProfitPilotAi/frontend/app/predictions/page.tsx), [PredictiveIntelligenceView.tsx](file:///Users/yuvii/ProfitPilotAi/frontend/features/predictions/PredictiveIntelligenceView.tsx)) registered in [navConfig.ts](file:///Users/yuvii/ProfitPilotAi/frontend/components/shell/navConfig.ts), with cross-links from Customer Intelligence and Inventory & Operations.

---

## 5. Dataset & Known Limitations

- The bundled sample dataset covers a single calendar year (`2025-01-01` to `2025-12-31`), limiting annual seasonality validation.
- Absent churn and fraud labels prevent supervised churn or anomaly accuracy reporting.
- SKU demand forecasts ignore `stock_on_hand_at_order` (point-in-time snapshot) and exclude sparse SKUs below sufficiency thresholds (`< 12` active weeks or `< 20` timeline weeks).
