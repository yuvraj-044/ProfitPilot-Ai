# System Architecture

## Overview

ProfitPilot AI follows a **modular monolith** architecture for MVP — a single deployable backend service with clean internal boundaries, designed for future decomposition into microservices. The frontend is a Next.js SPA deployed separately.

```mermaid
graph TB
    subgraph "Client Layer"
        UI[Next.js Frontend\nVercel]
    end
    
    subgraph "API Gateway / Edge"
        EDGE[Vercel Edge Functions\nRate Limit, CORS, Auth*]
    end
    
    subgraph "Backend Service (FastAPI)"
        direction TB
        API[FastAPI Application\n/api/v1]
        
        subgraph "Core Modules"
            INGEST[Data Ingestion\nValidation, Mapping, Quality]
            CALC[Calculation Engine\nKPIs, Forecasts, ML Models]
            AGENTS[Agent Orchestrator\n6 Specialist Agents]
            ACTIONS[Action Centre\nCRUD, Workflow, Measurement]
            SIM[Growth Simulator\nScenario Engine]
        end
        
        subgraph "Infrastructure"
            DB[(SQLite\nWAL Mode)]
            GROQ[Groq API Client\nRetry, Timeout, Fallback]
            CACHE[In-Memory Cache\nTTL-based]
        end
    end
    
    subgraph "External Services"
        GROQ_API[Groq API\napi.groq.com/openai/v1]
    end
    
    UI -->|HTTPS| EDGE
    EDGE -->|HTTPS| API
    API --> INGEST
    API --> CALC
    API --> AGENTS
    API --> ACTIONS
    API --> SIM
    AGENTS --> GROQ
    GROQ --> GROQ_API
    API --> DB
    API --> CACHE
    
    classDef mvp fill:#C6F36B,color:#24251F;
    classDef future fill:#F4F0E8,color:#24251F,stroke-dasharray: 5 5;
    class UI,EDGE,API,INGEST,CALC,AGENTS,ACTIONS,SIM,DB,GROQ,CACHE mvp;
```

> **Note**: Auth* — No user authentication in MVP; edge handles rate limiting and CORS only.

---

## Component Architecture

### Backend Module Structure

```
backend/
├── app/
│   ├── main.py                 # FastAPI app factory
│   ├── config.py               # Pydantic Settings (env-based)
│   ├── database.py             # SQLAlchemy engine, session
│   ├── models/                 # SQLAlchemy ORM models
│   ├── schemas/                # Pydantic request/response models
│   ├── api/
│   │   ├── v1/
│   │   │   ├── endpoints/
│   │   │   │   ├── ingestion.py
│   │   │   │   ├── analytics.py
│   │   │   │   ├── agents.py
│   │   │   │   ├── actions.py
│   │   │   │   ├── simulator.py
│   │   │   │   └── chat.py
│   │   │   └── router.py
│   │   └── deps.py             # Dependency injection
│   ├── core/
│   │   ├── ingestion/          # File parsing, validation, mapping
│   │   ├── calculation/        # Pure Python business logic
│   │   │   ├── kpis.py
│   │   │   ├── forecasting.py
│   │   │   ├── customer.py
│   │   │   ├── inventory.py
│   │   │   └── workforce.py
│   │   ├── agents/
│   │   │   ├── orchestrator.py
│   │   │   ├── base.py
│   │   │   ├── revenue.py
│   │   │   ├── customer.py
│   │   │   ├── inventory.py
│   │   │   ├── forecasting.py
│   │   │   ├── workforce.py
│   │   │   └── strategy.py
│   │   ├── actions/
│   │   │   ├── service.py
│   │   │   └── measurement.py
│   │   └── simulator/
│   │       └── engine.py
│   ├── services/
│   │   ├── groq_client.py      # Groq SDK wrapper
│   │   ├── cache.py
│   │   └── export.py
│   └── utils/
│       ├── validators.py
│       └── formatters.py
├── tests/
├── alembic/
├── requirements.txt
└── .env.example
```

### Frontend Module Structure

```
frontend/
├── app/                        # Next.js 14 App Router
│   ├── layout.tsx
│   ├── page.tsx                # Landing / Dashboard
│   ├── globals.css             # Tailwind + design tokens
│   ├── components/
│   │   ├── ui/                 # Base components (Button, Card, Input, etc.)
│   │   ├── charts/             # Recharts wrappers
│   │   ├── dashboard/          # KPI cards, breakdowns, trends
│   │   ├── agents/             # Chat interface, agent panels
│   │   ├── actions/            # Action Centre components
│   │   ├── simulator/          # Growth Simulator UI
│   │   └── ingestion/          # Upload, mapping, quality report
│   ├── hooks/                  # React Query hooks, custom hooks
│   ├── lib/
│   │   ├── api.ts              # Typed API client
│   │   ├── utils.ts
│   │   └── constants.ts
│   ├── types/                  # TypeScript interfaces (mirror Pydantic)
│   └── providers/              # QueryProvider, ThemeProvider
├── public/
├── tailwind.config.ts
├── tsconfig.json
├── package.json
└── .env.example
```

---

## Data Flow Diagrams

### 1. Data Ingestion Flow

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API as Backend API
    participant Ingest as Ingestion Service
    participant DB as SQLite
    
    User->>Frontend: Select file (CSV/Excel)
    Frontend->>API: POST /api/v1/ingestion/upload
    API->>Ingest: parse_file(file)
    Ingest->>Ingest: detect_schema()
    Ingest->>Ingest: validate_rows()
    Ingest-->>API: {mapping, quality_report, preview}
    API-->>Frontend: Mapping review UI
    User->>Frontend: Confirm mapping
    Frontend->>API: POST /api/v1/ingestion/confirm
    API->>Ingest: persist_normalized_data()
    Ingest->>DB: INSERT normalized rows
    Ingest->>DB: INSERT ingestion_record
    API-->>Frontend: {success, dataset_id, stats}
    Frontend-->>User: Dashboard ready
```

### 2. Agent Query Flow

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API as Backend API
    participant Orch as Orchestrator
    participant Agent as Specialist Agent
    participant Tools as Python Tools
    participant Groq as Groq API
    participant DB as SQLite
    
    User->>Frontend: "Why did margin drop?"
    Frontend->>API: POST /api/v1/agents/query
    API->>Orch: route_query(question, context)
    Orch->>Groq: classify_intent(question)
    Groq-->>Orch: {agent: "revenue", tools: [...]}
    Orch->>Agent: execute(question, context)
    Agent->>Tools: query_kpis(filters)
    Tools->>DB: SELECT ...
    DB-->>Tools: Raw data
    Tools-->>Agent: Calculated KPIs
    Agent->>Tools: detect_leaks(params)
    Tools-->>Agent: Leak findings
    Agent->>Groq: generate_response(findings, tools_used)
    Groq-->>Agent: Structured JSON response
    Agent-->>Orch: {finding, evidence, actions, citations}
    Orch-->>API: Formatted response
    API-->>Frontend: {answer, citations, suggested_actions}
    Frontend-->>User: Rendered response + action buttons
```

### 3. Growth Simulator Flow

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API as Backend API
    participant Sim as Simulator Engine
    participant Calc as Calculation Engine
    participant DB as SQLite
    
    User->>Frontend: Adjust slider (Price +5%)
    Frontend->>API: POST /api/v1/simulator/calculate
    API->>Sim: calculate_scenario(params)
    Sim->>DB: Load baseline data
    Sim->>Calc: apply_parameters(baseline, params)
    Calc-->>Sim: Projected KPIs
    Sim-->>API: {baseline, scenario, delta, waterfall}
    API-->>Frontend: Updated charts + KPI cards
    Frontend-->>User: Real-time visual feedback
```

---

## Technology Choices & Rationale

### Backend: FastAPI + Python

| Requirement | Choice | Rationale |
|-------------|--------|-----------|
| API Framework | FastAPI | Auto OpenAPI, type safety, async support, performance |
| Data Processing | Pandas + NumPy | Industry standard; vectorized operations; familiar to analysts |
| ML/Forecasting | Scikit-learn + Prophet | Mature, well-tested; Prophet handles seasonality/holidays natively |
| ORM | SQLAlchemy 2.0 | Async support; type-safe; migration tooling (Alembic) |
| Validation | Pydantic v2 | Runtime validation; serialization; settings management |
| AI Client | Official Groq SDK | First-party; automatic retries; streaming support |

### Frontend: Next.js + React + Tailwind

| Requirement | Choice | Rationale |
|-------------|--------|-----------|
| Framework | Next.js 14 (App Router) | Server components, streaming, Vercel-native, SEO |
| Language | TypeScript | Type safety across API boundary; shared schemas |
| Styling | Tailwind CSS | Design token integration; rapid iteration; small bundle |
| Charts | Recharts | React-native; declarative; good animation support |
| Animation | Framer Motion | Layout animations; gesture support; performant |
| State | TanStack Query | Server state caching; deduping; optimistic updates |

### Database: SQLite → PostgreSQL

| Phase | Database | Migration Path |
|-------|----------|----------------|
| MVP | SQLite (WAL mode) | Zero-config; file-based; sufficient for single workspace |
| Post-MVP | PostgreSQL | SQLAlchemy dialect swap; Alembic migrations compatible |

**SQLite Configuration for MVP:**
```python
# WAL mode for concurrent reads
engine = create_engine(
    "sqlite:///profitpilot.db",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
# PRAGMA journal_mode=WAL;
# PRAGMA synchronous=NORMAL;
# PRAGMA cache_size=-32768;  # 32MB cache
```

---

## API Design Principles

### REST Conventions

| Aspect | Standard |
|--------|----------|
| Versioning | URL prefix: `/api/v1/` |
| Resources | Plural nouns: `/datasets`, `/actions`, `/scenarios` |
| Actions | HTTP verbs: GET, POST, PATCH, DELETE |
| Filtering | Query params: `?status=active&limit=20` |
| Pagination | Cursor-based: `?cursor=abc&limit=50` |
| Errors | RFC 7807 Problem Details |

### Error Response Format

```json
{
  "type": "https://profitpilot.ai/errors/validation-error",
  "title": "Validation Failed",
  "status": 422,
  "detail": "Column mapping incomplete",
  "instance": "/api/v1/ingestion/confirm",
  "errors": [
    {"field": "mapping.customer_id", "message": "Required field not mapped"}
  ]
}
```

### Streaming Endpoints

- Agent chat: `POST /api/v1/agents/stream` → Server-Sent Events (SSE)
- Progress updates: `GET /api/v1/ingestion/{id}/progress` → SSE

---

## Agent Orchestration Architecture

```mermaid
graph LR
    subgraph "Orchestrator"
        CLASSIFY[Intent Classifier\nGroq: few-shot]
        ROUTE[Router\nAgent Registry]
        SYNTHESIZE[Synthesizer\nMulti-agent merge]
    end
    
    subgraph "Specialist Agents"
        REV[Revenue Agent]
        CUST[Customer Agent]
        INV[Inventory Agent]
        FCST[Forecasting Agent]
        WORK[Workforce Agent]
        STRAT[Strategy Agent]
    end
    
    subgraph "Shared Tools (Python)"
        KPI[query_kpis]
        LEAK[detect_leaks]
        SEG[segment_customers]
        LTV[calculate_ltv]
        TURN[analyze_turnover]
        FCST_TOOL[generate_forecast]
        LABOR[analyze_labor_cost]
        SIM[simulate_growth]
    end
    
    CLASSIFY --> ROUTE
    ROUTE --> REV
    ROUTE --> CUST
    ROUTE --> INV
    ROUTE --> FCST
    ROUTE --> WORK
    ROUTE --> STRAT
    
    REV --> KPI
    REV --> LEAK
    CUST --> SEG
    CUST --> LTV
    INV --> TURN
    FCST --> FCST_TOOL
    WORK --> LABOR
    STRAT --> SIM
    
    REV --> SYNTHESIZE
    CUST --> SYNTHESIZE
    INV --> SYNTHESIZE
    FCST --> SYNTHESIZE
    WORK --> SYNTHESIZE
    STRAT --> SYNTHESIZE
```

### Agent Tool Contract

```python
# Every tool follows this protocol
class AgentTool(Protocol):
    name: str
    description: str
    parameters: Type[BaseModel]  # Pydantic model for validation
    returns: Type[BaseModel]     # Structured output
    
    def execute(self, params: BaseModel) -> BaseModel:
        """Pure Python - no LLM calls"""
        ...
```

**Example: Revenue Agent Tools**

| Tool | Parameters | Returns |
|------|------------|---------|
| `query_kpis` | `date_range, group_by[], filters{}` | `KPIResult(revenue, gross_profit, margin_pct, growth_pct, breakdowns[])` |
| `detect_leaks` | `threshold_pct, lookback_days` | `LeakReport(leaks: LeakFinding[])` |
| `analyze_pricing` | `product_ids[], customer_segments[]` | `PricingAnalysis(variance_by_segment, recommended_actions[])` |
| `forecast_revenue` | `horizon_months, scenario_params{}` | `ForecastResult(points[], intervals[], decomposition{})` |

---

## Security Architecture

```mermaid
graph TB
    subgraph "Frontend (Vercel)"
        FE[Next.js App\nNO SECRETS]
    end
    
    subgraph "Backend (Render)"
        direction TB
        API[FastAPI]
        ENV[Environment Variables\nGROQ_API_KEY\nGROQ_MODEL]
        GROQ_CLIENT[Groq Client\nReads from ENV only]
    end
    
    subgraph "External"
        GROQ_API[Groq API]
    end
    
    FE -->|HTTPS\nNo Auth Header| API
    API --> GROQ_CLIENT
    GROQ_CLIENT -->|Bearer GROQ_API_KEY| GROQ_API
    ENV -.->|Injected at runtime| GROQ_CLIENT
    
    classDef secret fill:#E76B4A,color:#F4F0E8;
    class ENV,GROQ_API_KEY secret;
```

### Key Security Controls

| Control | Implementation |
|---------|----------------|
| API Key Isolation | `GROQ_API_KEY` only in backend process env; never in Docker image, never in frontend build |
| Tool Allowlist | Each agent declares `allowed_tools: list[str]`; orchestrator validates before execution |
| Input Validation | Pydantic models on all endpoints; file upload MIME/size/content validation |
| Human Confirmation | `ActionService.execute()` requires `confirmation_token` from frontend |
| Rate Limiting | `slowapi` on FastAPI; per-IP + per-session buckets |
| CORS | `allow_origins=["https://profitpilot.vercel.app"]` only |
| CSP | `Content-Security-Policy: default-src 'self'; script-src 'self' 'nonce-{random}'` |

---

## Deployment Architecture

```mermaid
graph TB
    subgraph "CI/CD Pipeline"
        GH[GitHub Push]
        CI[GitHub Actions\nLint, Test, Build]
    end
    
    subgraph "Frontend - Vercel"
        VERCEL[Vercel\nAuto-deploy on merge to main\nPreview deployments per PR]
    end
    
    subgraph "Backend - Render"
        RENDER[Render Web Service\nDocker-based\nAuto-deploy on merge to main]
        SQLITE[(SQLite Volume\nPersistent Disk)]
    end
    
    subgraph "External"
        GROQ[Groq API]
    end
    
    GH --> CI
    CI -->|Frontend build| VERCEL
    CI -->|Docker image| RENDER
    RENDER --> SQLITE
    RENDER -->|HTTPS| GROQ
    VERCEL -->|HTTPS| RENDER
    
    classDef prod fill:#C6F36B,color:#24251F;
    class VERCEL,RENDER,SQLITE prod;
```

### Environment Variables

**Backend (Render)**
```bash
# Required
GROQ_API_KEY=gsk_...
GROQ_MODEL=llama-3.1-70b-versatile
DATABASE_URL=sqlite+aiosqlite:///data/profitpilot.db

# Optional
GROQ_TIMEOUT_SECONDS=30
GROQ_MAX_RETRIES=3
CACHE_TTL_SECONDS=300
RATE_LIMIT_PER_MINUTE=60
LOG_LEVEL=INFO
```

**Frontend (Vercel)**
```bash
NEXT_PUBLIC_API_URL=https://profitpilot-api.onrender.com
NEXT_PUBLIC_APP_NAME=ProfitPilot AI
```

---

## Observability

### Logging Structure

```json
{
  "timestamp": "2026-12-08T10:30:45.123Z",
  "level": "INFO",
  "logger": "app.agents.revenue",
  "trace_id": "abc123",
  "span_id": "def456",
  "message": "Leak detection completed",
  "context": {
    "dataset_id": "ds_001",
    "leaks_found": 3,
    "duration_ms": 145
  }
}
```

### Metrics (Prometheus format)

| Metric | Type | Description |
|--------|------|-------------|
| `http_requests_total` | Counter | Requests by method, path, status |
| `http_request_duration_seconds` | Histogram | Latency by endpoint |
| `agent_query_duration_seconds` | Histogram | Per-agent latency |
| `groq_api_calls_total` | Counter | By model, status (success/rate_limit/error) |
| `calculation_duration_seconds` | Histogram | By calculation type |
| `ingestion_rows_processed` | Counter | By dataset type, status |
| `active_scenarios` | Gauge | Current simulator sessions |

### Health Checks

| Endpoint | Checks |
|----------|--------|
| `GET /health` | Liveness: process alive |
| `GET /health/ready` | Readiness: DB connected, Groq reachable, cache warm |

---

## Scalability Considerations (Post-MVP)

| Bottleneck | Current Limit | Mitigation |
|------------|---------------|------------|
| SQLite writes | Single writer | Migrate to PostgreSQL; connection pooling |
| In-memory cache | Single instance | Redis cluster |
| Groq API rate limits | 30k tokens/min (varies) | Request queuing; model tiering; caching |
| Forecast computation | Single-threaded | Job queue (Celery + Redis); async results |
| File upload size | 50MB | Chunked uploads; background processing |
| Concurrent users | ~10 | Horizontal scaling; stateless backend |

---

## Architecture Decision Records (ADRs)

| ADR | Title | Status |
|-----|-------|--------|
| 001 | Use Groq as exclusive LLM provider | Accepted |
| 002 | Python for all calculations; LLM for reasoning only | Accepted |
| 003 | SQLite for MVP; PostgreSQL-compatible schema | Accepted |
| 004 | No authentication in MVP | Accepted |
| 005 | FastAPI + Next.js (App Router) | Accepted |
| 006 | Agent tool calling with structured outputs | Accepted |
| 007 | Single-workspace, localStorage session | Accepted |
| 008 | Vercel + Render deployment | Accepted |

*Full ADRs maintained in `architecture/adrs/` (future).*


---

## Phase 5 Implemented Analytics Architecture

- **Analytics Pipeline (`backend/app/analytics/`)**:
  - `ActiveDatasetService.load_active_dataset(db)` retrieves the single active SQLite-registered dataset without independent disk scanning.
  - `preparation.py` copies raw DataFrames, checks required columns (`MissingRequiredColumnsError`), parses `order_date` and numeric columns without silent zero-imputation, and preserves literal `"None"` in `marketing_campaign`.
  - `filters.py` validates filter bounds/domains against active dataset values (`InvalidFilterError`) and reports explicit exclusions.
  - Domain calculators (`metrics.py`, `sales.py`, `finance.py`, `products.py`, `regions.py`, `customers.py`, `inventory.py`, `operations.py`, `insights.py`) execute pure Python/Pandas/NumPy math and return JSON-safe primitives (`formatting.py`).
  - `engine.py` (`BusinessAnalyticsEngine`) wraps all responses in a consistent envelope (`dataset_id`, `dataset_name`, `generated_at`, `applied_filters`, `filtered_row_count`, `source_row_count`, `warnings`, `methodology`).
- **Frontend Analytics Layer**:
  - Shared `AnalyticsFilterProvider` (`frontend/hooks/useAnalyticsFilters.tsx`) synchronizes filter selections across views and resets automatically when the active dataset changes.
  - Typed methods in `frontend/lib/api.ts` and `frontend/types/api.ts` connect all 5 dashboard views directly to FastAPI `/api/analytics/*` routes.


---

## Phase 6 Implemented Machine Learning Architecture

- **ML Package (`backend/app/ml/`)**:
  - `preprocessing.py`: Required column checks via `prepare_analytics_dataframe`, minimum sample validation (`InsufficientDataError`), parameter bounds (`InvalidMLRequestError`), and concurrency error (`DuplicateTrainingJobError`).
  - `feature_engineering.py`: Continuous calendar series builder (`build_sales_series`, `build_sku_weekly_series`) and `.shift(1)` causal lag/rolling feature engineering preventing future-data leakage.
  - `forecasting.py`: Chronological 80/20 holdout evaluation comparing `RandomForestRegressor` (wrapped in a `SimpleImputer` `Pipeline`) against `PreviousPeriodBaseline` and `MovingAverageBaseline`; automatically selects `RandomForestRegressor` only if holdout RMSE improves on baselines. Uncertainty bounds use `+/-1.96 * holdout_residual_std * sqrt(step)` clamped >= 0.
  - `customer_risk.py`: Rule-based inactivity indicators informed by empirical inter-purchase gap percentiles (`p50`, `p75`, `p90`) relative to dataset `reference_date` (never claims supervised churn prediction without churn labels).
  - `anomaly_detection.py`: Unsupervised `IsolationForest(random_state=42)` wrapped in `SimpleImputer + StandardScaler` `Pipeline` over strictly numeric business metrics (`transaction` or `daily` granularity), excluding raw identifiers and explaining outliers via feature deviations.
  - `demand_prediction.py`: Per-SKU weekly demand forecasting evaluating `RandomForestRegressor` vs 4-week moving average baseline on chronological holdout, skipping sparse SKUs (`< 12` active weeks or `< 20` timeline weeks) cleanly.
  - `evaluation.py`: Reusable regression (`MAE`, `MSE`, `RMSE`, variance-guarded `R²`, zero-guarded `MAPE`), classification (ready for future labelled data), and descriptive anomaly validation.
  - `model_registry.py` & `model_service.py`: `MLModelRecord` (`ml_models` table in SQLite) paired with atomic server-controlled `.joblib` artifacts inside `settings.resolved_model_dir` (never exposes filesystem paths) and per-`(dataset_id, model_name)` concurrency locks.


---

## Phase 7 Implemented Multi-Agent & Conversation Persistence Layer

- **SQLAlchemy Models (`backend/app/models/conversation.py`)**: `Conversation` (`conversation_uid`, `title`, `dataset_id`, `dataset_name_snapshot`, timestamps) and `ConversationMessage` (`message_uid`, `role`, `content`, `intent`, `agents_used_json`, `structured_payload_json`, `created_at`) — never stores system prompts or API keys.
- **Orchestration & Safety (`backend/app/agents/`)**: Modular orchestrator, deterministic domain router, allowlisted read-only Phase 5/6 tool wrappers (`tools/analytics_tools.py`, `tools/ml_tools.py`, `tools/tool_registry.py`), prompt-injection guardrails (`safety.py`), strict Pydantic response parser (`response_parser.py`), and `ConversationManager`.
- **Frontend Assistant (`frontend/features/assistant/AssistantView.tsx`)**: Connected to `/api/ai/*` with persistent conversation list, 8 starter prompts, live Groq readiness status, grounded evidence & sources panels, human-approval recommendation cards, and limitations disclosure.
