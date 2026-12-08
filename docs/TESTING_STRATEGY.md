# Testing Strategy

## Overview

Comprehensive testing approach ensuring calculation accuracy, agent reliability, and user-facing quality. Follows the **Test Pyramid**: many fast unit tests, fewer integration tests, minimal E2E tests.

---

## Test Pyramid

```
                    ┌─────────────┐
                    │   E2E (5%)  │  Playwright: Critical user journeys
                    ├─────────────┤
                ┌───│ Integration │───┐
                │   │  (25%)      │   │  API contracts, DB, Agent flows, Groq mocking
                │   ├─────────────┤   │
                │   │   Unit (70%)│   │  Pure functions, calculations, validators, tools
                └───┴─────────────┴───┘
```

### Target Coverage

| Layer | Coverage Target | Tools |
|-------|----------------|-------|
| Unit (Backend) | ≥ 85% | pytest, hypothesis |
| Unit (Frontend) | ≥ 80% | vitest, React Testing Library |
| Integration (Backend) | ≥ 70% | pytest, testcontainers (PostgreSQL) |
| Integration (Frontend) | ≥ 60% | MSW, React Testing Library |
| E2E | 10 critical paths | Playwright |
| Contract | 100% of OpenAPI | schemathesis, pact |

---

## Backend Testing

### 1. Unit Tests — Calculation Engine (Critical)

**Location**: `backend/tests/unit/calculation/`

```python
# test_kpis.py
import pytest
from app.core.calculation.kpis import calculate_kpis
from app.schemas.analytics import KPIResult

class TestKPICalculations:
    """Every KPI must match spreadsheet ground truth."""
    
    @pytest.fixture
    def sample_sales(self):
        # 100 rows matching demo dataset
        return load_fixture("sales_demo.parquet")
    
    def test_revenue_calculation(self, sample_sales):
        result = calculate_kpis(sample_sales, date_range=...)
        # Verified against Excel: =SUMIFS(net_revenue)
        assert result.revenue == pytest.approx(12_500_000, rel=1e-4)
    
    def test_gross_margin_pct(self, sample_sales):
        result = calculate_kpis(sample_sales, ...)
        # Verified: =SUM(gross_profit)/SUM(revenue)
        assert result.gross_margin_pct == pytest.approx(42.5, abs=0.01)
    
    def test_growth_pct_mom(self, sample_sales):
        result = calculate_kpis(sample_sales, granularity="monthly")
        # Verified: =(this_month-prior_month)/prior_month
        assert result.series[1].growth_pct == pytest.approx(12.5, abs=0.1)

# Property-based testing for edge cases
from hypothesis import given, strategies as st

@given(st.lists(st.floats(min_value=0, max_value=1e6), min_size=1))
def test_revenue_non_negative(amounts):
    assert calculate_revenue(amounts) >= 0

@given(st.integers(1, 100), st.floats(0, 100))
def test_margin_bounds(quantity, price):
    margin = calculate_margin(quantity, price, cost=price*0.6)
    assert 0 <= margin <= 100
```

**Key Calculation Modules to Test**:
- `kpis.py` — Revenue, profit, margins, growth
- `customer.py` — RFM, LTV, CAC, churn scoring
- `inventory.py` — Turns, DOH, GMROI, ABC
- `workforce.py` — Labor %, productivity, overtime
- `forecasting.py` — Prophet wrapper, backtest metrics
- `simulator.py` — Scenario math, waterfall, sensitivity

### 2. Unit Tests — Ingestion & Validation

**Location**: `backend/tests/unit/ingestion/`

```python
# test_schema_detection.py
def test_csv_delimiter_detection():
    assert detect_delimiter("a,b,c\n1,2,3") == ","
    assert detect_delimiter("a;b;c\n1;2;3") == ";"
    assert detect_delimiter("a\tb\tc\n1\t2\t3") == "\t"

def test_encoding_detection():
    utf8_bytes = "café".encode("utf-8")
    latin1_bytes = "café".encode("latin-1")
    assert detect_encoding(utf8_bytes) == "utf-8"
    assert detect_encoding(latin1_bytes) == "latin-1"

# test_column_mapping.py
def test_fuzzy_column_matching():
    source = ["Transaction Date", "Txn ID", "Cust ID", "Prod", "Qty", "Unit Price"]
    canonical = ["date", "transaction_id", "customer_id", "product_id", "quantity", "unit_price"]
    mapping = fuzzy_match_columns(source, canonical)
    assert mapping["Transaction Date"] == "date"
    assert mapping["Txn ID"] == "transaction_id"
    # Low confidence should be flagged
    assert mapping.confidence["Prod"] < 0.8
```

### 3. Unit Tests — Agent Tools

**Location**: `backend/tests/unit/agents/tools/`

```python
# test_revenue_tools.py
@pytest.mark.asyncio
async def test_query_kpis_tool(db_session, sample_data):
    tool = QueryKPIsTool(db_session)
    params = QueryKPIsParams(date_range=..., group_by=["channel"])
    result = await tool.execute(params)
    
    assert isinstance(result, KPIResult)
    assert result.revenue > 0
    assert len(result.breakdowns) == 3  # Online, Retail, Wholesale

@pytest.mark.asyncio
async def test_detect_leaks_tool_returns_structured(db_session, sample_data):
    tool = DetectLeaksTool(db_session)
    result = await tool.execute(DetectLeaksParams(discount_threshold=20))
    
    assert isinstance(result, LeakReport)
    assert all(hasattr(leak, 'impact_usd') for leak in result.leaks)
    assert all(leak.confidence <= 1.0 for leak in result.leaks)
```

### 4. Integration Tests — API Endpoints

**Location**: `backend/tests/integration/api/`

```python
# test_ingestion_api.py
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_upload_csv_returns_mapping_review(async_client: AsyncClient, sample_csv):
    response = await async_client.post(
        "/api/v1/ingestion/upload",
        files={"file": ("sales.csv", sample_csv, "text/csv")},
        data={"dataset_type": "sales", "name": "Test"}
    )
    assert response.status_code == 202
    data = response.json()
    assert "ingestion_id" in data
    assert data["status"] == "processing"

@pytest.mark.asyncio
async def test_full_ingestion_flow(async_client, sample_csv):
    # Upload
    upload = await async_client.post(...)
    ingestion_id = upload.json()["ingestion_id"]
    
    # Get mapping
    mapping = await async_client.get(f"/api/v1/ingestion/{ingestion_id}/mapping")
    assert mapping.json()["missing_required"] == []
    
    # Confirm
    confirm = await async_client.post(
        f"/api/v1/ingestion/{ingestion_id}/confirm",
        json={"column_mapping": mapping.json()["detected_columns"]}
    )
    assert confirm.status_code == 200
    assert confirm.json()["success"] is True
    
    # Verify data in DB
    kpis = await async_client.get("/api/v1/analytics/kpis")
    assert kpis.json()["kpis"]["revenue"]["value"] > 0
```

### 5. Integration Tests — Agent Flows

**Location**: `backend/tests/integration/agents/`

```python
# test_orchestrator.py
@pytest.mark.asyncio
async def test_revenue_query_routes_to_revenue_agent(orchestrator, mock_groq):
    # Mock Groq to return predictable classification
    mock_groq.classify.return_value = {"agent": "revenue", "confidence": 0.95}
    
    response = await orchestrator.process_query(
        "Why did margin drop last month?",
        session_context
    )
    
    assert response.primary_agent == "revenue"
    assert len(response.agent_responses) == 1
    assert response.agent_responses[0].agent == "revenue"

@pytest.mark.asyncio
async def test_multi_agent_synthesis(orchestrator, mock_groq):
    mock_groq.classify.return_value = {"agents": ["revenue", "inventory"]}
    
    response = await orchestrator.process_query(
        "Show me margin and inventory issues",
        session_context
    )
    
    assert set(r.agent for r in response.agent_responses) == {"revenue", "inventory"}
    assert "margin" in response.synthesized_answer.lower()
    assert "inventory" in response.synthesized_answer.lower()

# test_structured_output_validation.py
@pytest.mark.asyncio
async def test_agent_response_validates_against_schema(revenue_agent, sample_data):
    response = await revenue_agent.execute("Test query", context)
    
    # Pydantic validation happens automatically
    assert isinstance(response, AgentResponse)
    assert response.confidence_score >= 0
    assert response.confidence_score <= 1
    assert all(isinstance(a, RecommendedAction) for a in response.recommended_actions)
    assert all(hasattr(e, 'citation_id') for e in response.evidence)
```

### 6. Groq Mocking Strategy

```python
# conftest.py
import pytest
from unittest.mock import AsyncMock
from app.services.groq_client import GroqClient

class MockGroqClient:
    def __init__(self):
        self.chat_completion = AsyncMock()
        self.structured_completion = AsyncMock()
        self.classify = AsyncMock()
    
    def set_classification(self, agent: str, confidence: float = 0.9):
        self.classify.return_value = {"agent": agent, "confidence": confidence}
    
    def set_tool_calls(self, calls: list[dict]):
        self.chat_completion.return_value.choices[0].message.tool_calls = calls
    
    def set_response(self, content: str):
        self.chat_completion.return_value.choices[0].message.content = content

@pytest.fixture
def mock_groq():
    return MockGroqClient()

@pytest.fixture(autouse=True)
def override_groq_client(mock_groq, monkeypatch):
    monkeypatch.setattr("app.services.groq_client.groq_client", mock_groq)
```

---

## Frontend Testing

### 1. Unit Tests — Components

**Location**: `frontend/tests/unit/components/`

```typescript
// KPICard.test.tsx
import { render, screen } from '@testing-library/react';
import { KPICard } from '@/components/dashboard/KPICard';

describe('KPICard', () => {
  it('renders value with unit and trend', () => {
    render(<KPICard label="Revenue" value={1250000} unit="$" trend={{ value: 12.5, period: "MoM" }} />);
    
    expect(screen.getByText('Revenue')).toBeInTheDocument();
    expect(screen.getByText('$1.25M')).toBeInTheDocument();
    expect(screen.getByText('+12.5% MoM')).toHaveClass('text-signal'); // green
  });
  
  it('shows negative trend in alert color', () => {
    render(<KPICard label="Margin" value={42.5} unit="%" trend={{ value: -1.2, period: "MoM" }} />);
    expect(screen.getByText('-1.2% MoM')).toHaveClass('text-alert');
  });
  
  it('applies tabular numerals to value', () => {
    render(<KPICard value={1234567} />);
    const value = screen.getByText(/1,234,567/);
    expect(value).toHaveStyle('font-variant-numeric: tabular-nums');
  });
});
```

### 2. Unit Tests — Hooks

**Location**: `frontend/tests/unit/hooks/`

```typescript
// useAnalytics.test.ts
import { renderHook, waitFor } from '@testing-library/react';
import { useAnalytics } from '@/hooks/useAnalytics';
import { server } from '../mocks/server';
import { http, HttpResponse } from 'msw';

beforeAll(() => server.listen());
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

it('fetches and caches KPIs', async () => {
  server.use(
    http.get('/api/v1/analytics/kpis', () => HttpResponse.json({
      kpis: { revenue: { value: 1000000, growth_pct: 10 } }
    }))
  );
  
  const { result } = renderHook(() => useAnalytics());
  
  await waitFor(() => expect(result.current.kpis).toBeDefined());
  expect(result.current.kpis?.revenue.value).toBe(1000000);
  
  // Second call uses cache
  const { result: result2 } = renderHook(() => useAnalytics());
  expect(result2.current.kpis).toBeDefined(); // Instant from cache
});
```

### 3. Integration Tests — Pages

**Location**: `frontend/tests/integration/pages/`

```typescript
// DashboardPage.test.tsx
import { render, screen, waitFor } from '@testing-library/react';
import { DashboardPage } from '@/app/dashboard/page';
import { server } from '@/tests/mocks/server';

it('loads dashboard with KPIs after data upload', async () => {
  // Mock: no data initially
  server.use(
    http.get('/api/v1/analytics/kpis', () => HttpResponse.json({
      kpis: { revenue: { value: 0 } }
    }))
  );
  
  render(<DashboardPage />);
  expect(screen.getByText('No data yet')).toBeInTheDocument();
  
  // Simulate upload completion → refetch
  server.use(
    http.get('/api/v1/analytics/kpis', () => HttpResponse.json({
      kpis: { revenue: { value: 1250000, growth_pct: 12.5 } }
    }))
  );
  
  // Trigger refetch (via React Query invalidation)
  // ...
  
  await waitFor(() => {
    expect(screen.getByText('$1.25M')).toBeInTheDocument();
  });
});
```

### 4. Visual Regression (Chromatic/Storybook)

```typescript
// KPICard.stories.tsx
import type { Meta, StoryObj } from '@storybook/react';
import { KPICard } from './KPICard';

const meta: Meta<typeof KPICard> = {
  title: 'Dashboard/KPICard',
  component: KPICard,
  tags: ['autodocs'],
};

export default meta;

export const Positive: StoryObj = {
  args: { label: 'Revenue', value: 1250000, unit: '$', trend: { value: 12.5, period: 'MoM' } },
};

export const Negative: StoryObj = {
  args: { label: 'Margin', value: 42.5, unit: '%', trend: { value: -1.2, period: 'MoM' } },
};

export const Warning: StoryObj = {
  args: { label: 'Churn Risk', value: 78, unit: '%', status: 'warning' },
};
```

---

## E2E Tests (Playwright)

**Location**: `e2e/`

```typescript
// e2e/critical-paths.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Critical User Journeys', () => {
  test('Demo data → Dashboard → AI Question → Action → Simulator', async ({ page }) => {
    // 1. Load demo data
    await page.goto('/');
    await page.click('button:has-text("Try with Demo Data")');
    await expect(page.locator('[data-testid="kpi-revenue"]')).toContainText('$1.25M');
    
    // 2. Ask AI Copilot
    await page.fill('[data-testid="chat-input"]', 'Why did margin drop last month?');
    await page.press('[data-testid="chat-input"]', 'Enter');
    await expect(page.locator('[data-testid="agent-response"]')).toContainText('margin dropped');
    
    // 3. Create action from recommendation
    await page.click('button:has-text("Create Action")');
    await page.fill('[name="due_date"]', '2027-01-15');
    await page.click('button:has-text("Save Action")');
    await expect(page.locator('[data-testid="action-list"]')).toContainText('margin');
    
    // 4. Open Growth Simulator
    await page.click('nav a:has-text("Simulator")');
    await page.locator('[data-testid="lever-price"]').fill('5');
    await expect(page.locator('[data-testid="projected-net-profit"]')).toContainText('$2.16M');
  });
  
  test('Custom CSV upload → mapping → dashboard', async ({ page }) => {
    await page.goto('/upload');
    await page.setInputFiles('input[type="file"]', 'fixtures/sales_sample.csv');
    await expect(page.locator('[data-testid="mapping-review"]')).toBeVisible();
    
    // Verify mapping
    await page.click('button:has-text("Confirm & Import")');
    await expect(page.locator('[data-testid="quality-report"]')).toBeVisible();
    
    await page.click('button:has-text("View Dashboard")');
    await expect(page.locator('[data-testid="kpi-revenue"]')).not.toContainText('$0');
  });
});
```

**Critical Paths to Cover** (10 total):
1. Demo data → full dashboard
2. Custom CSV upload → mapping → dashboard
3. AI Copilot question → structured answer → action creation
4. Revenue leakage view → create action → measure impact
5. Customer intelligence → churn risk → win-back action
6. Inventory alerts → reorder action
7. Growth Simulator → 3 scenarios → save → compare
8. Conversation history → resume session
9. Responsive: mobile dashboard + chat
10. Error states: Groq down → degraded mode banner

---

## Contract Testing

### OpenAPI Schema Validation

```python
# tests/contract/test_openapi.py
import schemathesis
from fastapi.testclient import TestClient
from app.main import app

schema = schemathesis.from_path("/api/v1/openapi.json", app=app)

@schema.parametrize()
def test_api_conforms_to_schema(case):
    case.call_and_validate(client=TestClient(app))
```

### Consumer-Driven Contracts (Future)

```yaml
# pacts/frontend-api.yaml
consumer: "profitpilot-frontend"
provider: "profitpilot-api"
interactions:
  - description: "Get executive KPIs"
    request:
      method: GET
      path: /api/v1/analytics/kpis
      query: granularity=monthly
    response:
      status: 200
      body:
        kpis:
          revenue:
            value: 1250000
            growth_pct: 12.5
```

---

## Test Data Management

### Fixtures

```
backend/tests/fixtures/
├── sales_demo.parquet      # 15k rows, known KPIs
├── customers_demo.parquet  # 3.5k rows
├── inventory_demo.parquet  # 800 rows
├── workforce_demo.parquet  # 12k rows
├── finance_demo.parquet    # 2.4k rows
├── edge_cases/
│   ├── empty.csv
│   ├── missing_headers.csv
│   ├── mixed_types.csv
│   └── huge_numbers.csv
└── expected_outputs/
    ├── kpis_demo.json
    ├── leakage_demo.json
    └── customer_intel_demo.json
```

### Ground Truth Validation

```python
# tests/validation/ground_truth.py
"""Validate all calculations against pre-computed spreadsheet values."""

GROUND_TRUTH = {
    "demo_dataset": {
        "kpis": {
            "revenue": 12_500_000.00,
            "gross_profit": 5_312_500.00,
            "gross_margin_pct": 42.5,
            "net_profit": 1_875_000.00,
            "net_margin_pct": 15.0,
        },
        "leakage": {
            "total_annual_impact": 412_500.00,
            "leak_count": 4,
        },
        "customer": {
            "total_customers": 3_500,
            "champions_count": 120,
            "at_risk_high_value": 15,
        }
    }
}

def assert_calculation_matches_ground_truth(actual: dict, dataset: str, section: str):
    expected = GROUND_TRUTH[dataset][section]
    for key, expected_value in expected.items():
        if isinstance(expected_value, float):
            assert actual[key] == pytest.approx(expected_value, rel=1e-4), \
                f"{section}.{key}: got {actual[key]}, expected {expected_value}"
        else:
            assert actual[key] == expected_value, \
                f"{section}.{key}: got {actual[key]}, expected {expected_value}"
```

---

## CI/CD Integration

### GitHub Actions Workflow

```yaml
# .github/workflows/test.yml
name: Test

on: [push, pull_request]

jobs:
  backend-unit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.11' }
      - run: pip install -r backend/requirements-test.txt
      - run: pytest backend/tests/unit -v --cov=app --cov-fail-under=85
      - uses: codecov/codecov-action@v3

  backend-integration:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env: { POSTGRES_PASSWORD: test }
        ports: [5432:5432]
        options: >-
          --health-cmd "pg_isready"
          --health-interval 10s
    steps:
      - uses: actions/checkout@v4
      - run: pytest backend/tests/integration -v --cov=app --cov-fail-under=70

  frontend-unit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'npm' }
      - run: cd frontend && npm ci
      - run: cd frontend && npm run test:unit -- --coverage

  frontend-e2e:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
      - run: cd frontend && npm ci && npx playwright install --with-deps
      - run: cd frontend && npm run build && npm run preview &
      - run: cd frontend && npx playwright test e2e/critical-paths.spec.ts

  contract:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pytest backend/tests/contract -v
```

---

## Test Execution Commands

```bash
# Backend
cd backend
pytest tests/unit -v --cov=app                    # Unit only
pytest tests/integration -v                        # Integration only
pytest tests/ -k "not slow"                        # Skip slow tests
pytest tests/validation/ground_truth.py -v         # Accuracy validation

# Frontend
cd frontend
npm run test:unit                                  # Unit + hooks
npm run test:integration                           # Page integration
npm run test:e2e                                   # Playwright
npm run test:visual                                # Chromatic

# All
make test                                          # Runs all suites
```

---

## Quality Gates (Merge Blockers)

| Gate | Threshold | Enforced In |
|------|-----------|-------------|
| Backend unit coverage | ≥ 85% | CI |
| Frontend unit coverage | ≥ 80% | CI |
| Calculation accuracy | 100% match ground truth | CI + pre-commit |
| API contract validity | 100% endpoints | CI |
| E2E critical paths | 10/10 passing | CI |
| No critical vulnerabilities | 0 | Dependabot + CI |
| TypeScript strict mode | 0 errors | CI |
| Ruff/ESLint | 0 errors | CI + pre-commit |

---

## Monitoring Test Health

| Metric | Target | Alert If |
|--------|--------|----------|
| Test suite duration (backend) | < 3 min | > 5 min |
| Test suite duration (frontend) | < 5 min | > 8 min |
| Flaky test rate | 0% | > 1% |
| Coverage trend | Stable/increasing | Decreasing 2+ runs |
| E2E pass rate | 100% | < 100% |


---

## Phase 4 Implemented Test Suite (`backend/tests/`)

Phase 4 backend tests run against isolated `tmp_path` SQLite databases and temporary upload directories (zero production DB usage, zero real Groq calls):

- `test_health_and_db.py`: App startup, `/api/health`, `/api/health/groq` secret isolation, SQLite connection, `Dataset` ORM persistence.
- `test_groq_client.py`: Mocked `AsyncGroq` error translation (missing key/model, invalid key, rate limit, unavailable model, timeouts/network errors, tool-guard).
- `test_datasets.py`: Sample CSV existence, missing-CSV error reporting, `"None"` preservation in `marketing_campaign`, numeric/date validation, bounded sample preview, idempotent registration.
- `test_dataset_management.py`: Multipart CSV upload, Unicode & path-traversal filename sanitization, invalid extension rejection, empty/malformed/binary CSV rejection, oversized upload (`413`), dataset listing & pagination, column profiling, missing value & duplicate row detection, retail formula consistency & integrity totals check, atomic active dataset switching, `ActiveDatasetService` error handling, safe deletion (preserving sample CSV on disk), invalid dataset ID (`404`/`422`), storage failure & DB rollback cleanup.


---

## Phase 4 Implemented Backend & Frontend Test Execution

### Backend Suite (`backend/tests/`, 36 tests)
- `tests/test_health_and_db.py`: App startup, `/api/health`, `/api/health/groq` secret isolation, SQLite init, `Dataset` ORM persistence.
- `tests/test_groq_client.py`: Mocked `AsyncGroq` unit tests for missing/partial config, tool-calling guard, auth/rate-limit/model/network errors.
- `tests/test_datasets.py`: Sample CSV existence, missing-file error reporting, schema/numeric/date validation, `"None"` preservation, bounded preview, idempotent registration.
- `tests/test_dataset_management.py`: Multipart CSV upload + Unicode filename sanitization, invalid extension rejection, empty CSV rejection, malformed/binary CSV rejection, oversized upload (`413`), dataset listing & pagination, column profiling, duplicate row detection, dynamic retail formula totals check, transactional active dataset switching, `ActiveDatasetService`, safe deletion (preserving sample CSV), invalid ID (`404`/`422`), storage failure rollback & DB error file cleanup.

Run locally:
```bash
cd backend && ./venv/bin/pytest -v && ruff check app tests
cd frontend && npm run lint && npm run typecheck && npm run build
```


---

## Phase 5 Analytics Verification Suite

- `backend/tests/test_analytics_unit.py`: Deterministic unit tests against controlled synthetic DataFrames covering KPI formulas, half-vs-half and equal-length period comparisons, `"None"` campaign filter preservation, blank-vs-zero non-imputation, customer repeat counting (`nunique(order_id) > 1`), inventory same-date tie reporting, operations missing-hours exclusion, configurable insight thresholds, and `MissingRequiredColumnsError`.
- `backend/tests/test_analytics_api.py`: FastAPI `TestClient` integration tests verifying `404` without active dataset, `200` across all 20 `/api/analytics/*` endpoints against the bundled sample CSV with exact arithmetic reconciliation (`3485772.60` revenue, `1911525.00` COGS, `1574247.60` gross profit, `70192.72` shipping, `59978.28` OpEx, `1444076.60` net profit, `307640.40` discounts), `"None"` filter (`684` rows), empty filtered range (`0` rows, `200`), invalid filters (`422`), and arbitrary CSV missing required columns (`422`).


---

## Phase 6 Machine Learning Verification Suite (`backend/tests/`)

- `backend/tests/test_ml_unit.py`:
  - Sales forecasting: continuous calendar aggregation, causal `.shift(1)` non-leakage invariance test (mutating future row leaves prior features identical), chronological holdout evaluation, zero-actual MAPE suppression, insufficient history (`InsufficientDataError`), invalid horizon (`InvalidMLRequestError`), single-year seasonality warning.
  - Customer inactivity risk: recency relative to `reference_date`, exclusion tracking for blank `customer_id` and invalid `order_date`, percentile-informed vs fallback thresholds, invalid threshold ordering rejection (`InvalidMLRequestError`).
  - Anomaly detection: synthetic outlier detection on controlled orders, missing feature exclusion, minimum sample enforcement, reproducible results with `random_state=42`, absence of supervised accuracy metrics.
  - Demand prediction: per-SKU weekly aggregation, sufficient vs sparse SKU separation, chronological holdout evaluation.
  - Model registry: SQLite `MLModelRecord` persistence, atomic `joblib` write/load, path-exposure prevention, missing artifact error (`ModelArtifactError`), path-traversal rejection (`ModelNotFoundError`).
- `backend/tests/test_ml_api.py`:
  - Full integration test of all 12 `/api/ml/*` endpoints with active sample dataset (`1,500` rows), missing-dataset `404` behavior, invalid parameter `422` behavior, and small uploaded CSV failure logging (`status="failed"` persisted in registry).


---

## Phase 7 Groq Multi-Agent Verification Suite (`backend/tests/`)

- `backend/tests/test_ai_agents.py` (all tests mock `AsyncGroq` cleanly with zero live/paid LLM requests):
  - Domain routing unit tests across finance, sales, customer inactivity, inventory reorder, profit diagnosis, and executive growth strategy.
  - Tool allowlist enforcement (`UnauthorizedToolError`) and unexpected argument rejection (`InvalidToolArgumentsError`).
  - Prompt-injection, SQL/code-execution probe, and length limit (`> 2000` chars) rejection (`422` without invoking Groq) plus `<UNTRUSTED_BUSINESS_DATA>` tag sanitization.
  - `GET /api/ai/status`, `503` on missing `GROQ_API_KEY`, `404` when no active dataset is loaded, and graceful untrained-ML tool responses (`trained=False`).
  - Grounded Python `evidence` reconciliation (`1444076.60` Net Profit), `requires_human_approval` flag, secret non-exposure, multi-turn conversation persistence, isolated conversation threads (`conv_a` vs `conv_b`), delete + `404` handling.
  - Groq error translation (`RateLimitError -> 429`, `APITimeoutError -> 503`, malformed non-JSON LLM output -> `502`).
