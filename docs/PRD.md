# Product Requirements Document (PRD)

## 1. Introduction

### 1.1 Purpose
This document defines the functional and non-functional requirements for ProfitPilot AI MVP — an AI-powered business growth and decision intelligence platform that converts raw operational data into actionable business intelligence.

### 1.2 Scope
MVP delivers a single-workspace, no-authentication web application where users upload CSV/Excel files and immediately receive calculated insights, AI-powered recommendations, and a growth simulator.

### 1.3 Definitions

| Term | Definition |
|------|------------|
| **Workspace** | Single logical data environment containing uploaded datasets, calculations, and actions |
| **Dataset** | Uploaded CSV/Excel file mapped to a canonical schema (sales, customers, inventory, workforce, finance) |
| **KPI** | Key Performance Indicator calculated deterministically by Python backend |
| **Agent** | Specialized AI module with defined tools, prompts, and output schemas |
| **Action** | Discrete, trackable improvement initiative with owner, due date, and success metric |
| **Scenario** | Parameterized what-if model in the Growth Simulator |

---

## 2. Functional Requirements

### 2.1 Data Ingestion

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-DI-01 | Accept CSV (.csv) and Excel (.xlsx, .xls) file uploads up to 50MB | P0 |
| FR-DI-02 | Auto-detect delimiter, encoding, header row, and data types | P0 |
| FR-DI-03 | Map uploaded columns to canonical schemas (Sales, Customers, Inventory, Workforce, Finance) | P0 |
| FR-DI-04 | Allow manual column mapping review and override | P0 |
| FR-DI-05 | Validate data quality: missing values, duplicates, type mismatches, out-of-range | P0 |
| FR-DI-06 | Provide data quality report with row-level error details | P1 |
| FR-DI-07 | Support demo dataset loading for immediate evaluation | P0 |
| FR-DI-08 | Store raw uploaded data + parsed/normalized version in database | P0 |
| FR-DI-09 | Support incremental uploads (append/replace) per dataset type | P1 |

#### Canonical Schemas

**Sales Schema**
```json
{
  "date": "date",
  "transaction_id": "string",
  "customer_id": "string",
  "product_id": "string",
  "quantity": "integer",
  "unit_price": "decimal",
  "discount_pct": "decimal",
  "channel": "string",
  "sales_rep_id": "string"
}
```

**Customers Schema**
```json
{
  "customer_id": "string",
  "name": "string",
  "email": "string",
  "phone": "string",
  "company": "string",
  "industry": "string",
  "segment": "string",
  "acquired_date": "date",
  "status": "enum(active,churned,prospect)"
}
```

**Inventory Schema**
```json
{
  "product_id": "string",
  "sku": "string",
  "name": "string",
  "category": "string",
  "unit_cost": "decimal",
  "unit_price": "decimal",
  "current_stock": "integer",
  "reorder_point": "integer",
  "lead_time_days": "integer",
  "supplier_id": "string"
}
```

**Workforce Schema**
```json
{
  "employee_id": "string",
  "name": "string",
  "role": "string",
  "department": "string",
  "hire_date": "date",
  "hourly_rate": "decimal",
  "hours_worked": "decimal",
  "date": "date",
  "tasks_completed": "integer"
}
```

**Finance Schema**
```json
{
  "date": "date",
  "account": "string",
  "category": "string",
  "subcategory": "string",
  "amount": "decimal",
  "type": "enum(revenue,expense)",
  "description": "string"
}
```

---

### 2.2 Business Performance Analytics

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-BP-01 | Calculate and display: Total Revenue, Gross Profit, Gross Margin %, Net Profit, Net Margin % | P0 |
| FR-BP-02 | Calculate period-over-period growth (WoW, MoM, YoY) for all KPIs | P0 |
| FR-BP-03 | Revenue by: channel, product, customer segment, sales rep, geography | P0 |
| FR-BP-04 | Profitability waterfall: Revenue → COGS → Gross Profit → OpEx → Net Profit | P0 |
| FR-BP-05 | Top/Bottom N analysis for products, customers, reps, channels | P0 |
| FR-BP-06 | Trend charts with configurable granularity (daily, weekly, monthly) | P0 |
| FR-BP-07 | Variance analysis: Actual vs. Prior Period vs. Target | P1 |
| FR-BP-08 | Export KPI dashboard as PDF/CSV | P1 |

---

### 2.3 Revenue Leakage Detection

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-RL-01 | Detect excessive discounting: transactions above configurable threshold (default 20%) | P0 |
| FR-RL-02 | Identify margin erosion: products where current margin < historical average - 5pp | P0 |
| FR-RL-03 | Find pricing gaps: same product sold at different prices to similar customers | P0 |
| FR-RL-04 | Detect unbilled/underbilled items: quantity shipped vs. quantity invoiced | P1 |
| FR-RL-05 | Identify revenue concentration risk: top N customers = > X% of revenue | P0 |
| FR-RL-06 | Calculate estimated annual leakage value per detection | P0 |
| FR-RL-07 | Prioritize leaks by: financial impact, ease of fix, confidence score | P0 |
| FR-RL-08 | Generate specific remediation actions for each leak type | P0 |

---

### 2.4 Customer Intelligence

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-CI-01 | RFM segmentation (Recency, Frequency, Monetary) with 8 standard segments | P0 |
| FR-CI-02 | Calculate Customer Lifetime Value (LTV) using historical gross profit | P0 |
| FR-CI-03 | Calculate Customer Acquisition Cost (CAC) by channel/cohort | P0 |
| FR-CI-04 | LTV:CAC ratio with payback period | P0 |
| FR-CI-05 | Cohort retention curves (monthly cohorts) | P0 |
| FR-CI-06 | Churn risk scoring (0-100) using: recency, frequency decline, support tickets, NPS | P0 |
| FR-CI-07 | Identify at-risk high-value customers (high LTV + high churn risk) | P0 |
| FR-CI-08 | Next-best-action recommendations per customer segment | P1 |
| FR-CI-09 | Customer health dashboard with drill-down to transaction history | P1 |

---

### 2.5 Inventory Intelligence

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-II-01 | Calculate inventory turnover ratio by product/category | P0 |
| FR-II-02 | Days of Inventory On Hand (DOH) with trend | P0 |
| FR-II-03 | Identify dead stock: no movement > 90 days (configurable) | P0 |
| FR-II-04 | Identify slow movers: turnover < 2x/year (configurable) | P0 |
| FR-II-05 | Stockout risk: current stock / daily velocity < lead time | P0 |
| FR-II-06 | Overstock detection: DOH > 180 days (configurable) | P0 |
| FR-II-07 | Calculate carrying cost: capital + storage + obsolescence + insurance | P1 |
| FR-II-08 | Reorder point optimization using demand variability (safety stock) | P1 |
| FR-II-09 | ABC analysis (Pareto) by revenue and by profit | P0 |
| FR-II-10 | Gross Margin Return on Investment (GMROI) by product | P0 |

---

### 2.6 Workforce Intelligence

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-WI-01 | Labor cost as % of revenue by department/role | P0 |
| FR-WI-02 | Revenue per employee (total and by role) | P0 |
| FR-WI-03 | Overtime analysis: hours, cost, trends | P0 |
| FR-WI-04 | Productivity: output per hour by role/department | P1 |
| FR-WI-05 | Schedule optimization: demand vs. staffing heatmaps | P1 |
| FR-WI-06 | Turnover rate and cost (recruitment, training, lost productivity) | P1 |
| FR-WI-07 | Span of control analysis (reports per manager) | P2 |
| FR-WI-08 | Skills gap identification vs. role requirements | P2 |

---

### 2.7 Sales Forecasting

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-SF-01 | Time-series forecast (Prophet/ETS) for revenue at daily/weekly/monthly grain | P0 |
| FR-SF-02 | Forecast with 80% and 95% prediction intervals | P0 |
| FR-SF-03 | Decompose forecast: trend, seasonality, holidays | P0 |
| FR-SF-04 | Forecast by segment: product, channel, customer tier, rep | P1 |
| FR-SF-05 | Incorporate pipeline/quota data as exogenous variable | P1 |
| FR-SF-06 | Backtesting: show historical forecast accuracy (MAPE, MAE) | P0 |
| FR-SF-07 | Scenario forecasts: best case / base case / worst case | P0 |
| FR-SF-08 | Forecast vs. target gap analysis with required run-rate | P0 |

---

### 2.8 Customer Churn Analysis

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-CC-01 | Define churn: no purchase in X days (configurable, default 90) | P0 |
| FR-CC-02 | Calculate churn rate: logo churn and revenue churn | P0 |
| FR-CC-03 | Churn drivers: correlated factors (frequency drop, ticket volume, NPS) | P0 |
| FR-CC-04 | Predictive churn model: probability per customer (next 30/60/90 days) | P0 |
| FR-CC-05 | Churn revenue at risk: sum of LTV for high-risk customers | P0 |
| FR-CC-06 | Win-back campaign recommendations per risk tier | P1 |
| FR-CC-07 | Churn cohort analysis: why and when customers leave | P1 |

---

### 2.9 AI-Powered Recommendations

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-AR-01 | Central orchestrator routes questions to appropriate specialist agent | P0 |
| FR-AR-02 | Agents return structured JSON: finding, evidence, confidence, recommended_actions[] | P0 |
| FR-AR-03 | Recommendations ranked by: estimated_impact_usd, effort_level, confidence, time_to_value | P0 |
| FR-AR-04 | Each recommendation links to source analysis (drill-through) | P0 |
| FR-AR-05 | Conversation history maintained per session with context window management | P0 |
| FR-AR-06 | Agent tool calls validated server-side before execution | P0 |
| FR-AR-07 | Streaming responses for progressive disclosure | P1 |
| FR-AR-08 | "Explain this calculation" button on any KPI/recommendation | P0 |

---

### 2.10 Business Action Centre

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-AC-01 | Convert any recommendation → Action with one click | P0 |
| FR-AC-02 | Action fields: title, description, owner, due_date, success_metric, priority, status | P0 |
| FR-AC-03 | Status workflow: Proposed → Approved → In Progress → Complete → Verified | P0 |
| FR-AC-04 | Link Actions to source Insight/Recommendation for traceability | P0 |
| FR-AC-05 | Dashboard: My Actions, Team Actions, Overdue, By Priority, By Status | P0 |
| FR-AC-06 | Progress tracking: % complete, blockers, notes, attachments | P1 |
| FR-AC-07 | Impact measurement: post-completion KPI comparison (pre vs. post) | P1 |
| FR-AC-08 | Export action register to CSV/Excel | P1 |

---

### 2.11 Growth Simulator

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-GS-01 | Scenario types: Revenue Growth, Margin Improvement, Cost Reduction, Custom | P0 |
| FR-GS-02 | Parameter sliders: price change %, volume change %, discount reduction %, churn reduction %, CAC improvement % | P0 |
| FR-GS-03 | Real-time recalculation of: Revenue, Gross Profit, Net Profit, Cash Flow, Runway | P0 |
| FR-GS-04 | Side-by-side scenario comparison (baseline vs. 3 scenarios) | P0 |
| FR-GS-05 | Sensitivity analysis: tornado chart showing key drivers | P1 |
| FR-GS-06 | Monte Carlo simulation (1000 runs) for probabilistic outcomes | P1 |
| FR-GS-07 | Save/load named scenarios | P0 |
| FR-GS-08 | Export scenario results to PDF/Excel | P1 |

---

### 2.12 AI Copilot (Chat Interface)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-CH-01 | Natural language query → routed to appropriate agent(s) | P0 |
| FR-CH-02 | Context-aware: remembers workspace data, prior questions, current view | P0 |
| FR-CH-03 | Suggested prompts based on current dashboard/context | P0 |
| FR-CH-04 | Inline citations linking to source data/calculations | P0 |
| FR-CH-05 | "Show me the calculation" for any numerical claim | P0 |
| FR-CH-06 | Multi-turn conversation with clarification questions | P0 |
| FR-CH-07 | Export conversation as PDF/markdown | P1 |

---

## 3. Non-Functional Requirements

### 3.1 Performance

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-PERF-01 | File upload → parsed and validated | < 10 seconds (50MB) |
| NFR-PERF-02 | KPI dashboard initial load | < 3 seconds |
| NFR-PERF-03 | Agent response (first token) | < 2 seconds |
| NFR-PERF-04 | Agent response (complete) | < 10 seconds |
| NFR-PERF-05 | Growth Simulator recalculation | < 500ms |
| NFR-PERF-06 | Concurrent users (MVP) | 10 |

### 3.2 Reliability

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-REL-01 | Backend uptime | 99.5% |
| NFR-REL-02 | Groq API failure fallback | Graceful degradation (cached responses, reduced agent capability) |
| NFR-REL-03 | Data persistence | SQLite with WAL mode; daily automated backups |
| NFR-REL-04 | Error recovery | User-facing error messages with actionable guidance |

### 3.3 Security

| ID | Requirement | Implementation |
|----|-------------|----------------|
| NFR-SEC-01 | Groq API key storage | Backend environment variable only |
| NFR-SEC-02 | API key exposure | Never in frontend bundle, never in logs, never in client requests |
| NFR-SEC-03 | File upload validation | MIME type, extension, size, content scanning |
| NFR-SEC-04 | Agent tool permissions | Role-based tool allowlist per agent |
| NFR-SEC-05 | Consequential actions | Require explicit human confirmation (no auto-execute) |
| NFR-SEC-06 | Data isolation | Single workspace; no cross-user data access |

### 3.4 Usability

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-USE-01 | Time to first insight (demo data) | < 60 seconds |
| NFR-USE-02 | Time to first insight (own data) | < 5 minutes |
| NFR-USE-03 | Mobile responsive | Core dashboards usable at 375px width |
| NFR-USE-04 | Accessibility | WCAG 2.1 AA compliance |
| NFR-USE-05 | Browser support | Last 2 versions of Chrome, Firefox, Safari, Edge |

### 3.5 Maintainability

| ID | Requirement | Implementation |
|----|-------------|----------------|
| NFR-MAI-01 | Code coverage | > 80% unit, > 60% integration |
| NFR-MAI-02 | API versioning | URL versioning (/api/v1/) |
| NFR-MAI-03 | Database migrations | Alembic with rollback capability |
| NFR-MAI-04 | Observability | Structured logging, request tracing, metrics endpoints |
| NFR-MAI-05 | Documentation | OpenAPI spec auto-generated; architecture docs updated per release |

---

## 4. User Flows

### 4.1 First-Time User (Demo Data)
1. Land on homepage → "Try with Demo Data"
2. System loads pre-configured dataset
3. Dashboard renders with calculated KPIs
4. AI Copilot suggests starter questions
5. User explores insights → creates first Action

### 4.2 Returning User (Own Data)
1. Land on homepage → "Upload Data"
2. Select dataset type (Sales, Customers, etc.)
3. Upload CSV/Excel → auto-mapping review
4. Fix mapping issues → confirm
5. Data quality report → proceed
6. Dashboard renders → insights generated

### 4.3 Insight-to-Action Flow
1. View insight (e.g., "Product X margin eroded 12%")
2. Click "Create Action" → pre-filled form
3. Assign owner, set due date, define success metric
4. Action appears in Action Centre
5. Owner updates progress → marks complete
6. System measures post-action KPI impact

---

## 5. Acceptance Criteria

### 5.1 MVP Definition of Done
- [ ] All P0 functional requirements implemented and tested
- [ ] Demo dataset loads and produces correct calculations (verified against manual spreadsheet)
- [ ] All 6 agents respond with structured outputs
- [ ] Action Centre creates, tracks, and measures actions
- [ ] Growth Simulator runs 4 scenario types with real-time recalculation
- [ ] No Groq API key exposed to frontend
- [ ] 80% unit test coverage on calculation modules
- [ ] Deployed to Vercel + Render with working CI/CD

### 5.2 Calculation Accuracy
Every KPI must match manual spreadsheet calculation to within 0.01% for the demo dataset. Automated regression tests validate this on every commit.

---

## 6. Dependencies

### 6.1 External Services
| Service | Purpose | Fallback |
|---------|---------|----------|
| Groq API | LLM inference (all agents) | Reduced functionality mode; cached responses |
| Vercel | Frontend hosting | Self-hosted Next.js on Render |
| Render | Backend hosting | Docker on any cloud VM |

### 6.2 Key Python Packages (Backend)
- `fastapi`, `uvicorn` — API framework
- `pandas`, `numpy` — Data processing
- `scikit-learn`, `prophet` — Forecasting/ML
- `groq` — Official Groq Python SDK
- `pydantic`, `pydantic-settings` — Validation/config
- `sqlalchemy`, `alembic` — ORM/migrations
- `python-multipart` — File uploads
- `openpyxl`, `xlrd` — Excel parsing

### 6.3 Key NPM Packages (Frontend)
- `next`, `react`, `react-dom` — Framework
- `tailwindcss` — Styling
- `recharts` — Visualization
- `framer-motion` — Animations
- `@tanstack/react-query` — Server state
- `zod` — Validation
- `lucide-react` — Icons

---

## 7. Open Questions

| # | Question | Decision Needed By |
|---|----------|-------------------|
| 1 | Default churn window (90 days?) — industry-specific? | PRD sign-off |
| 2 | Demo dataset: synthetic or anonymized real? | Design phase |
| 3 | Single-file upload vs. multi-file workspace import? | PRD sign-off |
| 4 | Groq model default (llama-3.1-70b-versatile vs. 8b)? | Architecture sign-off |
| 5 | Action Centre: personal only or team-visible? | PRD sign-off |
