# Phase 6.2 — Independent Machine Learning Audit & Review Report

**Reviewed Scope**: ProfitPilot AI Phase 6 Machine Learning & Predictive Intelligence Engine  
**Auditor Role**: Independent ML Engineer, Data Scientist, Model Validation Specialist & QA Engineer  

---

## 1. Overall Assessment

**PASS (with 4 targeted defects identified and resolved during audit)**

The Phase 6 ML architecture is modular, active-dataset-bound, reproducible (`random_state=42`), free of future-data leakage, and disciplined about refusing unsupported supervised claims (no invented churn classifiers, no supervised anomaly accuracy claims, and automatic baseline fallback when `RandomForestRegressor` does not beat historical moving-average/persistence baselines). Four real methodology/UI/UX issues discovered during the independent audit were fixed and verified via expanded unit/integration tests and a fresh frontend build.

---

## 2. Forecasting Audit Findings

- **Date Aggregation & Partial Week Edge Fix**:
  - Daily aggregation builds a continuous calendar index (`D`) and tracks zero-filled days (`7` zero days across `365` calendar days in the 2025 sample CSV) and duplicate-date transaction records without dropping or hiding records.
  - **Issue Found & Fixed**: Because the bundled 2025 CSV begins on a Wednesday (`2025-01-01`) and ends on a Wednesday (`2025-12-31`), raw weekly aggregation (`W-MON`) produced a 5-day leading week (`2024-12-30`) and a 3-day trailing week (`2025-12-29`), depressing trailing `lag_1` and holdout accuracy. [feature_engineering.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/feature_engineering.py) (`build_sales_series`) was updated to trim incomplete leading/trailing boundary weeks on multi-weekday data (`trimmed_partial_edge_weeks = 2`, yielding `51` full Mon–Sun weeks) and drop `revenue_inr` missing rows explicitly (`excluded_missing_revenue`).
- **Baselines vs. Candidate ML**:
  - [forecasting.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/forecasting.py) evaluates `PreviousPeriodBaseline`, `MovingAverageBaseline`, and `RandomForestRegressor` on the identical chronological `20%` holdout slice.
  - On the 2025 daily sample series, `RandomForestRegressor` did **not** outperform `Historical 7-Day Moving Average` (RMSE `7964.02`, MAE `6386.77`, MAPE omitted due to zero-revenue days), so the engine selected the baseline (`status="baseline_selected"`), reported this explicitly, and did not promote an inferior ML model.
- **Horizon & Seasonality**: Bounded horizons (`1–60` days, `1–12` weeks) and single-year seasonality warnings (`span_days < 370`) are enforced.

---

## 3. Customer Inactivity Risk Audit Findings

- **Methodology**: [customer_risk.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/customer_risk.py) computes unique `order_id` count, last purchase date, recency relative to dataset `reference_date` (`2025-12-31` on sample CSV), average purchase gaps (`mean` across distinct customer order dates), and classification tiers (`Recently Active`, `Watchlist`, `Inactivity Risk`, `Long Inactive`) using empirical purchase-gap percentiles (`p50=34.0d`, `p75=65.0d`, `p90=113.0d` across `1,240` observed gaps on sample CSV) or fallback `30/60/90` thresholds.
- **No Churn Fabrication**: Results are strictly labeled `rule_based_inactivity_indicator_not_verified_churn`. Missing `customer_id` and invalid `order_date` rows are explicitly excluded and counted.
- **Issue Found & Fixed**: [PredictiveIntelligenceView.tsx](file:///Users/yuvii/ProfitPilotAi/frontend/features/predictions/PredictiveIntelligenceView.tsx) hardcoded segment filter values (`Consumer`, `SMB`, `Enterprise`), whereas the sample CSV contains `Loyal`, `New`, and `Regular`. Added dynamic `available_segments` to `compute_customer_inactivity_risk`, [schemas.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/schemas.py), and [api.ts](file:///Users/yuvii/ProfitPilotAi/frontend/types/api.ts) and wired the UI dropdown dynamically.

---

## 4. Anomaly Detection Audit Findings

- **Model & Features**: [anomaly_detection.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/anomaly_detection.py) runs `Pipeline(SimpleImputer(median) + StandardScaler + IsolationForest(n_estimators=150, random_state=42))` over numeric-only business metrics (`transaction` or `daily` granularity) without feeding raw identifiers (`order_id`, `customer_id`).
- **Minimum Samples & Evidence**: Enforces minimum sample counts (`30` transactions / `21` days), excludes rows with missing numeric features explicitly, attaches observed metrics and feature standard-deviation explanations to each flagged observation (`45` flagged out of `1,500` rows at `contamination=0.03`), and frames anomalies strictly as unusual patterns requiring investigation rather than fraud or errors.

---

## 5. Product Demand Prediction Audit Findings

- **Aggregation & Sufficiency Guards**: [demand_prediction.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/demand_prediction.py) aggregates weekly order quantities (`quantity`) per `product_id`, excludes `stock_on_hand_at_order`, applies the same partial-edge-week trimming fix in `build_sku_weekly_series`, enforces `>= 12` active weeks and `>= 20` timeline weeks, and marks sparse SKUs `insufficient` without fabricating forecasts.
- **Chronological Evaluation**: Evaluates `RandomForestRegressor` vs 4-week moving average baseline per SKU on an 80/20 chronological split. On the sample CSV (`12` SKUs), `5` SKUs selected `RandomForestRegressor` and `7` retained the 4-week baseline (`mean_holdout_rmse_units=3.19`, `mean_holdout_mae_units=2.67`).

---

## 6. Data Leakage Findings

- **No Future Leakage Verified**:
  - Time-series splits (`forecasting.py`, `demand_prediction.py`) are strictly chronological without shuffling.
  - All lag (`lag_1`, `lag_2`, `lag_4`, `lag_7`) and rolling (`rolling_mean_*`, `rolling_std_*`) features apply `.shift(1)` prior to rolling.
  - Preprocessing (`SimpleImputer`, `StandardScaler`) is encapsulated inside Scikit-learn `Pipeline` and fitted solely on training slices.
  - Verified by `test_sales_forecast_features_no_future_leakage_and_evaluation` mutating future rows and proving earlier feature rows remain bit-for-bit identical.

---

## 7. Model Evaluation Findings

- [evaluation.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/evaluation.py) computes `MAE`, `MSE`, `RMSE`, variance-guarded `R²`, and zero-guarded `MAPE` strictly on unseen holdout targets (`y_test`), never on training rows.
- Unsupervised anomaly detection reports descriptive score percentiles and explicitly sets `supervised_accuracy_available=False`.
- Classification helpers (`confusion_matrix`, `precision`, `recall`, `f1`, `roc_auc`) remain dormant until a labelled classification target exists.

---

## 8. Model Persistence & Registry Audit Findings

- [model_registry.py](file:///Users/yuvii/ProfitPilotAi/backend/app/ml/model_registry.py) stores metadata in SQLite `ml_models` ([ml_model.py](file:///Users/yuvii/ProfitPilotAi/backend/app/models/ml_model.py)) linked via `ON DELETE CASCADE` to `datasets.id`, and writes artifacts atomically via `.joblib.tmp -> .replace()` inside `settings.resolved_model_dir`.
- API responses expose only 32-hex `model_id` and `artifact_available` boolean — server paths (`artifact_filename` / `MODEL_DIR`) are never disclosed.
- Invalid/traversal `model_id` inputs return `404` (`SAFE_MODEL_UID_RE`), and missing `.joblib` files raise controlled `ModelArtifactError` without loading untrusted external files.

---

## 9. API & Frontend Audit Findings

- **API**: All 12 `/api/ml/*` endpoints validate bounds, return `404` without an active dataset or trained model, `409` on concurrent duplicate jobs, and `422` on insufficient data or invalid filters/horizons.
- **Frontend Fixes Applied**:
  1. Added the **Baseline vs. Candidate Model Comparison** table to the Sales Forecasting tab so users directly observe `Previous-Period Baseline` vs `Moving Average Baseline` vs `RandomForestRegressor` holdout metrics and selection decisions.
  2. Fixed `refreshStatusAndModels` in [PredictiveIntelligenceView.tsx](file:///Users/yuvii/ProfitPilotAi/frontend/features/predictions/PredictiveIntelligenceView.tsx) (`selectedModel` dependency caused redundant `/api/ml/status` + `/api/ml/models` refetches when clicking `"Details"` in Model Registry) and added clean filter resets on active dataset switch.
  3. Replaced hardcoded segment options with dynamic `available_segments` from the backend and surfaced saved run granularity/contamination on Anomaly Detection.
  4. Replaced legacy `"Analytics not connected yet"` fallback text inside [ChartBase.tsx](file:///Users/yuvii/ProfitPilotAi/frontend/components/charts/ChartBase.tsx) (`ChartShell`) with `"No chart data available"`.

---

## 10. Issues Fixed Summary

| Severity | Area | Finding & Fix |
|---|---|---|
| **High** | Frontend (`Customer Inactivity Risk`) | Hardcoded `Consumer/SMB/Enterprise` segment dropdown missed sample CSV segments (`Loyal/New/Regular`) and custom CSVs; replaced with backend-derived `available_segments`. |
| **High** | ML Feature Engineering (`Weekly Series`) | Incomplete leading/trailing calendar edge weeks (`2025-01-01` Wed & `2025-12-31` Wed) distorted weekly `lag_1` & holdout metrics; added boundary partial-week trimming (`trimmed_partial_edge_weeks`) and missing-revenue exclusion. |
| **Medium** | Frontend (`Sales Forecasting`) | `baseline_comparison` payload was returned by backend but not rendered; added holdout comparison table and winner badge. |
| **Medium** | Frontend (`Model Registry` & `ChartBase`) | Removed `selectedModel` from `refreshStatusAndModels` `useCallback` dependencies to stop unnecessary reloads, cleared filters on dataset switch, labeled saved anomaly config, and updated stale `ChartShell` fallback text. |

---

## 11. Actual Test & Build Results

- **Backend Lint & Tests**:
  - `cd backend && ruff check app tests && ./venv/bin/pytest -v`: **58 passed, 0 failed**, `ruff check`: `All checks passed!`.
- **Frontend Lint, TypeScript & Build**:
  - `cd frontend && npm run lint && npx tsc --noEmit && npm run build`: **0 ESLint warnings/errors, 0 TypeScript errors, 14/14 static pages built**.

---

## 12. Remaining Limitations

- Single-year sample history (`2025-01-01` to `2025-12-31`) prevents long-term seasonal verification.
- Lack of labelled churn and anomaly ground truth limits customer risk to rule-based indicators and anomalies to unsupervised statistical outliers.
- Single-process concurrency locking (`_active_jobs`) assumes single-worker deployment; multi-worker production setups require distributed job locking.
