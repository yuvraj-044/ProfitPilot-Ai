# ProfitPilot AI

**AI-Powered Business Growth and Decision Intelligence Platform**

---

## Overview

ProfitPilot AI transforms raw operational data into actionable business intelligence for growing businesses. The platform combines deterministic Python-based analytics with Groq-powered AI agents to deliver revenue optimization, customer intelligence, inventory management, workforce insights, and ML-powered predictive intelligence — all without requiring a data science team.

## Screenshots

### Sales Analytics Workspace
![ProfitPilot AI Sales Analytics](docs/screenshots/sales-analytics.jpg)

*Live workspace connected to the Python analytics engine (`profitpilot_retail_business.csv`), showing multi-dimensional date/segment filters, transparent missing-value reporting without zero-imputation, and deterministic KPI cards (`Total Sales Revenue`, `Unique Orders & Units`, `Average Order Value`, and `Average Discount Rate`).*

## Core Capabilities

| Capability | Description |
|------------|-------------|
| **Business Performance Analytics** | Real-time KPI dashboards with revenue, profit, margin, and growth metrics |
| **Revenue Leakage Detection** | Automated identification of margin erosion, discount abuse, and pricing gaps |
| **Customer Intelligence** | Segmentation, lifetime value, churn risk, and behavioral patterns |
| **Inventory Intelligence** | Stock optimization, turnover analysis, dead stock identification |
| **Workforce Intelligence** | Productivity analytics, scheduling optimization, labor cost analysis |
| **Sales Forecasting** | ML-powered predictions with confidence intervals |
| **Customer Churn Analysis** | Early warning system with intervention recommendations |
| **AI-Powered Recommendations** | Context-aware actions prioritized by ROI impact |
| **Business Action Centre** | Track, assign, and measure improvement initiatives |
| **Growth Simulator** | Scenario modeling for strategic decision-making |

## Technology Stack

| Layer | Technology |
|-------|------------|
| **Frontend** | Next.js 14, React 18, TypeScript, Tailwind CSS |
| **Backend** | Python 3.11+, FastAPI, Pandas, NumPy, Scikit-learn |
| **AI/ML** | Groq API (exclusive LLM provider), Custom Agent Orchestration |
| **Database** | SQLite (MVP), PostgreSQL-compatible architecture |
| **Visualization** | Recharts, Framer Motion |
| **Deployment** | Vercel (Frontend), Render (Backend) |

## AI Architecture

- **Provider**: Groq API exclusively (`https://api.groq.com/openai/v1`)
- **Model**: Configurable via `GROQ_MODEL` environment variable
- **Orchestration**: Central AI orchestrator with 6 specialized business agents
- **Calculation**: Python handles all financial/business calculations; LLM handles reasoning and coordination only

## Quick Start (macOS)

### 1. Backend (FastAPI + SQLite + Groq SDK)

```bash
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# For AI Business Assistant endpoints: set GROQ_API_KEY and GROQ_MODEL in backend/.env
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Frontend (Next.js App Router)

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) for the application and [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) for FastAPI OpenAPI docs.

See [backend/README.md](backend/README.md) and [frontend/README.md](frontend/README.md) for detailed setup and test commands.

## Live Deployment

- **Frontend (Vercel):** [https://profitpilot--ai.vercel.app](https://profitpilot--ai.vercel.app)
- **Backend API (Render):** [https://profitpilot-ai-backend.onrender.com](https://profitpilot-ai-backend.onrender.com)
- **Backend Swagger Docs:** [https://profitpilot-ai-backend.onrender.com/docs](https://profitpilot-ai-backend.onrender.com/docs)
- **Backend Health Check:** [https://profitpilot-ai-backend.onrender.com/api/health](https://profitpilot-ai-backend.onrender.com/api/health)

## Deployment (Vercel + Render)

- **Backend (Render Web Service):**
  - **Root Directory:** repository root (`.`) so `sample_data/profitpilot_retail_business.csv` stays bundled alongside `backend/`
  - **Build Command:** `pip install -r backend/requirements.txt`
  - **Start Command:** `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
  - **Health Check Path:** `/api/health`
  - **Environment Variables:** `APP_ENV=production`, `PYTHON_VERSION=3.11.15`, `FRONTEND_URL=https://<your-vercel-domain>`, `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_BASE_URL=https://api.groq.com/openai/v1`, `MAX_UPLOAD_SIZE_MB=25`
- **Frontend (Vercel):**
  - **Root Directory:** `frontend`
  - **Environment Variable (`Config`):** `NEXT_PUBLIC_API_BASE_URL=https://<your-render-service>.onrender.com` (never place `GROQ_API_KEY` or `NEXT_PUBLIC_GROQ_*` in Vercel)

See [Production Readiness Checklist](docs/PRODUCTION_READINESS_CHECKLIST.md) for pre-deploy verification and persistent storage notes.

## Documentation

| Document | Description |
|----------|-------------|
| [Project Overview](docs/PROJECT_OVERVIEW.md) | Vision, users, value proposition, scope |
| [PRD](docs/PRD.md) | Product Requirements Document with detailed specs |
| [Features](docs/FEATURES.md) | Feature catalog with MVP vs. future classification |
| [System Architecture](docs/SYSTEM_ARCHITECTURE.md) | Technical architecture with Mermaid diagrams |
| [AI Agent Design](docs/AI_AGENT_DESIGN.md) | Agent specifications, tools, orchestration |
| [Database Schema](docs/DATABASE_SCHEMA.md) | Data models, relationships, migration strategy |
| [Data Dictionary](docs/DATA_DICTIONARY.md) | Sample retail dataset schema, formulas, and NA/`"None"` rules |
| [API Specification](docs/API_SPECIFICATION.md) | REST endpoints, request/response schemas |
| [UI/UX Guidelines](docs/UI_UX_GUIDELINES.md) | Design system, components, accessibility |
| [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md) | Phased delivery plan with milestones |
| [Testing Strategy](docs/TESTING_STRATEGY.md) | Test pyramid, coverage targets, CI/CD |
| [Assumptions & Limitations](docs/ASSUMPTIONS_AND_LIMITATIONS.md) | Known constraints and open decisions |
| [Phase 9 Review Report](docs/PHASE_9_REVIEW_REPORT.md) | System-wide audit, testing & security hardening report |
| [Production Readiness Checklist](docs/PRODUCTION_READINESS_CHECKLIST.md) | Pre-deployment verification checklist |

## Design Philosophy

**Editorial Industrial Intelligence** — A distinct visual language avoiding generic AI dashboard aesthetics.

| Color | Hex | Usage |
|-------|-----|-------|
| Canvas | `#F4F0E8` | Primary background |
| Ink | `#24251F` | Primary text, borders |
| Signal | `#C6F36B` | Primary actions, success, highlights |
| Alert | `#E76B4A` | Warnings, destructive actions, urgency |
| Accent | `#806B86` | Secondary actions, AI-powered elements |

## Security Principles

- **API Keys**: Groq API key exists only in backend environment variables
- **No Frontend Exposure**: Keys never sent to or accessible from frontend
- **No Secrets in Code**: Never committed, never logged
- **Human-in-the-Loop**: Consequential actions require human approval
- **Data Validation**: All uploaded data treated as untrusted
- **Agent Permissions**: Restricted tool access per agent role

## Project Status

**Phases 1–7 & Phase 9.1 Security Audit Complete** — Foundation, Editorial Design System, Data Ingestion & Dataset Management (`/data`), Deterministic Business Analytics Engine (`/`, `/sales`, `/finance`, `/customers`, `/inventory`), Machine Learning & Predictive Intelligence (`/predictions`), Groq-Powered Multi-Agent AI Business Assistant (`/assistant`), and system-wide testing/security hardening are implemented. Phase 8 (`/actions` Business Action Centre & `/simulator` Growth Simulator backend execution) currently has UI shells pending backend integration.

## License

Proprietary — All rights reserved.
