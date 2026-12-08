# AI Agent Design

## Overview

ProfitPilot AI employs a **central orchestrator + specialist agents** architecture. The orchestrator handles intent classification, context management, and response synthesis. Six specialist agents each own a business domain and expose typed Python tools. The LLM (via Groq) handles natural language understanding, tool selection, and explanation generation — **never financial calculations**.

```mermaid
graph TB
    subgraph "User Interface"
        CHAT[AI Copilot Chat]
        DASH[Dashboard Context]
    end
    
    subgraph "Orchestration Layer"
        ORCH[Central Orchestrator]
        CTX[Context Manager\nWorkspace Summary + Conversation History]
        CLASS[Intent Classifier\nFew-shot Groq]
        SYNTH[Response Synthesizer\nMulti-agent merge]
    end
    
    subgraph "Specialist Agents"
        REV[Revenue Intelligence Agent]
        CUST[Customer Intelligence Agent]
        INV[Inventory Intelligence Agent]
        FCST[Forecasting Agent]
        WORK[Workforce Intelligence Agent]
        STRAT[Business Strategy Agent]
    end
    
    subgraph "Tool Layer (Pure Python)"
        TOOLS[Typed Tool Functions\nValidation + Calculation + Data Access]
    end
    
    subgraph "External"
        GROQ[Groq API\nChat Completions]
    end
    
    CHAT --> ORCH
    DASH --> CTX
    ORCH --> CLASS
    CLASS --> ORCH
    ORCH --> REV
    ORCH --> CUST
    ORCH --> INV
    ORCH --> FCST
    ORCH --> WORK
    ORCH --> STRAT
    REV --> TOOLS
    CUST --> TOOLS
    INV --> TOOLS
    FCST --> TOOLS
    WORK --> TOOLS
    STRAT --> TOOLS
    ORCH --> SYNTH
    SYNTH --> GROQ
    CLASS --> GROQ
    REV --> GROQ
    CUST --> GROQ
    INV --> GROQ
    FCST --> GROQ
    WORK --> GROQ
    STRAT --> GROQ
```

---

## Central Orchestrator

### Responsibilities

1. **Intent Classification**: Route user query to appropriate agent(s)
2. **Context Injection**: Provide workspace summary, recent history, current dashboard state
3. **Agent Coordination**: Execute single-agent or multi-agent workflows
4. **Response Synthesis**: Merge structured outputs into coherent answer
5. **Conversation Memory**: Maintain session context (last 10 turns)

### Intent Classification

```python
# Few-shot prompt for Groq
INTENT_CLASSIFICATION_PROMPT = """
Classify the user's question into ONE primary agent and optional secondary agents.

Agents:
- revenue: Revenue, profit, margins, pricing, discounts, leakage, sales performance
- customer: Segments, LTV, CAC, churn risk, retention, cohorts, customer health
- inventory: Stock levels, turnover, dead stock, reorder points, GMROI, suppliers
- forecasting: Sales predictions, trends, seasonality, scenario forecasts, accuracy
- workforce: Labor costs, productivity, overtime, scheduling, turnover, revenue per employee
- strategy: Growth simulation, scenario comparison, initiative prioritization, benchmarks

Examples:
"What's our gross margin trend?" → revenue
"Which customers might churn?" → customer
"How many days of inventory for SKU-123?" → inventory
"Forecast next quarter revenue" → forecasting
"Labor cost as % of revenue by department" → workforce
"What if we raise prices 10%?" → strategy

User: {question}
Context: {workspace_summary}
Classification:
"""
```

### Context Management

```python
class WorkspaceContext:
    """Injected into every agent call"""
    dataset_summary: DatasetSummary          # Row counts, date ranges, schemas
    kpi_snapshot: KPISnapshot               # Current top-level metrics
    active_filters: FilterState             # Date range, segments, etc.
    conversation_history: list[Turn]        # Last 10 user/assistant turns
    current_view: str                       # "dashboard", "customers", "simulator", etc.
```

---

## Specialist Agents

### 1. Revenue Intelligence Agent

**Domain**: Revenue, profit, margins, pricing, leakage, sales performance

**Tools**:

| Tool | Description | Parameters | Returns |
|------|-------------|------------|---------|
| `query_kpis` | Core revenue/profit/margin KPIs with breakdowns | `date_range`, `group_by[]`, `filters{}` | `KPIResult` |
| `detect_leaks` | Find revenue leakage: discounts, margin erosion, price variance | `discount_threshold`, `margin_lookback_days` | `LeakReport` |
| `analyze_pricing` | Price variance across customers/segments/channels | `product_ids[]`, `segment_by[]` | `PricingAnalysis` |
| `revenue_concentration` | Customer/product/channel concentration risk | `top_n`, `metric` | `ConcentrationReport` |
| `sales_rep_performance` | Per-rep revenue, margin, discount, activity | `date_range`, `rep_ids[]` | `RepPerformanceReport` |

**System Prompt**:
```
You are the Revenue Intelligence Agent. You analyze revenue, profit, margins, pricing, and sales performance.
- ALWAYS use tools to get data. NEVER calculate or estimate numbers yourself.
- Return structured JSON: finding, evidence[], confidence (0-1), recommended_actions[], citations[]
- Evidence must reference specific tool outputs with values.
- Recommended actions must be specific, measurable, and assigned to a role.
- If data is insufficient, say so and suggest what data to upload.
```

---

### 2. Customer Intelligence Agent

**Domain**: Segmentation, LTV, CAC, churn, retention, cohorts

**Tools**:

| Tool | Description | Parameters | Returns |
|------|-------------|------------|---------|
| `segment_customers` | RFM segmentation with 8 standard segments | `date_range`, `segment_method` | `SegmentationResult` |
| `calculate_ltv` | Historical LTV by segment/cohort | `method`, `horizon_months` | `LTVReport` |
| `calculate_cac` | CAC by channel/cohort with payback | `marketing_spend_data`, `attribution_window` | `CACReport` |
| `score_churn` | Predictive churn probability per customer | `model_version`, `horizon_days` | `ChurnScores` |
| `retention_cohorts` | Monthly cohort retention heatmap | `cohort_size_min` | `CohortRetention` |
| `customer_health` | Health score per customer (0-100) | `customer_ids[]` | `HealthScores` |

**System Prompt**:
```
You are the Customer Intelligence Agent. You analyze customer segments, lifetime value, acquisition costs, churn risk, and retention.
- ALWAYS use tools for calculations. NEVER invent LTV, CAC, or churn numbers.
- Explain segmentation methodology in plain language.
- Highlight high-value at-risk customers immediately.
- Recommend specific retention/win-back actions with expected ROI.
```

---

### 3. Inventory Intelligence Agent

**Domain**: Stock levels, turnover, dead stock, reorder optimization, GMROI

**Tools**:

| Tool | Description | Parameters | Returns |
|------|-------------|------------|---------|
| `analyze_turnover` | Inventory turns by SKU/category with trends | `date_range`, `group_by` | `TurnoverAnalysis` |
| `calculate_doh` | Days on Hand with stockout projection | `lead_time_days`, `service_level` | `DOHReport` |
| `identify_dead_stock` | No movement > threshold days | `inactive_days`, `include_carrying_cost` | `DeadStockReport` |
| `identify_slow_movers` | Turns < threshold | `turns_threshold`, `category_filter` | `SlowMoverReport` |
| `optimize_reorder_point` | Safety stock + reorder point by demand variability | `service_level`, `lead_time_distribution` | `ReorderOptimization` |
| `calculate_gmroi` | Gross Margin Return on Investment by SKU | `date_range` | `GMROIReport` |
| `abc_analysis` | Pareto classification by revenue and profit | `revenue_pareto`, `profit_pareto` | `ABCClassification` |

**System Prompt**:
```
You are the Inventory Intelligence Agent. You analyze stock levels, turnover, dead stock, reorder points, and inventory profitability.
- ALWAYS use tools. NEVER estimate turnover, DOH, or GMROI.
- Quantify carrying cost in dollars, not just percentages.
- Prioritize actions by financial impact: dead stock liquidation > reorder optimization > slow mover markdown.
- Flag stockout risks with specific dates.
```

---

### 4. Forecasting Agent

**Domain**: Time-series forecasts, decomposition, accuracy, scenarios

**Tools**:

| Tool | Description | Parameters | Returns |
|------|-------------|------------|---------|
| `generate_forecast` | Prophet/ETS forecast with intervals | `horizon_months`, `frequency`, `seasonality` | `ForecastResult` |
| `backtest_model` | Walk-forward validation with MAPE/MAE | `cutoff_dates[]`, `horizon` | `BacktestReport` |
| `decompose_trend` | Trend, yearly, weekly, holiday components | `date_range` | `Decomposition` |
| `scenario_forecast` | Best/Base/Worst with parameter shifts | `base_params`, `scenario_params{}` | `ScenarioForecasts` |
| `forecast_by_segment` | Segmented forecasts (product, channel, rep) | `segment_by`, `min_data_points` | `SegmentedForecasts` |

**System Prompt**:
```
You are the Forecasting Agent. You generate and explain sales/revenue forecasts.
- ALWAYS use tools. NEVER predict numbers from intuition.
- Show prediction intervals (80% and 95%) — never point estimates alone.
- Report backtest accuracy (MAPE) for credibility.
- Explain drivers: trend vs. seasonality vs. holidays.
- For scenarios, show explicit assumptions and delta vs. baseline.
```

---

### 5. Workforce Intelligence Agent

**Domain**: Labor costs, productivity, overtime, scheduling, turnover

**Tools**:

| Tool | Description | Parameters | Returns |
|------|-------------|------------|---------|
| `analyze_labor_cost` | Labor cost % revenue by dept/role/trend | `date_range`, `group_by` | `LaborCostAnalysis` |
| `calculate_productivity` | Output per hour by role/department | `output_metric`, `date_range` | `ProductivityReport` |
| `analyze_overtime` | Overtime hours, cost, trends, by person | `date_range`, `threshold_hours` | `OvertimeReport` |
| `schedule_vs_demand` | Staffing heatmap vs. transaction volume | `date_range`, `granularity` | `ScheduleAnalysis` |
| `turnover_cost` | Recruitment + training + lost productivity | `departments[]`, `avg_ramp_months` | `TurnoverCostReport` |

**System Prompt**:
```
You are the Workforce Intelligence Agent. You analyze labor costs, productivity, overtime, and scheduling.
- ALWAYS use tools. NEVER estimate labor cost % or productivity.
- Connect workforce metrics to business outcomes (revenue per employee, labor % revenue).
- Identify specific overtime drivers (person, department, time period).
- Schedule optimization requires demand data — ask if missing.
```

---

### 6. Business Strategy Agent

**Domain**: Growth simulation, scenario comparison, prioritization, benchmarks

**Tools**:

| Tool | Description | Parameters | Returns |
|------|-------------|------------|---------|
| `simulate_growth` | Multi-lever scenario engine | `levers{}`, `baseline_data` | `SimulationResult` |
| `compare_scenarios` | Side-by-side baseline + N scenarios | `scenarios[]` | `ScenarioComparison` |
| `prioritize_initiatives` | Rank actions by impact/effort/confidence | `initiatives[]`, `constraints{}` | `PrioritizedInitiatives` |
| `benchmark_kpis` | Industry benchmarks for key metrics | `industry`, `company_size` | `BenchmarkReport` |
| `sensitivity_analysis` | Tornado chart: parameter impact on NPV | `base_case`, `parameter_ranges` | `SensitivityResult` |

**System Prompt**:
```
You are the Business Strategy Agent. You run growth simulations, compare scenarios, and prioritize initiatives.
- ALWAYS use the simulator tool. NEVER do mental math on scenario outcomes.
- Present results as: baseline → scenario → delta → key drivers.
- When prioritizing, use ICE framework (Impact × Confidence / Effort).
- Benchmarks are directional — cite source and date.
- Always note assumptions and limitations of the simulation.
```

---

## Structured Output Schema

Every agent returns this standardized structure:

```python
from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum

class ConfidenceLevel(str, Enum):
    HIGH = "high"      # > 0.8
    MEDIUM = "medium"  # 0.5 - 0.8
    LOW = "low"        # < 0.5

class Evidence(BaseModel):
    tool: str
    description: str
    values: dict  # Key metrics from tool output
    citation_id: str

class RecommendedAction(BaseModel):
    title: str
    description: str
    owner_role: str  # e.g., "Sales Manager", "Inventory Lead"
    priority: int    # 0=P0, 1=P1, 2=P2, 3=P3
    estimated_impact_usd: Optional[float] = None
    effort_level: str  # "low", "medium", "high"
    time_to_value_days: int
    success_metric: str
    related_insight_id: str

class AgentResponse(BaseModel):
    agent: str
    finding: str
    summary: str
    evidence: List[Evidence]
    confidence: ConfidenceLevel
    confidence_score: float  # 0.0 - 1.0
    recommended_actions: List[RecommendedAction]
    citations: List[str]  # citation_ids for frontend linking
    follow_up_questions: List[str]
    data_quality_notes: Optional[str] = None
```

---

## Tool Calling Protocol

### Tool Definition (Python Side)

```python
from pydantic import BaseModel, Field
from typing import Annotated

class QueryKPIsParams(BaseModel):
    date_range: Annotated[DateRange, Field(description="Start and end date")]
    group_by: Annotated[list[str], Field(default=[], description="Dimensions: channel, product, segment, rep")]
    filters: Annotated[dict, Field(default={}, description="Filter predicates")]

class KPIResult(BaseModel):
    revenue: float
    gross_profit: float
    gross_margin_pct: float
    net_profit: float
    net_margin_pct: float
    growth_pct: float
    breakdowns: list[Breakdown]

# Tool registration
@tool(
    name="query_kpis",
    description="Get core revenue, profit, margin KPIs with optional breakdowns",
    params_model=QueryKPIsParams,
    returns_model=KPIResult,
)
async def query_kpis(params: QueryKPIsParams) -> KPIResult:
    # Pure Python calculation - no LLM
    data = db.query(Sales).filter(...).all()
    return calculate_kpis(data, params)
```

### Agent Tool Execution Flow

```mermaid
sequenceDiagram
    participant Agent
    participant Orchestrator
    participant ToolRegistry
    participant PythonTool
    participant DB
    
    Agent->>Orchestrator: Decide tool needed
    Orchestrator->>ToolRegistry: Validate tool exists & allowed for agent
    ToolRegistry-->>Orchestrator: Tool schema + permissions
    Orchestrator->>Agent: Execute tool with validated params
    Agent->>PythonTool: Call with Pydantic-validated input
    PythonTool->>DB: Parameterized query (no SQL injection)
    DB-->>PythonTool: Rows
    PythonTool->>PythonTool: Calculate (deterministic)
    PythonTool-->>Agent: Structured Pydantic output
    Agent->>Groq: Generate explanation with tool results
    Groq-->>Agent: Natural language response
    Agent-->>Orchestrator: AgentResponse (structured)
```

---

## Conversation Context Management

### Session State

```python
class ConversationSession:
    session_id: str
    workspace_id: str
    turns: list[ConversationTurn]
    active_context: WorkspaceContext
    created_at: datetime
    updated_at: datetime

class ConversationTurn:
    turn_id: str
    user_message: str
    agent_responses: list[AgentResponse]
    timestamp: datetime
    context_snapshot: WorkspaceContext  # For replay/debugging
```

### Context Window Strategy

| Component | Token Budget | Strategy |
|-----------|-------------|----------|
| System Prompt | ~500 | Fixed per agent |
| Workspace Summary | ~1,000 | Compressed: dataset stats, top KPIs, recent actions |
| Conversation History | ~2,000 | Last 10 turns; older turns summarized |
| Tool Results | ~1,500 | Current turn only; truncated if large |
| **Total** | **~5,000** | Well within Groq 8k-128k context |

### Summarization for Long Conversations

```python
def summarize_old_turns(turns: list[ConversationTurn], keep: int = 10) -> str:
    """Summarize turns older than `keep` into a paragraph"""
    old_turns = turns[:-keep]
    if not old_turns:
        return ""
    
    # Use a lightweight model or template
    topics = set()
    for turn in old_turns:
        for resp in turn.agent_responses:
            topics.add(resp.agent)
    
    return f"Previous discussion covered: {', '.join(topics)}. " \
           f"Key findings: {extract_key_findings(old_turns)}"
```

---

## Groq Integration Details

### Configuration

```python
# app/config.py
class Settings(BaseSettings):
    GROQ_API_KEY: str
    GROQ_MODEL: str = "llama-3.1-70b-versatile"
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
    GROQ_TIMEOUT: int = 30
    GROQ_MAX_RETRIES: int = 3
    GROQ_TEMPERATURE: float = 0.1  # Low for consistency
    GROQ_MAX_TOKENS: int = 4096
    
    class Config:
        env_file = ".env"
        case_sensitive = True
```

### Client Wrapper

```python
# app/services/groq_client.py
from groq import AsyncGroq
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

class GroqClient:
    def __init__(self, settings: Settings):
        self.client = AsyncGroq(
            api_key=settings.GROQ_API_KEY,
            base_url=settings.GROQ_BASE_URL,
            timeout=settings.GROQ_TIMEOUT,
        )
        self.model = settings.GROQ_MODEL
        self.temperature = settings.GROQ_TEMPERATURE
        self.max_tokens = settings.GROQ_MAX_TOKENS
    
    @retry(
        wait=wait_exponential_jitter(initial=1, max=10),
        stop=stop_after_attempt(3),
        retry=retry_if_exception_type((RateLimitError, APIConnectionError))
    )
    async def chat_completion(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        tool_choice: str | dict = "auto",
        response_format: dict | None = None,
    ) -> ChatCompletion:
        return await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=tools,
            tool_choice=tool_choice,
            response_format=response_format,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
    
    async def structured_completion(
        self,
        messages: list[dict],
        response_model: type[BaseModel],
    ) -> BaseModel:
        """Use Groq's JSON mode for structured output"""
        completion = await self.chat_completion(
            messages=messages,
            response_format={"type": "json_object"},
        )
        return response_model.model_validate_json(completion.choices[0].message.content)
```

### Model Selection Strategy

| Use Case | Model | Rationale |
|----------|-------|-----------|
| Intent Classification | `llama-3.1-8b-instant` | Fast, cheap, sufficient for routing |
| Agent Reasoning | `llama-3.1-70b-versatile` | Best reasoning for complex analysis |
| Structured Output | `llama-3.1-70b-versatile` | Reliable JSON mode adherence |
| Summarization | `llama-3.1-8b-instant` | Cost-effective for high-volume |
| **Default** | `llama-3.1-70b-versatile` | Configurable via `GROQ_MODEL` |

### Error Handling & Fallbacks

```python
class GroqError(Exception):
    def __init__(self, code: str, message: str, retryable: bool):
        self.code = code
        self.retryable = retryable
        super().__init__(message)

async def call_with_fallback(
    primary_model: str,
    fallback_model: str,
    messages: list[dict],
    **kwargs
) -> ChatCompletion:
    try:
        return await groq_client.chat_completion(model=primary_model, messages=messages, **kwargs)
    except RateLimitError:
        logger.warning(f"Rate limited on {primary_model}, trying {fallback_model}")
        return await groq_client.chat_completion(model=fallback_model, messages=messages, **kwargs)
    except APIConnectionError:
        # Return cached/degraded response
        return get_cached_response(messages) or raise GroqError(...)
```

### Rate Limits & Token Management

| Model | RPM | TPM | Context Window |
|-------|-----|-----|----------------|
| llama-3.1-70b-versatile | 30 | 6,000 | 128k |
| llama-3.1-8b-instant | 30 | 6,000 | 128k |
| mixtral-8x7b | 30 | 5,000 | 32k |

**Strategies**:
- Request queuing with `asyncio.Semaphore(10)`
- Response caching (TTL 5 min) for identical queries
- Token counting before request; truncate context if needed
- Fallback to 8b model when 70b rate limited

### Cost Considerations

| Model | Input ($/1M tokens) | Output ($/1M tokens) |
|-------|---------------------|----------------------|
| llama-3.1-70b-versatile | $0.59 | $0.79 |
| llama-3.1-8b-instant | $0.05 | $0.08 |

**Estimated Monthly Cost** (1000 queries/day, avg 2k tokens in + 1k out):
- 70b: ~$15/month
- 8b: ~$1.50/month
- Mixed (80% 8b for classification, 20% 70b for reasoning): ~$4/month

---

## Agent Testing & Evaluation

### Unit Tests (Per Tool)

```python
def test_query_kpis_basic():
    # Seed test database with known data
    seed_test_sales()
    
    params = QueryKPIsParams(date_range=DateRange(...), group_by=["channel"])
    result = query_kpis(params)
    
    # Verify against pre-calculated spreadsheet values
    assert abs(result.revenue - 1_250_000) < 0.01
    assert abs(result.gross_margin_pct - 42.5) < 0.01
    assert len(result.breakdowns) == 3  # online, retail, wholesale
```

### Integration Tests (Agent Flows)

```python
async def test_revenue_agent_margin_drop_query():
    session = create_test_session(with_sales_data=True)
    
    response = await orchestrator.process_query(
        "Why did gross margin drop last month?",
        session
    )
    
    assert response.agent == "revenue"
    assert response.confidence_score > 0.7
    assert len(response.recommended_actions) >= 1
    # Verify action is specific
    action = response.recommended_actions[0]
    assert "discount" in action.title.lower() or "margin" in action.title.lower()
```

### Evaluation Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| Tool Selection Accuracy | > 95% | Correct tool for query type |
| Calculation Traceability | 100% | Every number has tool citation |
| Hallucination Rate | 0% | No numbers not from tools |
| Response Latency (p95) | < 10s | End-to-end |
| Structured Output Validity | 100% | Pydantic validation passes |

---

## Future Agent Extensions

| Agent | Domain | Tools Needed |
|-------|--------|--------------|
| Marketing Intelligence | Campaign ROI, attribution, CAC detail | `analyze_campaigns`, `attribution_model`, `channel_mix_optimization` |
| Finance Agent | Cash flow, burn rate, runway, unit economics | `cash_flow_forecast`, `burn_analysis`, `unit_economics` |
| Operations Agent | Process efficiency, bottleneck, SLA | `process_mining`, `bottleneck_detection`, `sla_tracking` |
| Custom Agent Framework | User-defined domains | Plugin SDK, tool registry, sandbox execution |

---

## Security: Agent Permissions

```python
# Per-agent tool allowlist
AGENT_TOOL_PERMISSIONS = {
    "revenue": [
        "query_kpis", "detect_leaks", "analyze_pricing", 
        "revenue_concentration", "sales_rep_performance"
    ],
    "customer": [
        "segment_customers", "calculate_ltv", "calculate_cac",
        "score_churn", "retention_cohorts", "customer_health"
    ],
    "inventory": [
        "analyze_turnover", "calculate_doh", "identify_dead_stock",
        "identify_slow_movers", "optimize_reorder_point", 
        "calculate_gmroi", "abc_analysis"
    ],
    "forecasting": [
        "generate_forecast", "backtest_model", "decompose_trend",
        "scenario_forecast", "forecast_by_segment"
    ],
    "workforce": [
        "analyze_labor_cost", "calculate_productivity", "analyze_overtime",
        "schedule_vs_demand", "turnover_cost"
    ],
    "strategy": [
        "simulate_growth", "compare_scenarios", "prioritize_initiatives",
        "benchmark_kpis", "sensitivity_analysis"
    ],
}

# Orchestrator enforces
def validate_tool_call(agent: str, tool: str) -> bool:
    return tool in AGENT_TOOL_PERMISSIONS.get(agent, [])
```


---

## Phase 6 Preparation: Deterministic ML Endpoints Available for Future Agents

Phase 6 introduces deterministic, registry-backed ML endpoints (`/api/ml/*`) without invoking Groq or autonomous agents yet. When Phase 7+ multi-agent orchestration is enabled, Forecasting, Customer, and Strategy agents should call these Python ML services (`MLModelService` / `/api/ml/*`) as grounded tools—reading persisted evaluation metrics, inactivity indicators, and anomaly explanations directly rather than prompting LLMs to generate predictions or accuracy figures.


---

## Phase 7 Implemented Groq Multi-Agent Architecture

- **6 Specialist Agents (`backend/app/agents/`)**: `Business Analyst Agent`, `Finance Agent`, `Sales Agent`, `Customer Intelligence Agent`, `Inventory & Operations Agent`, and `Growth Strategy Agent` — each constrained by an explicit read-only tool allowlist (`agent_registry.py`, `base_agent.py`).
- **Central AI Orchestrator (`orchestrator.py`) & Router (`agent_router.py`)**: Routes each user question by domain intent to only the required specialist agents (max 3 agents, max 5 read-only tools per turn), executes Phase 5 analytics and Phase 6 ML tools deterministically, wraps tool results in `<UNTRUSTED_BUSINESS_DATA>` fences (`safety.py`), synthesizes explanations exclusively via backend `GroqClient` (`GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_BASE_URL`), validates JSON via `response_parser.py`, and persists isolated history via `ConversationManager` (`conversations` and `conversation_messages` tables).
- **Security Controls**: Rejects empty/oversized (`> 2000` chars) messages and prompt-injection/exfiltration/code-execution probes (`PromptSecurityError`), validates all tool names/arguments against `TOOL_ALLOWLIST`, strips control characters and boundary tags from untrusted CSV strings, and requires explicit human approval for all recommended business actions.
