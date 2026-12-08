# Development Roadmap

## Overview

Phased delivery plan for ProfitPilot AI. Each phase has clear exit criteria, dependencies, and success metrics. Timeline assumes 2–3 engineers (1 backend, 1 frontend, 1 full-stack/AI).

---

## Phase 0: Foundation (Weeks 1–2)

**Goal**: Running development environments, CI/CD, core infrastructure

| Task | Owner | Deliverable |
|------|-------|-------------|
| Repo setup (monorepo or polyrepo) | All | GitHub repo with branch protection |
| Backend: FastAPI scaffold + SQLite + Alembic | BE | `uvicorn main:app --reload` works |
| Frontend: Next.js 14 + Tailwind + shadcn/ui | FE | `npm run dev` works; design tokens configured |
| Database models (SQLAlchemy) + initial migration | BE | `alembic upgrade head` creates all tables |
| Groq client wrapper with retry/timeout | BE | Unit test: successful completion |
| API client (TypeScript) + React Query setup | FE | Typed hooks for all endpoints |
| CI: Lint (ruff, eslint), Typecheck (mypy, tsc), Test | All | GitHub Actions passing |
| CD: Vercel (FE) + Render (BE) preview deployments | All | PR → preview URLs |
| Environment management (.env.example, 1Password) | All | No secrets in repo |

**Exit Criteria**:
- [ ] Both apps deploy successfully
- [ ] Health endpoints return 200
- [ ] OpenAPI spec generates without errors
- [ ] Design system Storybook published

---

## Phase 1: Data Ingestion & Core Analytics (Weeks 3–5)

**Goal**: Upload CSV/Excel → see correct KPI dashboard

### Backend

| Task | API Endpoints | Dependencies |
|------|---------------|--------------|
| File upload (multipart) + schema detection | `POST /ingestion/upload` | pandas, python-magic |
| Column mapping review endpoint | `GET /ingestion/{id}/mapping` | — |
| Confirm mapping + persist normalized data | `POST /ingestion/{id}/confirm` | SQLAlchemy bulk insert |
| Data quality report | `GET /ingestion/{id}/quality` | — |
| Demo dataset loader | `POST /ingestion/demo` | Seed scripts |
| KPI calculation engine (pure Python) | `GET /analytics/kpis` | Pandas groupby/agg |
| Revenue leakage detection | `GET /analytics/revenue-leakage` | Calculation engine |
| Customer intelligence (RFM, LTV, churn) | `GET /analytics/customers` | Calculation engine |
| Inventory intelligence (turns, DOH, dead stock) | `GET /analytics/inventory` | Calculation engine |
| Workforce intelligence (labor %, productivity) | `GET /analytics/workforce` | Calculation engine |

### Frontend

| Task | Components | Dependencies |
|------|------------|--------------|
| Upload page (drag-drop, progress) | `UploadZone`, `ProgressStepper` | — |
| Mapping review UI | `MappingTable`, `ColumnMatcher` | — |
| Quality report view | `QualityReport`, `IssueList` | — |
| Executive KPI dashboard | `KPICard`, `KPIGrid`, `TrendChart` | Recharts |
| Revenue leakage view | `LeakList`, `LeakCard`, `ImpactBadge` | — |
| Customer intelligence view | `SegmentGrid`, `CohortHeatmap`, `ChurnRiskList` | — |
| Inventory intelligence view | `InventoryAlerts`, `ABCChart`, `GMROITable` | — |
| Responsive layout + sidebar | `AppShell`, `Sidebar`, `Header` | — |

**Exit Criteria**:
- [ ] Demo dataset loads → dashboard shows correct numbers (verified vs. spreadsheet)
- [ ] Custom CSV upload → mapping → quality report → dashboard works
- [ ] All P0 analytics endpoints return < 3s (p95)
- [ ] Unit test coverage > 80% on calculation modules
- [ ] Visual regression tests for dashboard (Chromatic)

---

## Phase 2: AI Agent System (Weeks 6–9)

**Goal**: Natural language questions → structured answers with citations

### Backend

| Task | Components | Dependencies |
|------|------------|--------------|
| Agent base class + tool registry | `Agent`, `Tool`, `ToolRegistry` | Pydantic, Groq SDK |
| Revenue Intelligence Agent + 5 tools | `RevenueAgent`, `query_kpis`, `detect_leaks`, ... | Phase 1 calc engine |
| Customer Intelligence Agent + 6 tools | `CustomerAgent`, `segment_customers`, `calculate_ltv`, ... | Phase 1 calc engine |
| Inventory Intelligence Agent + 7 tools | `InventoryAgent`, `analyze_turnover`, `identify_dead_stock`, ... | Phase 1 calc engine |
| Forecasting Agent + 5 tools | `ForecastingAgent`, `generate_forecast`, `backtest_model`, ... | Prophet, scikit-learn |
| Workforce Intelligence Agent + 5 tools | `WorkforceAgent`, `analyze_labor_cost`, `calculate_productivity`, ... | Phase 1 calc engine |
| Business Strategy Agent + 5 tools | `StrategyAgent`, `simulate_growth`, `compare_scenarios`, ... | Phase 3 simulator |
| Central Orchestrator | `Orchestrator`, `IntentClassifier`, `ContextManager`, `Synthesizer` | All agents |
| Structured output parsing + validation | `AgentResponse` Pydantic model | — |
| Streaming SSE endpoint | `POST /agents/stream` | FastAPI streaming |
| Conversation persistence | `ConversationSession`, `Turn`, `AgentResponse` models | SQLAlchemy |
| Groq error handling + fallback | `GroqClient` with retry/fallback | — |

### Frontend

| Task | Components | Dependencies |
|------|------------|--------------|
| AI Copilot chat panel | `ChatInterface`, `MessageList`, `Composer` | — |
| Streaming message rendering | `StreamingMessage`, `MarkdownRenderer` | — |
| Structured response display | `FindingCard`, `EvidenceList`, `ActionButtons` | — |
| Inline citations + drill-through | `CitationLink`, `EvidencePanel` | — |
| Suggested prompts chips | `PromptChips` | — |
| Conversation history sidebar | `ConversationList`, `SessionView` | — |
| "Show calculation" modal | `CalculationTrace` | — |

**Exit Criteria**:
- [ ] All 6 agents respond with valid structured output
- [ ] Orchestrator routes correctly (>95% accuracy on test queries)
- [ ] Streaming works end-to-end (first token < 2s)
- [ ] Conversation history persists and restores
- [ ] Groq failures degrade gracefully (cached responses shown)
- [ ] Integration tests: 10 representative queries per agent

---

## Phase 3: Business Action Centre (Weeks 10–11)

**Goal**: Insights → trackable actions → measured impact

### Backend

| Task | API Endpoints | Dependencies |
|------|---------------|--------------|
| Action CRUD | `GET/POST/PATCH /actions` | — |
| Action progress log | `GET/POST /actions/{id}/progress` | — |
| Action impact measurement | `POST /actions/{id}/measure` | KPI snapshots |
| Insight-to-action linking | `source_insight_id` on Action | Agent responses |

### Frontend

| Task | Components | Dependencies |
|------|------------|--------------|
| Action Centre dashboard | `ActionDashboard`, `ActionTable`, `ActionFilters` | — |
| Action detail + progress | `ActionDetail`, `ProgressLog`, `ImpactMeasure` | — |
| Create action from insight | `CreateActionModal` (pre-filled) | Agent responses |
| My Actions view | `MyActionsWidget` | — |

**Exit Criteria**:
- [ ] One-click action creation from any agent recommendation
- [ ] Status workflow enforced (proposed → approved → in_progress → complete → verified)
- [ ] Impact measurement shows pre/post KPI comparison
- [ ] Action dashboard filters: status, owner, priority, overdue

---

## Phase 4: Growth Simulator (Weeks 12–13)

**Goal**: Interactive what-if modeling with real-time recalculation

### Backend

| Task | API Endpoints | Dependencies |
|------|---------------|--------------|
| Scenario calculation engine | `POST /simulator/calculate` | KPI baseline, calculation engine |
| Multi-scenario comparison | `POST /simulator/compare` | — |
| Scenario persistence | `POST/GET /simulator/scenarios` | — |
| Sensitivity analysis (tornado) | `GET /simulator/sensitivity` | — |
| Monte Carlo simulation | `POST /simulator/monte-carlo` | numpy.random |

### Frontend

| Task | Components | Dependencies |
|------|------------|--------------|
| Simulator page | `SimulatorPage`, `ParameterPanel`, `ResultsPanel` | — |
| Parameter sliders with live update | `LeverSlider`, `DebouncedInput` | — |
| Side-by-side comparison | `ScenarioComparison`, `DeltaWaterfall` | — |
| Sensitivity tornado chart | `TornadoChart` | Recharts custom |
| Save/load scenarios | `ScenarioManager` | — |

**Exit Criteria**:
- [ ] 6 levers adjust → all KPIs recalc in < 500ms
- [ ] Baseline + 3 scenarios compare side-by-side
- [ ] Waterfall shows driver attribution
- [ ] Scenarios save/load via URL params

---

## Phase 5: Polish & Launch Prep (Weeks 14–15)

**Goal**: Production-ready MVP

| Area | Tasks |
|------|-------|
| **Performance** | Profile & optimize slow endpoints; add Redis cache for KPIs; DB indexes |
| **Reliability** | Error boundaries; retry logic; circuit breaker for Groq; health checks |
| **Security** | Rate limiting; CSP headers; file upload validation; input sanitization |
| **Observability** | Structured logging; request tracing (trace-id); Prometheus metrics; Sentry |
| **Documentation** | API docs (Scalar/Redoc); user guide; demo video; architecture decision records |
| **Testing** | E2E tests (Playwright): upload → dashboard → chat → action → simulator |
| **Accessibility** | Axecore audit; keyboard nav; screen reader test; color contrast fix |
| **Demo Data** | Realistic synthetic dataset covering all 5 domains; seeded actions/scenarios |
| **Launch** | Production deploy; custom domain; monitoring alerts; runbook |

---

## Phase 6: Post-MVP (Months 2–6)

### Month 2: Data & Reliability
- [ ] Incremental uploads (append/replace)
- [ ] Scheduled data refresh (cron + webhook)
- [ ] PostgreSQL migration (Render managed PG)
- [ ] Automated backups + point-in-time recovery
- [ ] API versioning strategy

### Month 3: Collaboration & Intelligence
- [ ] Multi-user workspace (invite, roles: Admin/Editor/Viewer)
- [ ] Comments on actions/insights
- [ ] Email/Slack notifications for action assignments
- [ ] Proactive AI alerts ("Margin erosion detected")
- [ ] Custom KPI builder (formula editor)

### Month 4: Integrations
- [ ] Shopify connector (orders, customers, products)
- [ ] QuickBooks/Xero connector (finance)
- [ ] CSV/Excel auto-import from email/SFTP
- [ ] Webhook API for external triggers

### Month 5: Advanced AI
- [ ] Custom agent framework (plugin SDK)
- [ ] Industry-specific templates (Retail, SaaS, Manufacturing, Services)
- [ ] Forecast model comparison (Prophet vs. ARIMA vs. NeuralProphet)
- [ ] Natural language to SQL for ad-hoc queries

### Month 6: Scale & Enterprise
- [ ] SSO (SAML/OIDC)
- [ ] Audit logging (immutable)
- [ ] White-label options
- [ ] Dedicated infrastructure option
- [ ] SOC 2 Type II readiness

---

## Resource Allocation

| Role | Phase 0 | Phase 1 | Phase 2 | Phase 3 | Phase 4 | Phase 5 |
|------|---------|---------|---------|---------|---------|---------|
| Backend Engineer | 1.0 | 1.0 | 1.0 | 0.5 | 0.5 | 1.0 |
| Frontend Engineer | 1.0 | 1.0 | 1.0 | 0.5 | 1.0 | 1.0 |
| AI/Full-stack Engineer | 0.5 | 0.5 | 1.0 | 1.0 | 0.5 | 0.5 |
| **Total** | **2.5** | **2.5** | **3.0** | **2.0** | **2.0** | **2.5** |

---

## Risk Register

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Groq API rate limits / downtime | High | High | Implement caching, fallback to 8b model, request queuing |
| CSV schema variability breaks ingestion | High | Medium | Robust inference + mapping UI + extensive test corpus |
| Calculation accuracy discrepancies | Medium | Critical | Automated regression tests vs. spreadsheet ground truth |
| Agent hallucination in explanations | Medium | High | Strict tool-calling; "show calculation" transparency; eval harness |
| SQLite concurrency limits | Low | Medium | WAL mode; plan PG migration by Month 2 |
| Scope creep from stakeholder feedback | High | Medium | Strict phase gates; ICE prioritization; "not in MVP" list |
| Hiring/availability delays | Medium | High | Cross-train; contractor backup; reduce parallel tracks |

---

## Success Metrics by Phase

| Phase | Metric | Target |
|-------|--------|--------|
| 0 | Deploy success rate | 100% |
| 0 | CI/CD cycle time | < 10 min |
| 1 | Data upload → dashboard time | < 3 min |
| 1 | KPI accuracy vs. spreadsheet | 100% match (0.01% tolerance) |
| 1 | API p95 latency | < 3s |
| 2 | Agent routing accuracy | > 95% |
| 2 | Structured output validity | 100% |
| 2 | First token latency | < 2s |
| 3 | Insight-to-action conversion | > 80% of recommendations actionable |
| 3 | Action completion rate | > 60% |
| 4 | Simulator recalc latency | < 500ms |
| 4 | Scenario save/load | Works |
| 5 | Production uptime | 99.5% |
| 5 | Error rate | < 0.1% |
| 5 | Accessibility score | WCAG 2.1 AA |

---

## Timeline Summary

```
Week:    1  2  3  4  5  6  7  8  9  10 11 12 13 14 15
Phase 0: ██ ██
Phase 1:      ██ ██ ██
Phase 2:            ██ ██ ██ ██
Phase 3:                    ██ ██
Phase 4:                         ██ ██
Phase 5:                              ██ ██
```

**Total: ~15 weeks to MVP launch**

---

## Definition of Done (Per Feature)

- [ ] Code complete + self-reviewed
- [ ] Unit tests written (>80% coverage for logic)
- [ ] Integration tests passing
- [ ] API documented (OpenAPI annotations)
- [ ] Frontend component documented (Storybook)
- [ ] Accessibility tested (axe + manual)
- [ ] Responsive verified (3 breakpoints)
- [ ] Performance profiled (no N+1, no memory leaks)
- [ ] Security reviewed (input validation, authz)
- [ ] Deployed to preview + verified
- [ ] Merged to main (CI green)
- [ ] Changelog updated
