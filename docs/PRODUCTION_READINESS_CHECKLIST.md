# ProfitPilot AI — Production Readiness Checklist

**Scope**: Pre-Deployment Verification Checklist (Do Not Deploy Until Checked Off)

---

## 1. Environment & Secret Configuration
- [ ] `APP_ENV=production` set in backend runtime environment.
- [ ] `GROQ_API_KEY` stored exclusively in backend secret manager / host environment (never committed to Git or placed in `frontend/`).
- [ ] `GROQ_MODEL` set to an active, supported Groq Chat Completions model (e.g., `llama-3.3-70b-versatile`).
- [ ] `GROQ_BASE_URL=https://api.groq.com/openai/v1` verified.
- [ ] Confirmed zero `NEXT_PUBLIC_GROQ_*` or secret environment variables exist in `frontend/`.
- [ ] `NEXT_PUBLIC_API_BASE_URL` points to HTTPS backend API URL.

## 2. Database & Migration Strategy
- [ ] Persistent volume or managed PostgreSQL/SQLite storage configured for `DATABASE_URL`.
- [ ] Startup `init_db()` verified to create `datasets`, `ml_models`, `conversations`, and `conversation_messages` tables + `uq_datasets_single_active` index.
- [ ] Automated daily backup snapshot enabled for database file/instance prior to schema upgrades.
- [ ] Introduce Alembic migrations before multi-developer or production schema evolutions.

## 3. Sample Data & File Storage
- [ ] `sample_data/profitpilot_retail_business.csv` bundled read-only (`SHA-256: ba6bc2bfdde6a21bb3d480787724fbb9fbc15ee0b25877cf35bab89a3b915800`).
- [ ] Persistent volume mounted for `UPLOAD_DIR` (`backend/storage/uploads`) and `MODEL_DIR` (`backend/storage/models`) so uploads and `.joblib` artifacts survive container restarts.
- [ ] `MAX_UPLOAD_SIZE_MB=25` enforced on FastAPI AND reverse proxy (`client_max_body_size`).

## 4. Security, CORS & Access Model
- [ ] `FRONTEND_URL` restricted strictly to production domain (remove localhost origins in production overrides or restrict via environment).
- [ ] HTTPS/TLS termination enabled in front of both Next.js and FastAPI.
- [ ] Security headers (`Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`) configured at ingress/reverse proxy.
- [ ] Reviewed single-workspace no-login trust model: if deploying publicly beyond private/internal network, add reverse-proxy/SSO authentication in front of `/api/*`.
- [ ] Verified uploaded `.csv` and `.joblib` paths resolve strictly inside `UPLOAD_DIR` and `MODEL_DIR`.
- [ ] Evaluate upgrading `next@14.2.18` -> patched LTS/16.x cleanly before exposing Next.js server dynamically.

## 5. Backend Startup & Frontend Build
- [ ] Backend verification passes: `cd backend && ruff check app tests && ./venv/bin/pytest -v`.
- [ ] Frontend verification passes: `cd frontend && npm run lint && npm run typecheck && npm run build`.
- [ ] Multi-worker caveat checked: if running Uvicorn with `--workers > 1`, replace in-process `MLModelService._active_jobs` lock with distributed/DB lock.

## 6. Logging, Error Handling & Monitoring
- [ ] Uptime checks configured against `GET /api/health` (verifies backend, SQLite, sample CSV, and Groq config status without consuming LLM tokens).
- [ ] Structured application logging captures request errors and Groq status codes (`401`/`429`/`503`) without logging `GROQ_API_KEY` or user PII.
- [ ] Rate limiting configured at API gateway/reverse proxy for `POST /api/ai/chat`, `POST /api/ml/*/train`, and `POST /api/datasets/upload`.

## 7. Feature Completeness Gate
- [ ] Phases 1–7 verified end-to-end.
- [ ] Decision recorded on whether Phase 8 (**Business Action Centre** & **Growth Simulator** backend integration) is required before production launch or hidden/gated cleanly.
