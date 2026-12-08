# Project Overview

## Vision Statement

ProfitPilot AI empowers small and medium businesses to operate with the analytical sophistication of enterprise organizations — without the enterprise cost or complexity. By unifying deterministic business calculations with LLM-powered reasoning, we deliver actionable intelligence that drives profitable growth.

## Problem Statement

**Businesses drown in data but starve for intelligence.**

- **Fragmented Data**: Sales in POS, inventory in ERP, customers in CRM, finance in accounting — no unified view
- **Reactive Decisions**: Managers discover problems weeks after they begin (stockouts, margin erosion, churn)
- **Calculation Errors**: Spreadsheets introduce manual errors in KPIs, forecasts, and scenario models
- **AI Trust Gap**: Generic LLMs hallucinate financial figures; businesses can't verify or trust black-box outputs
- **Talent Gap**: No data scientist, no BI analyst, no dedicated ops analyst on staff

## Target Users

| Persona | Primary Needs | Pain Points |
|---------|---------------|-------------|
| **Business Owner** | Profit visibility, growth opportunities, risk alerts | "I don't know where we're losing money" |
| **Sales Manager** | Pipeline health, rep performance, forecast accuracy | "Forecasts are guesswork; quotas miss reality" |
| **Finance Employee** | Margin analysis, cash flow, cost optimization | "Month-end takes too long; variances unexplained" |
| **Marketing Employee** | Campaign ROI, CAC/LTV, channel performance | "Can't attribute revenue to marketing spend" |
| **Operations Employee** | Process efficiency, bottleneck identification | "Firefighting daily; no time for improvement" |
| **Inventory Employee** | Stock levels, turnover, dead stock, reorder points | "Stockouts and overstock coexist" |

## Value Proposition

| Dimension | Delivery |
|-----------|----------|
| **Accuracy** | Python-validated calculations; LLM explains, never computes |
| **Speed** | Upload CSV/Excel → insights in seconds, not days |
| **Trust** | Every recommendation traces to source data and calculation logic |
| **Actionability** | Insights → prioritized actions → assignment → tracking → measurement |
| **Accessibility** | No login, no setup, no SQL, no code — direct workspace access |
| **Extensibility** | Plugin architecture for custom calculations and integrations |

## Scope Boundaries

### In Scope (MVP)

- CSV/Excel upload with schema detection and validation
- 10 core analytical capabilities (see Features doc)
- 6 specialized AI agents with tool calling
- Business Action Centre for initiative tracking
- Growth Simulator with 3 scenario types
- Demo dataset for immediate evaluation
- Single-workspace, no-auth architecture

### Out of Scope (MVP)

- User authentication, roles, permissions
- Multi-workspace/team support
- Real-time data connectors (API, database, streaming)
- Custom model training or fine-tuning
- White-labeling or embedding
- Mobile native applications
- Advanced collaboration (comments, @mentions, approval workflows)
- Audit logging and compliance reporting

### Future Considerations

- PostgreSQL production deployment
- Scheduled data refreshes from source systems
- Custom agent development framework
- Marketplace for industry-specific templates
- API for external system integration
- Role-based access control (RBAC)

## Success Metrics

| Metric | Target (6 Months) |
|--------|-------------------|
| Time-to-first-insight | < 3 minutes from upload |
| Calculation accuracy | 100% parity with manual spreadsheet verification |
| Action completion rate | > 60% of recommended actions marked complete |
| User retention (weekly active) | > 40% |
| NPS | > 50 |

## Assumptions

1. **Data Format**: Users can export operational data as CSV/Excel from their source systems
2. **Data Frequency**: Weekly or monthly uploads sufficient for MVP insights
3. **Compute**: Groq API latency (< 1s) supports interactive agent conversations
4. **Privacy**: Single-workspace, no-auth model acceptable for target SMB segment
5. **Browser**: Modern evergreen browsers (Chrome, Firefox, Safari, Edge latest 2 versions)

## Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Groq API rate limits constrain concurrent users | Medium | High | Implement request queuing, caching, fallback to smaller models |
| CSV schema variability breaks ingestion | High | Medium | Robust schema inference + user mapping UI + validation reports |
| LLM hallucination in financial explanations | Medium | High | Strict tool-calling architecture; Python validates all numbers |
| Single-workspace model limits adoption | Low | Medium | Design data model for multi-tenancy from day one |


---

## Phase 5 Implementation Update — Deterministic Business Analytics Engine

- Implemented `backend/app/analytics/` (`formatting.py`, `preparation.py`, `filters.py`, `metrics.py`, `products.py`, `regions.py`, `sales.py`, `finance.py`, `customers.py`, `inventory.py`, `operations.py`, `insights.py`, and `engine.py`) backed strictly by `ActiveDatasetService` and Pandas/NumPy.
- Connected all 5 Phase 3 analytics workspaces (`/`, `/sales`, `/finance`, `/customers`, `/inventory`) to live `/api/analytics/*` endpoints with shared cross-page filtering (`AnalyticsFilterProvider` + `AnalyticsFilterBar`) and INR (`₹`) formatting.
- Verified exact calculation parity against the bundled retail dataset (`1,500` rows): Revenue `₹34,85,772.60`, COGS `₹19,11,525.00`, Gross Profit `₹15,74,247.60`, Shipping `₹70,192.72`, Operating Expenses `₹59,978.28`, Net Profit `₹14,44,076.60`, Discount Amount `₹3,07,640.40`.
