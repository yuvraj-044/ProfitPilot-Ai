# API Specification

## Overview

RESTful API built with FastAPI. OpenAPI 3.1 specification auto-generated from code. All endpoints prefixed with `/api/v1/`.

**Base URL**: `https://api.profitpilot.ai` (production) / `http://localhost:8000` (development)

**Authentication**: None in MVP (single workspace). Future: Bearer token.

---

## Common Headers

| Header | Required | Description |
|--------|----------|-------------|
| `Content-Type` | Yes (POST/PATCH) | `application/json` or `multipart/form-data` |
| `Accept` | No | `application/json` |
| `Idempotency-Key` | No | Client-generated UUID for safe retries on mutating endpoints |

---

## Error Responses

All errors follow RFC 7807 Problem Details:

```json
{
  "type": "https://profitpilot.ai/errors/{error-code}",
  "title": "Human-readable title",
  "status": 422,
  "detail": "Detailed description",
  "instance": "/api/v1/ingestion/upload",
  "errors": [
    {"field": "file", "message": "File size exceeds 50MB limit"}
  ]
}
```

### Standard Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `validation-error` | 422 | Request body/query validation failed |
| `not-found` | 404 | Resource not found |
| `conflict` | 409 | Duplicate resource or state conflict |
| `rate-limited` | 429 | Too many requests |
| `groq-unavailable` | 503 | Groq API unreachable or rate limited |
| `calculation-error` | 500 | Python calculation module raised exception |
| `ingestion-failed` | 500 | File parsing/validation failed |

---

## Endpoints

### 1. Workspace

#### Get Workspace Info
```http
GET /api/v1/workspace
```

**Response 200**:
```json
{
  "id": "ws_demo_001",
  "name": "ProfitPilot Demo",
  "description": "Synthetic retail business data",
  "settings": {
    "churn_window_days": 90,
    "discount_threshold_pct": 20,
    "currency": "USD"
  },
  "created_at": "2026-01-15T10:00:00Z",
  "updated_at": "2026-01-15T10:00:00Z"
}
```

#### Update Workspace Settings
```http
PATCH /api/v1/workspace
Content-Type: application/json

{
  "settings": {
    "churn_window_days": 60,
    "discount_threshold_pct": 15
  }
}
```

---

### 2. Data Ingestion

#### Upload File (Initiate)
```http
POST /api/v1/ingestion/upload
Content-Type: multipart/form-data

file: <binary> (CSV or Excel, max 50MB)
dataset_type: "sales" | "customers" | "inventory" | "workforce" | "finance"
name: "Q4 2026 Sales Export"
```

**Response 202** (Accepted - async processing):
```json
{
  "ingestion_id": "ing_abc123",
  "status": "processing",
  "message": "File uploaded. Processing started.",
  "progress_url": "/api/v1/ingestion/ing_abc123/progress"
}
```

#### Get Ingestion Progress (SSE)
```http
GET /api/v1/ingestion/{ingestion_id}/progress
Accept: text/event-stream
```

**Event Stream**:
```
event: progress
data: {"stage": "parsing", "progress_pct": 25, "message": "Detecting schema..."}

event: progress
data: {"stage": "validating", "progress_pct": 60, "message": "Validating 10,234 rows..."}

event: complete
data: {"ingestion_id": "ing_abc123", "status": "mapping_review", "mapping_url": "/api/v1/ingestion/ing_abc123/mapping"}
```

#### Get Column Mapping for Review
```http
GET /api/v1/ingestion/{ingestion_id}/mapping
```

**Response 200**:
```json
{
  "ingestion_id": "ing_abc123",
  "dataset_type": "sales",
  "detected_columns": [
    {"source": "Date", "canonical": "date", "confidence": 0.98, "sample": "2026-01-15"},
    {"source": "Transaction ID", "canonical": "transaction_id", "confidence": 0.95, "sample": "TXN-001"},
    {"source": "Customer ID", "canonical": "customer_id", "confidence": 0.92, "sample": "CUST-123"},
    {"source": "Product", "canonical": "product_id", "confidence": 0.75, "sample": "Widget Pro"},
    {"source": "Qty", "canonical": "quantity", "confidence": 0.99, "sample": "5"},
    {"source": "Price", "canonical": "unit_price", "confidence": 0.97, "sample": "29.99"},
    {"source": "Discount %", "canonical": "discount_pct", "confidence": 0.88, "sample": "10"},
    {"source": "Channel", "canonical": "channel", "confidence": 0.85, "sample": "Online"},
    {"source": "Rep", "canonical": "sales_rep_id", "confidence": 0.80, "sample": "REP-01"}
  ],
  "required_fields": ["date", "transaction_id", "quantity", "unit_price"],
  "missing_required": [],
  "preview_rows": 5
}
```

#### Confirm Mapping & Persist
```http
POST /api/v1/ingestion/{ingestion_id}/confirm
Content-Type: application/json

{
  "column_mapping": {
    "Date": "date",
    "Transaction ID": "transaction_id",
    "Customer ID": "customer_id",
    "Product": "product_id",
    "Qty": "quantity",
    "Price": "unit_price",
    "Discount %": "discount_pct",
    "Channel": "channel",
    "Rep": "sales_rep_id"
  },
  "dataset_name": "Q4 2026 Sales"
}
```

**Response 200**:
```json
{
  "success": true,
  "dataset_id": "ds_sales_001",
  "ingestion_record": {
    "id": "ing_abc123",
    "rows_total": 10234,
    "rows_valid": 10198,
    "rows_rejected": 36,
    "quality_score": 0.996,
    "processing_duration_ms": 2340
  },
  "quality_report_url": "/api/v1/ingestion/ing_abc123/quality"
}
```

#### Get Data Quality Report
```http
GET /api/v1/ingestion/{ingestion_id}/quality
```

**Response 200**:
```json
{
  "ingestion_id": "ing_abc123",
  "summary": {
    "total_rows": 10234,
    "valid_rows": 10198,
    "rejected_rows": 36,
    "quality_score": 0.996
  },
  "issues_by_type": {
    "missing_required": 12,
    "type_mismatch": 18,
    "out_of_range": 4,
    "duplicate_key": 2
  },
  "issues": [
    {"row": 105, "column": "discount_pct", "type": "out_of_range", "severity": "warning", "message": "Discount 150% exceeds 100% max", "raw_value": "150"},
    {"row": 1002, "column": "unit_price", "type": "type_mismatch", "severity": "error", "message": "Cannot parse 'N/A' as decimal", "raw_value": "N/A"}
  ],
  "sample_clean_rows": 5
}
```

#### Load Demo Dataset
```http
POST /api/v1/ingestion/demo
Content-Type: application/json

{
  "dataset_type": "all"  // or "sales", "customers", etc.
}
```

**Response 200**:
```json
{
  "success": true,
  "datasets_created": [
    {"type": "sales", "dataset_id": "ds_sales_demo", "rows": 15000},
    {"type": "customers", "dataset_id": "ds_cust_demo", "rows": 3500},
    {"type": "inventory", "dataset_id": "ds_inv_demo", "rows": 800},
    {"type": "workforce", "dataset_id": "ds_wf_demo", "rows": 12000},
    {"type": "finance", "dataset_id": "ds_fin_demo", "rows": 2400}
  ]
}
```

---

### 3. Analytics (KPIs & Dashboards)

#### Get Executive KPIs
```http
GET /api/v1/analytics/kpis?granularity=monthly&date_from=2026-01-01&date_to=2026-12-31
```

**Query Parameters**:
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `granularity` | string | `monthly` | `daily`, `weekly`, `monthly` |
| `date_from` | date | -12 months | Start date |
| `date_to` | date | today | End date |
| `compare_to` | string | `prior_period` | `prior_period`, `prior_year`, `target` |

**Response 200**:
```json
{
  "period": {"from": "2026-01-01", "to": "2026-12-31", "granularity": "monthly"},
  "kpis": {
    "revenue": {"value": 12500000, "growth_pct": 12.5, "trend": "up"},
    "gross_profit": {"value": 5312500, "growth_pct": 10.2, "trend": "up"},
    "gross_margin_pct": {"value": 42.5, "growth_pct": -1.8, "trend": "down"},
    "net_profit": {"value": 1875000, "growth_pct": 15.0, "trend": "up"},
    "net_margin_pct": {"value": 15.0, "growth_pct": 2.1, "trend": "up"}
  },
  "series": [
    {"period": "2026-01", "revenue": 980000, "gross_profit": 410000, "net_profit": 140000},
    {"period": "2026-02", "revenue": 1020000, "gross_profit": 435000, "net_profit": 155000}
  ],
  "breakdowns": {
    "by_channel": [
      {"channel": "Online", "revenue": 7500000, "pct": 60.0},
      {"channel": "Retail", "revenue": 3750000, "pct": 30.0},
      {"channel": "Wholesale", "revenue": 1250000, "pct": 10.0}
    ],
    "by_product_top10": [...],
    "by_customer_segment": [...]
  }
}
```

#### Get Revenue Leakage Report
```http
GET /api/v1/analytics/revenue-leakage?discount_threshold=20&margin_lookback_days=90
```

**Response 200**:
```json
{
  "generated_at": "2026-12-08T10:30:00Z",
  "leaks": [
    {
      "type": "excessive_discount",
      "title": "Excessive Discounting by Rep REP-03",
      "description": "Rep REP-03 averages 28% discount vs. team average 12%",
      "impact_usd": 187500,
      "confidence": 0.92,
      "evidence": {
        "rep_id": "REP-03",
        "avg_discount_pct": 28.5,
        "team_avg_discount_pct": 12.1,
        "transactions_affected": 342,
        "revenue_at_risk": 625000
      },
      "recommended_actions": [
        {"title": "Review REP-03 discount authority", "priority": 0, "owner": "Sales Manager"}
      ]
    },
    {
      "type": "margin_erosion",
      "title": "Product SKU-WIDGET-PRO margin down 8pp YoY",
      "description": "Unit cost increased 15% while price held flat",
      "impact_usd": 95000,
      "confidence": 0.88,
      "evidence": {...}
    }
  ],
  "total_estimated_annual_leakage": 412500
}
```

#### Get Customer Intelligence
```http
GET /api/v1/analytics/customers?segment=all&include_churn_risk=true
```

**Response 200**:
```json
{
  "segments": [
    {"name": "Champions", "count": 120, "revenue": 2100000, "avg_ltv": 17500, "churn_risk_avg": 5},
    {"name": "Loyal Customers", "count": 340, "revenue": 3400000, "avg_ltv": 10000, "churn_risk_avg": 15},
    {"name": "Potential Loyalists", "count": 560, "revenue": 1800000, "avg_ltv": 3200, "churn_risk_avg": 35},
    {"name": "At Risk", "count": 280, "revenue": 900000, "avg_ltv": 3200, "churn_risk_avg": 78}
  ],
  "ltv_cac": {"ltv": 8500, "cac": 1200, "ratio": 7.1, "payback_months": 3.2},
  "retention_cohorts": [
    {"cohort": "2026-01", "size": 150, "month_1": 0.85, "month_2": 0.72, "month_3": 0.65, ...}
  ],
  "high_value_at_risk": [
    {"customer_id": "CUST-045", "name": "Acme Corp", "ltv": 45000, "churn_risk": 85, "last_purchase": "2026-08-15"}
  ]
}
```

#### Get Inventory Intelligence
```http
GET /api/v1/analytics/inventory?alert_level=stockout_risk,dead_stock
```

**Response 200**:
```json
{
  "summary": {
    "total_skus": 800,
    "total_inventory_value": 2450000,
    "avg_turns": 4.2,
    "dead_stock_value": 185000,
    "stockout_risk_count": 23
  },
  "alerts": [
    {"product_id": "SKU-123", "name": "Widget Pro", "alert": "stockout_risk", "days_on_hand": 8, "lead_time": 14, "daily_velocity": 12.5},
    {"product_id": "SKU-456", "name": "Gadget Plus", "alert": "dead_stock", "days_on_hand": null, "last_movement": "2026-03-15", "value": 12000}
  ],
  "abc_analysis": {"A": {"skus": 80, "revenue_pct": 80}, "B": {"skus": 200, "revenue_pct": 15}, "C": {"skus": 520, "revenue_pct": 5}}
}
```

---

### 4. AI Agents

#### Query Agents (Non-streaming)
```http
POST /api/v1/agents/query
Content-Type: application/json

{
  "question": "Why did gross margin drop last month?",
  "context": {
    "current_view": "dashboard",
    "active_filters": {"date_range": "last_30_days"}
  }
}
```

**Response 200**:
```json
{
  "question": "Why did gross margin drop last month?",
  "primary_agent": "revenue",
  "agents_consulted": ["revenue", "inventory"],
  "synthesized_answer": "Gross margin dropped 3.2pp last month primarily due to two factors: (1) Product SKU-WIDGET-PRO margin eroded from 45% to 37% after a 15% cost increase from supplier SUP-02, contributing ~$95K impact. (2) Discount rate increased from 12% to 18% driven by REP-03's end-of-quarter pushes, contributing ~$187K impact. Combined, these explain 89% of the margin decline.",
  "agent_responses": [
    {
      "agent": "revenue",
      "finding": "Margin dropped 3.2pp MoM; primary drivers: SKU-WIDGET-PRO cost increase (+$95K) and excessive discounting by REP-03 (+$187K)",
      "summary": "Two controllable factors drive most of the margin decline.",
      "evidence": [
        {"tool": "query_kpis", "description": "Margin trend", "values": {"current_margin": 39.3, "prior_margin": 42.5, "delta_pp": -3.2}, "citation_id": "cit_1"},
        {"tool": "detect_leaks", "description": "Leak detection", "values": {"leaks_found": 2, "total_impact": 282000}, "citation_id": "cit_2"}
      ],
      "confidence": "high",
      "confidence_score": 0.91,
      "recommended_actions": [
        {"title": "Negotiate cost reduction with SUP-02", "priority": 0, "owner": "Procurement", "estimated_impact_usd": 95000, "effort_level": "medium", "time_to_value_days": 30, "success_metric": "Restore SKU-WIDGET-PRO margin to >42%"},
        {"title": "Review REP-03 discount authority and coaching", "priority": 0, "owner": "Sales Manager", "estimated_impact_usd": 187000, "effort_level": "low", "time_to_value_days": 14, "success_metric": "Reduce REP-03 avg discount to <15%"}
      ],
      "citations": ["cit_1", "cit_2"],
      "follow_up_questions": ["Show me SKU-WIDGET-PRO cost trend", "What's REP-03's full discount history?"]
    }
  ],
  "suggested_actions": [
    {"action_title": "Negotiate cost reduction with SUP-02", "source_agent": "revenue"},
    {"action_title": "Review REP-03 discount authority", "source_agent": "revenue"}
  ]
}
```

#### Stream Agent Query (SSE)
```http
POST /api/v1/agents/stream
Content-Type: application/json
Accept: text/event-stream

{ "question": "Forecast next quarter revenue by channel" }
```

**Event Stream**:
```
event: agent_start
data: {"agent": "forecasting", "status": "thinking"}

event: tool_call
data: {"tool": "generate_forecast", "params": {"horizon_months": 3, "group_by": ["channel"]}}

event: tool_result
data: {"tool": "generate_forecast", "result_summary": "3-channel forecast generated"}

event: agent_complete
data: {"agent": "forecasting", "response": {...structured AgentResponse...}}

event: synthesis_start
data: {}

event: complete
data: {"synthesized_answer": "...", "agent_responses": [...]}
```

#### Get Agent Capabilities
```http
GET /api/v1/agents/capabilities
```

**Response 200**:
```json
{
  "agents": [
    {
      "name": "revenue",
      "display_name": "Revenue Intelligence",
      "description": "Revenue, profit, margins, pricing, leakage, sales performance",
      "tools": [
        {"name": "query_kpis", "description": "Core KPIs with breakdowns"},
        {"name": "detect_leaks", "description": "Revenue leakage detection"},
        {"name": "analyze_pricing", "description": "Price variance analysis"},
        {"name": "revenue_concentration", "description": "Concentration risk"},
        {"name": "sales_rep_performance", "description": "Per-rep analysis"}
      ],
      "example_questions": [
        "Why did margin drop?",
        "Which products have declining margins?",
        "Show me discount abuse by rep"
      ]
    }
  ],
  "orchestrator": {
    "description": "Routes questions to appropriate agents and synthesizes responses"
  }
}
```

---

### 5. Business Action Centre

#### List Actions
```http
GET /api/v1/actions?status=in_progress&owner=Sales%20Manager&limit=20
```

**Query Parameters**:
| Param | Type | Description |
|-------|------|-------------|
| `status` | string | Filter: `proposed`, `approved`, `in_progress`, `complete`, `verified`, `cancelled` |
| `owner` | string | Filter by owner_role |
| `priority` | integer | Filter by priority (0-3) |
| `overdue` | boolean | `true` = due_date < today and not complete |
| `limit` | integer | Max results (default 50) |
| `cursor` | string | Pagination cursor |

**Response 200**:
```json
{
  "actions": [
    {
      "id": "act_001",
      "title": "Negotiate cost reduction with SUP-02",
      "description": "SKU-WIDGET-PRO unit cost increased 15% (from $12.50 to $14.38). Target: restore margin to >42%.",
      "source_insight_id": "leak_margin_erosion_sku_widget_pro",
      "source_insight_type": "margin_erosion",
      "owner_role": "Procurement Lead",
      "owner_name": "Alex Chen",
      "priority": 0,
      "status": "in_progress",
      "due_date": "2027-01-15",
      "started_at": "2026-12-01T09:00:00Z",
      "success_metric": "Restore SKU-WIDGET-PRO margin to >42%",
      "target_value": 42.0,
      "baseline_value": 37.0,
      "actual_value": 39.5,
      "estimated_impact_usd": 95000,
      "effort_level": "medium",
      "time_to_value_days": 30,
      "progress_pct": 40,
      "created_at": "2026-11-28T14:30:00Z",
      "updated_at": "2026-12-05T11:00:00Z"
    }
  ],
  "pagination": {"cursor": "next_page_token", "has_more": true}
}
```

#### Create Action (from Insight)
```http
POST /api/v1/actions
Content-Type: application/json

{
  "title": "Review REP-03 discount authority",
  "description": "REP-03 averages 28% discount vs. 12% team average. Coaching + authority review needed.",
  "source_insight_id": "leak_excessive_discount_rep_03",
  "source_insight_type": "excessive_discount",
  "owner_role": "Sales Manager",
  "owner_name": "Maria Santos",
  "priority": 0,
  "due_date": "2026-12-20",
  "success_metric": "Reduce REP-03 avg discount to <15%",
  "target_value": 15.0,
  "baseline_value": 28.5,
  "estimated_impact_usd": 187000,
  "effort_level": "low",
  "time_to_value_days": 14,
  "tags": ["discount", "coaching", "urgent"]
}
```

**Response 201**:
```json
{
  "id": "act_002",
  "status": "proposed",
  "created_at": "2026-12-08T10:35:00Z"
}
```

#### Update Action
```http
PATCH /api/v1/actions/{action_id}
Content-Type: application/json

{
  "status": "in_progress",
  "progress_pct": 25,
  "notes": "Initial meeting with REP-03 scheduled for Friday"
}
```

#### Get Action Progress History
```http
GET /api/v1/actions/{action_id}/progress
```

**Response 200**:
```json
{
  "action_id": "act_001",
  "progress_log": [
    {"progress_pct": 0, "status": "not_started", "notes": "Action created", "recorded_by": "system", "recorded_at": "2026-11-28T14:30:00Z"},
    {"progress_pct": 25, "status": "in_progress", "notes": "Contacted SUP-02; meeting scheduled", "recorded_by": "Alex Chen", "recorded_at": "2026-12-01T09:00:00Z"},
    {"progress_pct": 40, "status": "in_progress", "notes": "Negotiated 8% cost reduction; awaiting contract", "recorded_by": "Alex Chen", "recorded_at": "2026-12-05T11:00:00Z"}
  ]
}
```

#### Measure Action Impact
```http
POST /api/v1/actions/{action_id}/measure
```

**Response 200**:
```json
{
  "action_id": "act_001",
  "measured_at": "2026-12-08T10:40:00Z",
  "baseline": {"metric": "SKU-WIDGET-PRO margin", "value": 37.0, "date": "2026-11-01"},
  "current": {"metric": "SKU-WIDGET-PRO margin", "value": 39.5, "date": "2026-12-01"},
  "target": {"metric": "SKU-WIDGET-PRO margin", "value": 42.0},
  "progress_to_target_pct": 83.3,
  "estimated_remaining_impact_usd": 15800
}
```

---

### 6. Growth Simulator

#### Calculate Scenario
```http
POST /api/v1/simulator/calculate
Content-Type: application/json

{
  "scenario_type": "revenue_growth",
  "parameters": {
    "price_change_pct": 5,
    "volume_change_pct": -2,
    "discount_reduction_pct": 3,
    "churn_reduction_pct": 10,
    "cac_improvement_pct": 15,
    "opex_reduction_pct": 5
  },
  "baseline_snapshot_id": "kpi_snap_202611"
}
```

**Response 200**:
```json
{
  "scenario_id": "sim_abc123",
  "type": "revenue_growth",
  "parameters": {"price_change_pct": 5, "volume_change_pct": -2, ...},
  "baseline": {
    "revenue": 12500000,
    "gross_profit": 5312500,
    "gross_margin_pct": 42.5,
    "net_profit": 1875000,
    "net_margin_pct": 15.0,
    "cash_flow": 2100000,
    "runway_months": 18.5
  },
  "projected": {
    "revenue": 13062500,
    "gross_profit": 5721875,
    "gross_margin_pct": 43.8,
    "net_profit": 2156250,
    "net_margin_pct": 16.5,
    "cash_flow": 2450000,
    "runway_months": 21.2
  },
  "deltas": {
    "revenue": {"absolute": 562500, "pct": 4.5},
    "gross_profit": {"absolute": 409375, "pct": 7.7},
    "net_profit": {"absolute": 281250, "pct": 15.0},
    "cash_flow": {"absolute": 350000, "pct": 16.7}
  },
  "waterfall": [
    {"driver": "Price increase (+5%)", "revenue_impact": 625000, "profit_impact": 625000},
    {"driver": "Volume decline (-2%)", "revenue_impact": -250000, "profit_impact": -106250},
    {"driver": "Discount reduction (-3pp)", "revenue_impact": 187500, "profit_impact": 187500},
    {"driver": "Churn reduction (-10%)", "revenue_impact": 125000, "profit_impact": 53125},
    {"driver": "CAC improvement (-15%)", "revenue_impact": 0, "profit_impact": 180000},
    {"driver": "OpEx reduction (-5%)", "revenue_impact": 0, "profit_impact": 93750}
  ],
  "calculated_at": "2026-12-08T10:45:00Z"
}
```

#### Compare Scenarios
```http
POST /api/v1/simulator/compare
Content-Type: application/json

{
  "baseline_snapshot_id": "kpi_snap_202611",
  "scenarios": [
    {"name": "Conservative", "type": "revenue_growth", "parameters": {"price_change_pct": 3, "volume_change_pct": 0}},
    {"name": "Aggressive", "type": "revenue_growth", "parameters": {"price_change_pct": 8, "volume_change_pct": -5}},
    {"name": "Cost Focus", "type": "cost_reduction", "parameters": {"opex_reduction_pct": 10, "cogs_reduction_pct": 5}}
  ]
}
```

**Response 200**:
```json
{
  "comparison_id": "cmp_xyz789",
  "baseline": {...},
  "scenarios": [
    {"name": "Conservative", "projected": {...}, "deltas": {...}},
    {"name": "Aggressive", "projected": {...}, "deltas": {...}},
    {"name": "Cost Focus", "projected": {...}, "deltas": {...}}
  ],
  "ranking": [
    {"name": "Aggressive", "net_profit": 2450000, "rank": 1},
    {"name": "Cost Focus", "net_profit": 2280000, "rank": 2},
    {"name": "Conservative", "net_profit": 2100000, "rank": 3}
  ]
}
```

#### Save Scenario
```http
POST /api/v1/simulator/scenarios
Content-Type: application/json

{
  "name": "Q1 2027 Plan - Price Led Growth",
  "type": "revenue_growth",
  "parameters": {...},
  "baseline_snapshot_id": "kpi_snap_202611",
  "projected": {...},
  "deltas": {...}
}
```

---

### 7. Conversation History

#### List Sessions
```http
GET /api/v1/conversations?limit=20
```

#### Get Session with Turns
```http
GET /api/v1/conversations/{session_id}
```

**Response 200**:
```json
{
  "session": {
    "id": "conv_001",
    "title": "Margin Analysis Deep Dive",
    "created_at": "2026-12-01T09:00:00Z",
    "updated_at": "2026-12-01T10:30:00Z"
  },
  "turns": [
    {
      "id": "turn_001",
      "user_message": "Why did gross margin drop last month?",
      "agent_responses": [...],
      "created_at": "2026-12-01T09:05:00Z"
    }
  ]
}
```

---

## Rate Limiting

| Tier | Requests/Minute | Burst |
|------|-----------------|-------|
| Default | 60 | 10 |
| Agent queries | 20 | 5 |
| File upload | 5 | 1 |

Headers returned:
- `X-RateLimit-Limit`
- `X-RateLimit-Remaining`
- `X-RateLimit-Reset`

---

## Webhooks (Future)

| Event | Payload |
|-------|---------|
| `action.completed` | `{action_id, measured_impact}` |
| `ingestion.completed` | `{dataset_id, quality_score}` |
| `scenario.saved` | `{scenario_id, projected_net_profit}` |

---

## SDK Usage Examples

### Python
```python
from profitpilot import ProfitPilotClient

client = ProfitPilotClient(base_url="https://api.profitpilot.ai")

# Upload data
ingestion = client.ingestion.upload("sales_q4.csv", dataset_type="sales")
mapping = client.ingestion.get_mapping(ingestion.id)
client.ingestion.confirm(ingestion.id, mapping.column_mapping)

# Query agents
response = client.agents.query("Why did margin drop last month?")
print(response.synthesized_answer)

# Create action
action = client.actions.create(
    title="Negotiate with SUP-02",
    source_insight_id="leak_001",
    owner_role="Procurement",
    due_date="2027-01-15"
)

# Run simulation
scenario = client.simulator.calculate(
    price_change_pct=5,
    discount_reduction_pct=3
)
```

### TypeScript
```typescript
import { ProfitPilotAPI } from '@profitpilot/api-client';

const api = new ProfitPilotAPI({ baseUrl: 'https://api.profitpilot.ai' });

// Stream agent response
for await (const event of api.agents.streamQuery("Forecast next quarter")) {
  if (event.type === 'agent_complete') {
    console.log(event.data.synthesized_answer);
  }
}

// Real-time simulator
const simulator = api.simulator.createRealtime();
simulator.on('update', (result) => updateCharts(result));
simulator.setParameters({ price_change_pct: 5 });
```


---

## Phase 4 Implemented Dataset Management Endpoints (`/api/datasets`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Application, backend, SQLite, sample/active dataset, and non-secret Groq status |
| `GET` | `/api/health/groq` | Groq provider configuration status (no LLM requests) |
| `GET` | `/api/datasets/sample` | Sample dataset availability and structural summary |
| `GET` | `/api/datasets/sample/preview` | Bounded sample preview (`limit` 1..50, `offset` >= 0) |
| `POST` | `/api/datasets/sample/load` | Idempotent sample dataset registration in SQLite |
| `POST` | `/api/datasets/upload` | Secure multipart CSV upload (`MAX_UPLOAD_SIZE_MB=25`), UUID storage, profiling & validation |
| `GET` | `/api/datasets` | Paginated dataset list (`page`, `page_size`) |
| `GET` | `/api/datasets/active` | Current active dataset metadata (`404` when none selected) |
| `GET` | `/api/datasets/{dataset_id}` | Metadata for a single dataset (`file_path` never exposed) |
| `GET` | `/api/datasets/{dataset_id}/preview` | Bounded paginated records (`page`, `page_size` 1..50) |
| `GET` | `/api/datasets/{dataset_id}/profile` | Column types, missing counts/%, unique counts, sample values, duplicates |
| `POST` | `/api/datasets/{dataset_id}/validate` | Re-runs validation and returns structured `errors`, `warnings`, and `detailed_results` |
| `POST` | `/api/datasets/{dataset_id}/activate` | Atomically switches the active dataset |
| `DELETE` | `/api/datasets/{dataset_id}` | Safely deletes uploaded CSV file + DB record (preserves bundled sample CSV on disk) |


---

## Phase 4 Implemented Dataset Management Endpoints (`/api/datasets`)

| Method & Path | Purpose | Status Codes |
|---|---|---|
| `GET /api/health` | Application, DB, sample/active dataset, and Groq config status | `200` |
| `GET /api/datasets/sample` | Sample CSV availability and validation summary | `200` |
| `GET /api/datasets/sample/preview` | Bounded sample CSV preview (`limit` 1..50, `offset` >= 0) | `200`, `404` |
| `POST /api/datasets/sample/load` | Idempotent sample dataset registration | `200`, `404`, `422` |
| `POST /api/datasets/upload` | Multipart CSV upload (`file`, optional `dataset_name`, `activate`) | `201`, `400`, `413`, `500` |
| `GET /api/datasets` | Paginated dataset metadata list (`page`, `page_size`) | `200` |
| `GET /api/datasets/active` | Active dataset metadata | `200`, `404` |
| `GET /api/datasets/{dataset_id}` | Single dataset metadata | `200`, `404`, `422` |
| `GET /api/datasets/{dataset_id}/preview` | Bounded row preview (`page`, `page_size`) | `200`, `404`, `422` |
| `GET /api/datasets/{dataset_id}/profile` | Column profiling, missing summary, duplicate count | `200`, `404`, `422` |
| `POST /api/datasets/{dataset_id}/validate` | Structural, quality, and retail consistency report | `200`, `404` |
| `POST /api/datasets/{dataset_id}/activate` | Transactional active dataset switch | `200`, `404`, `409` |
| `DELETE /api/datasets/{dataset_id}` | Safe dataset deletion (preserves sample CSV on disk) | `200`, `404`, `500` |


---

## Phase 5 Implemented Business Analytics Endpoints (`/api/analytics`)

All 20 analytics endpoints read exclusively from the active SQLite-registered dataset via `ActiveDatasetService`, return `404` when no active dataset is set, return `422` for invalid filter values/dates or missing required columns, and support shared query parameters (`start_date`, `end_date`, `region`, `city`, `category`, `product`, `sales_channel`, `customer_segment`, `payment_method`, `marketing_campaign`).

| Method & Path | Purpose | Query Extras | Status Codes |
|---|---|---|---|
| `GET /api/analytics/filters` | Active dataset date bounds and valid filter options | — | `200`, `404`, `422` |
| `GET /api/analytics/overview` | Executive KPIs, period delta, trends, mixes, top products, insights | `granularity` | `200`, `404`, `422` |
| `GET /api/analytics/sales/summary` | High-level sales KPIs | filters | `200`, `404`, `422` |
| `GET /api/analytics/sales/trends` | Time-series sales trends | `granularity` | `200`, `404`, `422` |
| `GET /api/analytics/sales/products` | Product rankings | `sort_by`, `limit` | `200`, `404`, `422` |
| `GET /api/analytics/sales/categories` | Category sales & margins | filters | `200`, `404`, `422` |
| `GET /api/analytics/sales/regions` | Region & city breakdown (`missing_city_records`) | filters | `200`, `404`, `422` |
| `GET /api/analytics/sales/channels` | Sales channel mix | filters | `200`, `404`, `422` |
| `GET /api/analytics/sales/payments` | Payment method share | filters | `200`, `404`, `422` |
| `GET /api/analytics/finance/summary` | Financial P&L KPIs & category/region profits | filters | `200`, `404`, `422` |
| `GET /api/analytics/finance/trends` | Financial revenue/cost/profit trends | `granularity` | `200`, `404`, `422` |
| `GET /api/analytics/finance/expenses` | Cost component structure (COGS, Shipping, OpEx) | filters | `200`, `404`, `422` |
| `GET /api/analytics/finance/discounts` | Discount totals, gross sales before discount, threshold buckets | `threshold_pct` | `200`, `404`, `422` |
| `GET /api/analytics/customers/summary` | Customer count, repeat rate, reference date | filters | `200`, `404`, `422` |
| `GET /api/analytics/customers/segments` | Customer segment metrics | filters | `200`, `404`, `422` |
| `GET /api/analytics/customers/top` | Top customer accounts ranked by revenue | `limit` | `200`, `404`, `422` |
| `GET /api/analytics/inventory/summary` | Latest-order stock snapshots & tie metadata | filters | `200`, `404`, `422` |
| `GET /api/analytics/inventory/reorder-alerts` | Snapshot-based reorder watchlist alerts | `include_near_reorder` | `200`, `404`, `422` |
| `GET /api/analytics/operations/summary` | Per-employee fulfillment & recorded hours summary | filters | `200`, `404`, `422` |
| `GET /api/analytics/insights` | Rule-based deterministic business insights | filters | `200`, `404`, `422` |


---

## Phase 6 Implemented Machine Learning Endpoints (`/api/ml`)

All ML endpoints bind strictly to the active SQLite-registered dataset via `ActiveDatasetService`, validate horizons/thresholds/contamination bounds, never expose internal `.joblib` filesystem paths, and return `404` when no active dataset or trained model exists, `409` on concurrent duplicate training jobs, and `422` on insufficient data or invalid parameters.

| Method & Path | Purpose | Query / Body | Status Codes |
|---|---|---|---|
| `GET /api/ml/status` | ML workspace readiness and active models per model family | — | `200` |
| `GET /api/ml/forecast/summary` | Trained sales forecast readiness without triggering training | — | `200`, `404` |
| `POST /api/ml/forecast/train` | Train & chronologically evaluate sales forecast model | `{granularity}` | `200`, `404`, `409`, `422` |
| `GET /api/ml/forecast` | Generate future revenue forecast points & uncertainty bounds | `horizon`, `granularity` | `200`, `404`, `422` |
| `GET /api/ml/forecast/evaluation` | Return sales forecast split methodology & holdout metrics | — | `200`, `404` |
| `GET /api/ml/customers/inactivity-risk` | Rule-based customer inactivity risk tiers & explanations | `reference_date`, `watchlist_days`, `inactivity_risk_days`, `long_inactive_days`, `segment`, `risk_category`, `search`, `limit` | `200`, `404`, `422` |
| `GET /api/ml/anomalies` | Retrieve persisted Isolation Forest anomaly results | `limit` | `200`, `404` |
| `POST /api/ml/anomalies/detect` | Fit Isolation Forest and detect unusual observations | `{granularity, contamination, limit}` | `200`, `404`, `409`, `422` |
| `GET /api/ml/demand/forecast` | Retrieve weekly SKU unit demand predictions & skipped SKUs | `horizon_weeks`, `product_id` | `200`, `404`, `422` |
| `POST /api/ml/demand/train` | Train & evaluate per-SKU weekly demand predictors | — | `200`, `404`, `409`, `422` |
| `GET /api/ml/models` | List registered ML models safely | `active_dataset_only`, `model_name`, `limit` | `200`, `404` |
| `GET /api/ml/models/{model_id}` | Inspect single registered model metadata & metrics | `model_id` (32-char hex UID) | `200`, `404` |


---

## Phase 7 Implemented AI Assistant Endpoints (`/api/ai`)

All AI endpoints execute exclusively on the FastAPI backend using `GroqClient` and active-dataset Python tools.

| Method & Path | Purpose | Request / Query | Status Codes |
|---|---|---|---|
| `GET /api/ai/status` | Sanitized Groq config status, active dataset availability, and 6 specialist agents | — | `200` |
| `POST /api/ai/chat` | Route question to specialist agents, fetch Python evidence, synthesize via Groq, persist turn | `{message, conversation_id?, filters?}` | `200`, `401`, `403`, `404`, `422`, `429`, `502`, `503` |
| `GET /api/ai/conversations` | List persistent conversations ordered newest-first | `limit` (1..100) | `200` |
| `GET /api/ai/conversations/{conversation_id}` | Fetch conversation metadata and ordered message thread | `conversation_id` (32-hex UID) | `200`, `404` |
| `DELETE /api/ai/conversations/{conversation_id}` | Delete conversation and cascade messages | `conversation_id` (32-hex UID) | `200`, `404` |
