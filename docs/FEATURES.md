# Features Catalog

## Overview

This document catalogs all features for ProfitPilot AI, clearly separating **MVP (Must Have)** from **Future Enhancements (Nice to Have / Later)**. Each feature includes acceptance criteria and implementation notes.

---

## Feature Classification Legend

| Tag | Meaning |
|-----|---------|
| **MVP** | Required for initial release; blocks launch if missing |
| **P1** | High priority; next release after MVP |
| **P2** | Medium priority; roadmap items |
| **P3** | Low priority; future consideration |
| **ICE** | Icebox; not planned but captured for reference |

---

## 1. Data Ingestion & Management

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F-DI-01 | CSV/Excel Upload | MVP | Drag-and-drop or file picker; up to 50MB; progress indicator |
| F-DI-02 | Schema Auto-Detection | MVP | Infer delimiter, encoding, headers, types; confidence scores |
| F-DI-03 | Column Mapping UI | MVP | Visual mapping: source column → canonical field; required/optional flags |
| F-DI-04 | Data Quality Report | MVP | Row-level errors: missing required, type mismatch, duplicates, outliers |
| F-DI-05 | Demo Dataset Loader | MVP | One-click load of synthetic but realistic business dataset |
| F-DI-06 | Incremental Upload (Append) | P1 | Add new rows to existing dataset; detect duplicates by key |
| F-DI-07 | Incremental Upload (Replace) | P1 | Full refresh of dataset type; preserve action history |
| F-DI-08 | Data Lineage Tracking | P2 | Track which uploaded file produced which calculations |
| F-DI-09 | Scheduled Auto-Refresh | P2 | SFTP/API connectors for automated daily/weekly ingestion |
| F-DI-10 | Data Export | P1 | Export normalized canonical tables as CSV/Parquet |

---

## 2. Business Performance Analytics

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F-BP-01 | Executive KPI Dashboard | MVP | Revenue, Gross Profit, Gross Margin %, Net Profit, Net Margin %, Growth % |
| F-BP-02 | Period Comparison | MVP | WoW, MoM, YoY with variance and sparklines |
| F-BP-03 | Revenue Breakdowns | MVP | By channel, product, customer segment, rep, geography (treemap + table) |
| F-BP-04 | Profitability Waterfall | MVP | Interactive waterfall: Revenue → COGS → Gross Profit → OpEx → Net Profit |
| F-BP-05 | Top/Bottom N Analysis | MVP | Configurable N; toggle revenue/profit/units; drill to detail |
| F-BP-06 | Trend Visualization | MVP | Line/area charts; daily/weekly/monthly; multi-series overlay |
| F-BP-07 | Target vs. Actual | P1 | Set targets per KPI; variance highlighting; trajectory projection |
| F-BP-08 | Custom KPI Builder | P2 | Formula editor (SQL-like) for user-defined metrics |
| F-BP-09 | Dashboard Export (PDF) | P1 | Scheduled or on-demand executive summary |
| F-BP-10 | Embedded Dashboard Links | P2 | Shareable read-only views with token auth |

---

## 3. Revenue Leakage Detection

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F-RL-01 | Discount Abuse Detection | MVP | Flag transactions > threshold; aggregate by rep/customer/product |
| F-RL-02 | Margin Erosion Alerts | MVP | Products where margin < historical - 5pp; trend visualization |
| F-RL-03 | Price Variance Analysis | MVP | Same SKU, different prices; cluster by customer tier |
| F-RL-04 | Revenue Concentration Risk | MVP | Top N customers = >X% revenue; Herfindahl index |
| F-RL-05 | Leakage Quantification | MVP | Estimated annual $ impact per leak type |
| F-RL-06 | Leak Prioritization Matrix | MVP | Impact × Ease × Confidence → ranked action list |
| F-RL-07 | Automated Remediation Actions | MVP | One-click create Action: "Review discount policy for Rep X" |
| F-RL-08 | Unbilled Revenue Detection | P1 | Cross-ref shipment vs. invoice data (requires both datasets) |
| F-RL-09 | Contract Compliance Checking | P2 | Pricing vs. agreed contract terms (requires contract data) |
| F-RL-10 | Leakage Trend Tracking | P1 | Is leakage improving/worsening over time? |

---

## 4. Customer Intelligence

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F-CI-01 | RFM Segmentation | MVP | 8 segments (Champions, Loyal, Potential, etc.); segment migration |
| F-CI-02 | LTV Calculation | MVP | Historical gross profit × expected retention; per segment & cohort |
| F-CI-03 | CAC by Channel/Cohort | MVP | Marketing spend / new customers; payback period |
| F-CI-04 | LTV:CAC Ratio | MVP | Benchmark: >3x healthy; <1x critical |
| F-CI-05 | Cohort Retention Heatmap | MVP | Monthly cohorts; percentage retained each month |
| F-CI-06 | Churn Risk Scoring | MVP | 0-100 score; features: recency, frequency slope, support, NPS |
| F-CI-07 | At-Risk High-Value List | MVP | Filter: LTV > P75 AND churn risk > 70 |
| F-CI-08 | Next-Best-Action Engine | P1 | Per segment: upsell, cross-sell, win-back, nurture |
| F-CI-09 | Customer 360 Profile | P1 | Drill-down: timeline, transactions, interactions, health score |
| F-CI-10 | NPS/CSAT Integration | P2 | Survey data import; correlate with behavioral churn signals |

---

## 5. Inventory Intelligence

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F-II-01 | Turnover Analysis | MVP | Inventory turns by SKU/category; benchmark vs. industry |
| F-II-02 | Days on Hand (DOH) | MVP | Current stock / daily velocity; trend with alerts |
| F-II-03 | Dead Stock Identification | MVP | No movement > 90 days; carrying cost calculation |
| F-II-04 | Slow Mover Detection | MVP | Turns < 2/year; recommend markdown/bundle/discontinue |
| F-II-05 | Stockout Risk Alerts | MVP | Projected stockout date; safety stock recommendation |
| F-II-06 | Overstock Detection | MVP | DOH > 180; aging buckets; liquidation value estimate |
| F-II-07 | ABC Analysis (Pareto) | MVP | A: 80% revenue, B: 15%, C: 5%; separate by profit |
| F-II-08 | GMROI by Product | MVP | Gross Margin $ / Average Inventory Cost; rank & filter |
| F-II-09 | Reorder Point Optimization | P1 | Demand distribution + lead time variability → safety stock |
| F-II-10 | Carrying Cost Calculator | P1 | Capital (WACC) + storage + handling + obsolescence + insurance |
| F-II-11 | Supplier Performance | P2 | On-time %, quality defects, lead time variance |
| F-II-12 | Inventory Simulation | P2 | What-if: demand surge, supplier delay, new product launch |

---

## 6. Workforce Intelligence

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F-WI-01 | Labor Cost % Revenue | MVP | By department, role, location; trend |
| F-WI-02 | Revenue per Employee | MVP | Total and by role; benchmark |
| F-WI-03 | Overtime Analysis | MVP | Hours, cost, % of total; by person/dept; trend |
| F-WI-04 | Productivity Metrics | P1 | Output/hour by role; requires defined output measures |
| F-WI-05 | Schedule vs. Demand Heatmap | P1 | Hourly/daily staffing vs. transaction volume |
| F-WI-06 | Turnover Cost Calculator | P1 | Recruitment + training + lost productivity + ramp time |
| F-WI-07 | Span of Control | P2 | Reports per manager; org chart visualization |
| F-WI-08 | Skills Gap Analysis | P2 | Role requirements vs. employee skills matrix |

---

## 7. Sales Forecasting

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F-SF-01 | Time-Series Forecast | MVP | Prophet/ETS; daily/weekly/monthly; 12-month horizon |
| F-SF-02 | Prediction Intervals | MVP | 80% and 95% bands; fan chart visualization |
| F-SF-03 | Decomposition View | MVP | Trend, yearly seasonality, weekly seasonality, holidays |
| F-SF-04 | Segmented Forecasts | P1 | By product, channel, customer tier, rep |
| F-SF-05 | Pipeline-Enhanced Forecast | P1 | Weighted pipeline as exogenous regressor |
| F-SF-06 | Backtesting & Accuracy | MVP | Walk-forward validation; MAPE, MAE, bias; show on chart |
| F-SF-07 | Scenario Forecasts | MVP | Best/Base/Worst with adjustable parameters |
| F-SF-08 | Target Gap Analysis | MVP | Required run-rate to hit target; probability of success |
| F-SF-09 | Forecast Model Comparison | P2 | Prophet vs. ARIMA vs. ETS vs. ML ensemble |
| F-SF-10 | Forecast Explainability | P1 | SHAP values for key drivers |

---

## 8. Customer Churn Analysis

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F-CC-01 | Churn Definition Config | MVP | No purchase in X days (default 90); logo vs. revenue churn |
| F-CC-02 | Churn Rate Dashboard | MVP | Monthly churn rate; rolling 3/6/12 month |
| F-CC-03 | Churn Driver Analysis | MVP | Correlation: frequency drop, ticket volume, NPS, price changes |
| F-CC-04 | Predictive Churn Model | MVP | Gradient boosting; probability per customer (30/60/90 day) |
| F-CC-05 | Churn Revenue at Risk | MVP | Sum LTV for customers with risk > 70% |
| F-CC-06 | Win-Back Recommendations | P1 | Per risk tier: discount, outreach, product upgrade, contract |
| F-CC-07 | Churn Cohort Stories | P1 | Why cohorts leave: "Price increase Q2" → visual narrative |
| F-CC-08 | Churn Prevention Actions | P1 | Auto-create Actions for high-risk accounts |

---

## 9. AI-Powered Recommendations (Agent System)

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F-AR-01 | Central Orchestrator | MVP | Routes queries; maintains context; synthesizes multi-agent responses |
| F-AR-02 | Revenue Intelligence Agent | MVP | Tools: query_kpis, detect_leaks, analyze_pricing, forecast_revenue |
| F-AR-03 | Customer Intelligence Agent | MVP | Tools: segment_customers, calculate_ltv, score_churn, recommend_actions |
| F-AR-04 | Inventory Intelligence Agent | MVP | Tools: analyze_turnover, identify_dead_stock, optimize_reorder, calculate_gmroi |
| F-AR-05 | Forecasting Agent | MVP | Tools: generate_forecast, backtest_model, decompose_trend, scenario_forecast |
| F-AR-06 | Workforce Intelligence Agent | MVP | Tools: analyze_labor_cost, calculate_productivity, optimize_schedule, turnover_cost |
| F-AR-07 | Business Strategy Agent | MVP | Tools: simulate_growth, compare_scenarios, prioritize_initiatives, benchmark |
| F-AR-08 | Structured Output Schema | MVP | JSON: finding, evidence[], confidence, recommended_actions[], citations[] |
| F-AR-09 | Conversation Memory | MVP | Session context (last 10 turns); workspace data summary injected |
| F-AR-10 | Calculation Traceability | MVP | "Show calculation" → Python code + input values + intermediate steps |
| F-AR-11 | Streaming Responses | P1 | Token-by-token for perceived speed |
| F-AR-12 | Multi-Agent Synthesis | P1 | Complex queries → parallel agent execution → synthesized answer |

---

## 10. Business Action Centre

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F-AC-01 | Insight-to-Action Conversion | MVP | One-click from any recommendation → pre-filled Action form |
| F-AC-02 | Action CRUD | MVP | Create, read, update, delete; rich text description |
| F-AC-03 | Status Workflow | MVP | Proposed → Approved → In Progress → Complete → Verified |
| F-AC-04 | Assignment & Due Dates | MVP | Owner (free text in MVP); due date; priority (P0-P3) |
| F-AC-05 | Success Metric Definition | MVP | KPI target + measurement date; auto-calculate achievement |
| F-AC-06 | Action Dashboard | MVP | My Actions, All Actions, Overdue, By Status, By Priority |
| F-AC-07 | Progress Tracking | P1 | % complete slider; blockers (text); activity log |
| F-AC-08 | Impact Measurement | P1 | Pre/post KPI comparison; attribution to Action |
| F-AC-09 | Action Dependencies | P2 | Blocked by / blocks relationships; critical path |
| F-AC-10 | Recurring Actions | P2 | Template-based; auto-create monthly/quarterly |
| F-AC-11 | Action Export | P1 | CSV/Excel register for leadership review |

---

## 11. Growth Simulator

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F-GS-01 | Scenario Types | MVP | Revenue Growth, Margin Improvement, Cost Reduction, Custom |
| F-GS-02 | Parameter Sliders | MVP | Price %, Volume %, Discount %, Churn %, CAC %, OpEx % |
| F-GS-03 | Real-Time Recalculation | MVP | Debounced (<500ms); all KPIs update instantly |
| F-GS-04 | Side-by-Side Comparison | MVP | Baseline + up to 3 scenarios; synchronized charts |
| F-GS-05 | KPI Impact Breakdown | MVP | Waterfall: which lever drives what % of change |
| F-GS-06 | Sensitivity Analysis | P1 | Tornado chart: rank parameters by output variance |
| F-GS-07 | Monte Carlo Simulation | P1 | 1,000 runs; probability distributions for key outputs |
| F-GS-08 | Scenario Save/Load | MVP | Named scenarios; shareable via URL params |
| F-GS-09 | Scenario Export | P1 | PDF report: assumptions, results, charts, recommendations |
| F-GS-10 | Break-Even Analysis | P1 | Units/revenue needed to cover fixed costs at new price |

---

## 12. AI Copilot (Chat Interface)

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F-CH-01 | Natural Language Query | MVP | "Why did margin drop last month?" → routed to Revenue Agent |
| F-CH-02 | Context Awareness | MVP | Knows current dashboard, filters, date range, recent questions |
| F-CH-03 | Suggested Prompts | MVP | Contextual chips: "Analyze Q3 margin", "Show churn risks" |
| F-CH-04 | Inline Citations | MVP | [¹] links to source table/calculation; hover for preview |
| F-CH-05 | Calculation Transparency | MVP | "Show me the math" → renders Python logic + values |
| F-CH-06 | Multi-Turn Conversation | MVP | Follow-ups: "What about by channel?" "Only for enterprise" |
| F-CH-07 | Conversation Export | P1 | Markdown/PDF with citations preserved |
| F-CH-08 | Voice Input | P2 | Speech-to-text for hands-free query |
| F-CH-09 | Proactive Alerts | P2 | "Margin erosion detected in Product X" → toast notification |

---

## 13. Platform & Infrastructure

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F-PL-01 | No-Auth Workspace | MVP | Single workspace; localStorage for session; no user management |
| F-PL-02 | Responsive Layout | MVP | Desktop (primary), tablet, mobile (core dashboards) |
| F-PL-03 | Dark/Light Mode | P1 | System preference + manual toggle; persists |
| F-PL-04 | Keyboard Shortcuts | P1 | Command palette (⌘K); navigation; action creation |
| F-PL-05 | Offline Indicator | P2 | Detect connectivity; queue actions for sync |
| F-PL-06 | Error Boundary & Recovery | MVP | Graceful error UI; "Retry" / "Report Issue" |
| F-PL-07 | Telemetry (Anonymous) | P1 | Feature usage, performance, errors; opt-out |
| F-PL-08 | Internationalization (i18n) | P3 | Framework ready; English only at launch |

---

## 14. Security & Compliance

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F-SEC-01 | Env-Only API Keys | MVP | Groq key in backend .env only; never in frontend build |
| F-SEC-02 | File Upload Validation | MVP | MIME, extension, size, content-type verification |
| F-SEC-03 | Agent Tool Allowlist | MVP | Per-agent permitted tools; server-side enforcement |
| F-SEC-04 | Human Confirmation Gate | MVP | Consequential actions (delete, execute) require explicit confirm |
| F-SEC-05 | Audit Log | P1 | Who did what when; immutable append-only |
| F-SEC-06 | Data Encryption at Rest | P2 | SQLite encryption (SQLCipher) or PostgreSQL TDE |
| F-SEC-07 | Rate Limiting | P1 | Per-IP and per-session API limits |
| F-SEC-08 | CORS & CSP Headers | MVP | Strict policies; nonce-based CSP for inline scripts |

---

## Summary: MVP Feature Count

| Category | MVP Features | P1 Features | P2+ Features |
|----------|--------------|-------------|--------------|
| Data Ingestion | 5 | 3 | 2 |
| Business Performance | 6 | 2 | 2 |
| Revenue Leakage | 7 | 2 | 1 |
| Customer Intelligence | 7 | 2 | 1 |
| Inventory Intelligence | 8 | 2 | 2 |
| Workforce Intelligence | 3 | 3 | 2 |
| Sales Forecasting | 5 | 3 | 2 |
| Churn Analysis | 5 | 3 | 0 |
| AI Agents | 10 | 2 | 0 |
| Action Centre | 6 | 4 | 1 |
| Growth Simulator | 5 | 4 | 1 |
| AI Copilot | 6 | 2 | 1 |
| Platform | 2 | 3 | 3 |
| Security | 5 | 2 | 1 |
| **TOTAL** | **80** | **37** | **19** |

---

## Notes

1. **Calculation Accuracy**: All MVP features involving calculations (KPIs, forecasts, LTV, etc.) must have automated regression tests against known-good spreadsheet outputs.
2. **Agent Tool Design**: Each agent's tools are pure Python functions — no LLM computation. Tools return typed data; LLM formats explanations.
3. **No Auth Implications**: Single workspace means all data visible to anyone with URL. Not suitable for sensitive multi-user environments.
4. **Groq Dependency**: All AI features require Groq API availability. Degraded mode shows cached insights with "AI unavailable" banner.


---

## Phase 5 Implemented Analytics Capabilities

- **Executive Overview (`/`)**: Deterministic Revenue, COGS, Gross Profit, Net Profit, Shipping, Operating Expenses, margins, AOV, ASP, period-over-period comparisons, time-series trends, category/region breakdowns, top products, and rule-based deterministic insights.
- **Sales Analytics (`/sales`)**: Multi-granularity trends (`daily`, `weekly`, `monthly`, `quarterly`), product rankings (`revenue`, `profit`, `units_sold`), category mix, regional & city breakdown (exposing `missing_city_records`), sales channels, and payment methods.
- **Profit & Finance (`/finance`)**: P&L waterfall KPIs, revenue vs. cost trajectories, COGS/Shipping/OpEx component structure, category margins, and configurable discount threshold tier comparisons (`threshold_pct`).
- **Customer Intelligence (`/customers`)**: Unique vs. repeat customers (`nunique(order_id) > 1`), segment mix, and top revenue customer accounts with recency measured against dataset `reference_date`.
- **Inventory & Operations (`/inventory`)**: Illustrative latest-snapshot inventory status (`out_of_stock_snapshot`, `at_or_below_reorder`, `near_reorder_buffer`, `healthy_snapshot`), reorder watchlist, and per-employee order handling summaries (excluding missing hours from totals).
- **Shared Cross-Page Filtering**: Unified 10-dimension filtering (`start_date`, `end_date`, `region`, `city`, `category`, `product`, `sales_channel`, `customer_segment`, `payment_method`, `marketing_campaign`, preserving `"None"`).


---

## Phase 6 Implemented Predictive Intelligence Features

- **Sales Forecasting (`/predictions` — Sales Forecasting tab)**: Daily and weekly revenue forecasting using strictly chronological train/test evaluation, automatic baseline comparison (`RandomForestRegressor` vs Moving Average / Persistence), empirical holdout uncertainty bounds, and explicit single-year seasonality warnings.
- **Customer Inactivity Risk (`/predictions` — Customer Inactivity Risk tab)**: Transparent rule-based inactivity categorization (`Recently Active`, `Watchlist`, `Inactivity Risk`, `Long Inactive`) using empirical purchase-gap percentiles (`p50`/`p75`/`p90`), configurable thresholds, risk score breakdown, search/filtering, and explicit disclosure that results are inactivity indicators rather than supervised churn predictions.
- **Anomaly Detection (`/predictions` — Anomaly Detection tab)**: Unsupervised Isolation Forest detection at transaction or daily aggregate level with contamination controls, score ranking, observed metric snapshots, and human-readable investigation notes.
- **Product Demand Prediction (`/predictions` — Product Demand tab)**: Per-SKU weekly quantity forecasting using order history (ignoring `stock_on_hand_at_order`), skipping sparse SKUs with clear sufficiency explanations.
- **Model Registry & Evaluation (`/predictions` — Model Registry tab)**: Auditable model registry showing model name, algorithm, version, status (`ready`, `baseline_selected`, `failed`, `superseded`), dataset ID, train/test sample counts, feature lists, evaluation metrics, and limitations.
