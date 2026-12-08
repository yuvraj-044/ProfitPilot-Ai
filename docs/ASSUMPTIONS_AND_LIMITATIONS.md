# Assumptions and Limitations

## Overview

This document captures explicit assumptions, known limitations, and open decisions for ProfitPilot AI. It serves as a living reference to prevent scope creep, manage expectations, and track items requiring future resolution.

---

## Assumptions

### A1: Data Availability & Format
| Assumption | Detail | Risk if Wrong |
|------------|--------|---------------|
| **A1.1** | Users can export operational data as CSV/Excel from source systems (POS, ERP, CRM, HRIS, Accounting) | High — core value prop fails |
| **A1.2** | Data exports contain sufficient fields to map to canonical schemas (dates, IDs, amounts, categories) | Medium — requires manual mapping UI |
| **A1.3** | Weekly/monthly upload frequency is sufficient for MVP insights (not real-time) | Low — matches SMB workflows |
| **A1.4** | Demo dataset (synthetic) adequately represents real business patterns for evaluation | Medium — may not match all industries |

### A2: Technical Constraints
| Assumption | Detail | Risk if Wrong |
|------------|--------|---------------|
| **A2.1** | Groq API latency (< 1s for 8b, < 3s for 70b) supports interactive agent conversations | High — UX degrades significantly |
| **A2.2** | Groq rate limits (30 RPM, 6k TPM) sufficient for MVP concurrent users (≤10) | Medium — implement queuing/caching |
| **A2.3** | SQLite WAL mode handles MVP write throughput (single workspace, sequential uploads) | Low — plan PG migration |
| **A2.4** | 50MB file upload limit covers 95% of SMB exports | Low — chunked uploads for larger |
| **A2.5** | Vercel + Render free/tiers adequate for MVP traffic | Low — monitor and scale |

### A3: User Behavior
| Assumption | Detail | Risk if Wrong |
|------------|--------|---------------|
| **A3.1** | Single workspace (no auth) acceptable for target SMB segment | Medium — limits team collaboration |
| **A3.2** | Users understand basic business terms (revenue, margin, churn, turnover) | Low — tooltips/glossary mitigate |
| **A3.3** | Users will act on AI recommendations (create actions, track progress) | High — core retention driver |
| **A3.4** | Natural language questions map to 6 agent domains (no open-ended chat) | Medium — orchestrator must handle gracefully |

### A4: Business Logic
| Assumption | Detail | Risk if Wrong |
|------------|--------|---------------|
| **A4.1** | Standard definitions apply: Churn = no purchase in 90 days, LTV = historical gross profit × retention | Medium — configurable in settings |
| **A4.2** | Industry benchmarks are directional only (not prescriptive) | Low — clearly labeled |
| **A4.3** | Growth Simulator uses linear lever assumptions (price elasticity = -1, etc.) | High — documented as simplification |
| **A4.4** | Forecasting with Prophet works for typical SMB seasonality (monthly/quarterly) | Medium — backtesting validates |

---

## Known Limitations (MVP)

### L1: Data & Ingestion
| Limitation | Impact | Workaround | Future Fix |
|------------|--------|------------|------------|
| **L1.1** | No real-time connectors (API, DB, streaming) | Manual CSV/Excel upload | Phase 6: Scheduled connectors |
| **L1.2** | No data fusion across uploads (each upload independent) | Replace full dataset each time | Phase 2: Incremental upserts |
| **L1.3** | Single dataset per type (no multi-source merging) | Consolidate before upload | Phase 3: Source management |
| **L1.4** | No data versioning / time travel | Re-upload previous file | Phase 3: Ingestion history |
| **L1.5** | 50MB file size limit | Split large files | Chunked/resumable uploads |
| **L1.6** | No schema evolution handling (breaking changes) | Manual remap | Schema registry + migration |

### L2: Analytics & Calculations
| Limitation | Impact | Workaround | Future Fix |
|------------|--------|------------|------------|
| **L2.1** | No custom KPI builder (fixed metric set) | Export → Excel for custom | Phase 3: Formula editor |
| **L2.2** | Forecasting limited to Prophet/ETS (no ML ensemble) | Use external tools | Phase 5: Model comparison |
| **L2.3** | No causal inference (correlation ≠ causation) | Domain knowledge required | Phase 5: Causal agents |
| **L2.4** | Inventory optimization assumes stationary demand | Safety stock buffers | Phase 4: Demand modeling |
| **L2.5** | Workforce productivity requires defined "output" metric | Manual input per role | Phase 4: Activity tracking |

### L3: AI Agents
| Limitation | Impact | Workaround | Future Fix |
|------------|--------|------------|------------|
| **L3.1** | Agents cannot execute actions (read-only tools) | Human creates action manually | Phase 4: Action execution tools |
| **L3.2** | No long-term memory across sessions (10-turn window) | Export/import context | Phase 3: Persistent memory |
| **L3.3** | Single-agent per query (limited multi-agent synthesis) | Ask follow-up questions | Phase 2: Parallel execution |
| **L3.4** | Groq dependency — no local/fallback model | Degraded mode with cached responses | Phase 3: Local model option |
| **L3.5** | Agents hallucinate if tools return empty results | "No data" handling in prompts | Improved prompt engineering |
| **L3.6** | No agent personalization (same for all users) | Workspace settings only | Phase 4: User preferences |

### L4: Action Centre
| Limitation | Impact | Workaround | Future Fix |
|------------|--------|------------|------------|
| **L4.1** | No notifications/reminders for due actions | Manual follow-up | Phase 3: Email/Slack alerts |
| **L4.2** | No approval workflow (proposed → approved auto) | Manual status change | Phase 3: Approval chains |
| **L4.3** | No action dependencies/critical path | Manual coordination | Phase 4: Dependency graph |
| **L4.4** | No recurring action templates | Recreate monthly | Phase 4: Templates |
| **L4.5** | Impact measurement only for KPIs with history | Manual before/after | Automated pre/post windows |

### L5: Growth Simulator
| Limitation | Impact | Workaround | Future Fix |
|------------|--------|------------|------------|
| **L5.1** | Linear lever assumptions (no elasticity curves) | Conservative estimates | Phase 4: Elasticity modeling |
| **L5.2** | No Monte Carlo in MVP (deterministic only) | Scenario comparison | Phase 4: Probabilistic |
| **L5.3** | Limited to 6 predefined levers | Custom scenario type | Phase 4: Lever builder |
| **L5.4** | No constraint optimization (maximize X subject to Y) | Manual iteration | Phase 5: Optimization agent |

### L6: Platform & UX
| Limitation | Impact | Workaround | Future Fix |
|------------|--------|------------|------------|
| **L6.1** | No authentication / multi-user | Single workspace URL | Phase 2: Auth system |
| **L6.2** | No role-based access control | All users see everything | Phase 2: RBAC |
| **L6.3** | No audit logging | N/A | Phase 3: Audit trail |
| **L6.4** | No data export API (UI only) | Manual CSV download | Phase 3: API endpoints |
| **L6.5** | No mobile app (responsive web only) | Browser on mobile | Phase 5: PWA / Native |
| **L6.6** | English only (no i18n) | N/A | Phase 4: i18n framework |

### L7: Security & Compliance
| Limitation | Impact | Workaround | Future Fix |
|------------|--------|------------|------------|
| **L7.1** | No encryption at rest (SQLite file) | Render disk encryption | Phase 2: SQLCipher / PG TDE |
| **L7.2** | No field-level encryption (PII) | Don't upload PII | Phase 3: Column encryption |
| **L7.3** | No SOC 2 / GDPR / HIPAA compliance | Not for regulated data | Phase 6: Compliance program |
| **L7.4** | No secrets rotation (Groq key static) | Manual rotation | Phase 2: Vault integration |
| **L7.5** | Single-tenant only (no data isolation) | Separate deployments | Phase 2: Multi-tenancy |

---

## Open Decisions Requiring Resolution

| # | Decision | Options | Recommendation | Blocked By |
|---|----------|---------|----------------|------------|
| **D1** | Default churn window | 60 / 90 / 120 days | 90 days (configurable) | PRD sign-off |
| **D2** | Demo dataset: synthetic vs. anonymized real | Synthetic (controllable) vs. Real (realistic) | Synthetic with realistic distributions | Design review |
| **D3** | Single-file vs. multi-file workspace import | Single (simpler) vs. Multi (complete) | Single per type, multi-type workspace | PRD sign-off |
| **D4** | Default Groq model | 8b (fast/cheap) vs 70b (smart) | 70b for agents, 8b for classification | Architecture sign-off |
| **D5** | Action Centre: personal vs. team visible | Personal only (MVP) vs. Team (future) | Personal only; team in Phase 2 | PRD sign-off |
| **D6** | Forecasting horizon default | 3 / 6 / 12 months | 12 months (configurable) | User research |
| **D7** | Currency handling | Single (USD) vs. Multi-currency | Single USD; multi in Phase 3 | Market research |
| **D8** | Timezone handling | UTC storage + user TZ display | UTC + browser TZ | Technical decision |
| **D9** | Decimal precision for money | 2 dp (cents) vs 4 dp (basis points) | 4 dp internal, 2 dp display | Finance review |
| **D10** | Agent response length limit | 500 / 1000 / 2000 tokens | 1000 tokens (configurable) | UX testing |

---

## Explicitly Out of Scope (MVP)

| Area | Items |
|------|-------|
| **Auth** | Login, signup, password reset, SSO, MFA, invitations, roles, permissions |
| **Multi-tenancy** | Workspaces, organizations, data isolation, billing |
| **Real-time Data** | API connectors, database replication, CDC, streaming, webhooks |
| **Advanced ML** | Custom model training, fine-tuning, AutoML, feature stores, MLOps |
| **Collaboration** | Comments, @mentions, threads, approval workflows, notifications |
| **Customization** | Custom dashboards, custom KPIs, custom agents, white-label, themes |
| **Integrations** | Shopify, QuickBooks, Xero, Salesforce, HubSpot, Snowflake, BigQuery |
| **Enterprise** | Audit logs, SSO, SCIM, SIEM, DLP, encryption keys, compliance reports |
| **Mobile** | Native iOS/Android, offline sync, push notifications |
| **Advanced Sim** | Monte Carlo, optimization, elasticity curves, constraint solving |
| **Data Governance** | Data lineage, catalog, quality rules, stewardship, retention policies |

---

## Dependency Risks

| Dependency | Risk | Mitigation |
|------------|------|------------|
| **Groq API** | Rate limits, downtime, pricing changes, model deprecation | Multi-model fallback, caching, local model research |
| **Prophet** | Maintenance status (Meta), Python 3.12+ compatibility | Pin version, test alternatives (NeuralProphet, statsforecast) |
| **Vercel/Render** | Pricing changes, service limits, region outages | Multi-cloud readiness, Terraform for portability |
| **SQLite** | Concurrency limits, no network access | Plan PG migration by Month 2 |
| **Tailwind/Next.js** | Breaking changes in major versions | Pin major versions, upgrade schedule |
| **Recharts** | Limited maintenance, bugs in edge cases | Wrapper components, fallback to Chart.js |

---

## Assumption Validation Plan

| Assumption | Validation Method | Timeline | Success Criteria |
|------------|-------------------|----------|------------------|
| A1.1: Export capability | User interviews (10 SMBs) | Week 1 | > 80% can export CSV/Excel |
| A1.3: Upload frequency | Survey + analytics | Week 4 | Median upload interval ≤ 7 days |
| A2.1: Groq latency | Load test (100 req) | Week 2 | p95 < 3s for 70b |
| A3.1: No-auth acceptance | Beta feedback (20 users) | Week 10 | < 20% request auth |
| A3.3: Action adoption | Track action creation rate | Week 12 | > 60% of recommendations → actions |
| A4.3: Simulator usefulness | User testing (5 scenarios) | Week 13 | > 4/5 rate "helpful for decisions" |

---

## Document Maintenance

- **Review cadence**: Bi-weekly during active development; monthly post-MVP
- **Owner**: Product Manager
- **Contributors**: Tech Lead, AI Engineer, UX Lead
- **Version control**: This file in Git; changes require PR with rationale
- **Deprecation**: Items moved to "Resolved" section with decision date and outcome

---

## Resolved Decisions (Archive)

| # | Decision | Outcome | Date | Author |
|---|----------|---------|------|--------|
| — | (None yet — MVP not started) | — | — | — |

*Decisions will be added here as they are resolved during development.*


---

## Phase 4 Storage & Ingestion Limitations

- **Local Filesystem Storage**: Uploaded CSVs are stored in local backend disk (`UPLOAD_DIR`, default `backend/storage/uploads`) using UUID4 filenames. Multi-instance cloud deployments will require shared object storage (e.g., S3/GCS) in a future phase.
- **CSV-Only Intake**: Phase 4 accepts validated `.csv` files up to `MAX_UPLOAD_SIZE_MB` (default `25` MB); Excel `.xlsx`/`.xls` parsing and multi-file relational fusion are deferred.
- **Sample Retail Limitations**:
  - `stock_on_hand_at_order` is an illustrative snapshot at order time, not full inventory movement history.
  - `employee_hours_for_order` reflects simulated allocations.
  - `employee_monthly_sales_target_inr` is recorded per transaction and must not be summed across orders as a monthly employee quota.
  - Missing values (`city`, `marketing_campaign`, `employee_hours_for_order`) are preserved and reported visibly rather than imputed as zero; literal `"None"` in `marketing_campaign` is preserved as a valid category.


---

## Phase 4 Local Storage & Ingestion Limitations

- **Local Filesystem Storage**: Uploaded CSV files are persisted under `backend/storage/uploads/` using server-generated UUID filenames (`<uuid>.csv`). In multi-instance or ephemeral container deployments (e.g., Render without a persistent disk), local upload files would not survive container restarts unless backed by a persistent volume or object storage (S3/GCS) in a future phase.
- **CSV Only**: Phase 4 ingestion accepts `.csv` files up to `MAX_UPLOAD_SIZE_MB` (default `25` MB); Excel (`.xlsx`/`.xls`) parsing is deferred to a later enhancement.
- **Retail Formula Validation Scope**: Formula consistency checks (`Revenue`, `COGS`, `Gross Profit`, `Net Profit`) execute automatically only when all 29 retail columns are present; generic CSVs receive structural, type-inference, missing-value, duplicate-row, and heuristic range/date checks.


---

## Phase 5 Analytics Scope & Assumptions

- **Deterministic Calculations Only**: Phase 5 uses pure Python, Pandas, and NumPy. ML forecasting, predictive churn scoring, and Groq LLM reasoning are deferred to Phase 6+.
- **Discount Observations**: Discount bucket comparisons (`No Discount`, `Low/Standard`, `High Discount >= threshold_pct`) summarize historical associations and do not imply causal price elasticity.
- **Customer Recency Baseline**: `days_since_last_order` is calculated relative to the latest `order_date` (`reference_date`) in the active dataset slice rather than wall-clock today, keeping historical demo datasets meaningful.
- **Inventory & Operations Disclaimers**: Stock indicators are point-in-time order snapshots broken deterministically on same-date ties (`same_date_tie_products` surfaced in warnings). Turnover, DOH, stockout dates, and monthly target attainment are intentionally omitted.


---

## Phase 6 Machine Learning Scope, Methodology & Limitations

- **Single-Year Seasonality Constraint**: The bundled retail dataset covers calendar year `2025` only (`2025-01-01` to `2025-12-31`). Multi-year seasonal cycles and annual holiday interactions cannot be empirically learned or verified from one year of data; forecast responses always attach an explicit single-year warning.
- **No Labelled Churn Ground Truth**: Because the dataset contains no verified customer churn indicator, ProfitPilot AI does **not** train a supervised churn classifier. Customer risk uses transparent rule-based inactivity thresholds informed by observed inter-purchase gap percentiles (`p50`/`p75`/`p90`).
- **Unsupervised Anomaly Interpretation**: Isolation Forest has no ground-truth fraud/error labels; supervised accuracy/precision/recall are not reported, and flagged items are presented as statistical outliers requiring human review rather than causal root-cause assertions.
- **Demand Prediction Exclusions**: SKU demand models predict weekly order quantities only and ignore `stock_on_hand_at_order`. SKUs with fewer than `12` active weeks or `20` timeline weeks are marked `insufficient` rather than receiving fabricated estimates.
- **Trusted Artifact Persistence**: Models serialize exclusively via `joblib` under server-controlled UUID filenames in `MODEL_DIR`; user-uploaded model artifacts are never supported or deserialized.


---

## Phase 7 AI Assistant Assumptions & Limitations

- **Single LLM Provider (Groq Only)**: All reasoning routes exclusively through Groq Chat Completions configured via backend `GROQ_API_KEY` and `GROQ_MODEL`. If unset or rate-limited, chat returns a clear error rather than fabricating answers.
- **Deterministic Backend Routing**: Rather than relying on model-specific native function calling across heterogeneous Groq models, the backend `agent_router.py` deterministically selects domain agents and read-only Python tools so tool execution works identically across all `GROQ_MODEL` options.
- **Human-in-the-Loop Execution Boundary**: Phase 7 agents operate strictly read-only and never modify inventory, prices, datasets, or customer communications automatically; recommendations always require explicit human review and approval.
- **Single-Workspace Conversations**: Conversations are isolated by `conversation_uid` without multi-user authentication (consistent with MVP single-workspace scope).
