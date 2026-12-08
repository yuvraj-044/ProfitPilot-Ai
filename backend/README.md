# ProfitPilot AI — Backend

FastAPI backend for ProfitPilot AI (Phase 1 Foundation).

## Prerequisites (macOS)

- Python 3.11+ (tested with Python 3.11.15)
- `sample_data/profitpilot_retail_business.csv` present in repository root

## Local Setup & Run Commands (macOS)

```bash
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
# Optional for Phase 2+ LLM features: set GROQ_API_KEY and GROQ_MODEL in .env
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

> If `python3.11` is your default `python3`, `python3 -m venv venv` works identically.

## Key Environment Variables

| Variable | Required | Default | Notes |
|----------|----------|---------|-------|
| `GROQ_API_KEY` | No (Phase 1) | `""` | Backend-only; never expose to frontend |
| `GROQ_MODEL` | No (Phase 1) | `""` | Controls Groq model selection |
| `GROQ_BASE_URL` | Yes | `https://api.groq.com/openai/v1` | Official Groq API base URL |
| `DATABASE_URL` | Yes | `sqlite:///./profitpilot.db` | SQLite database path |
| `FRONTEND_URL` | Yes | `http://localhost:3000` | Allowed CORS origin |
| `BACKEND_HOST` | Yes | `127.0.0.1` | Uvicorn bind host |
| `BACKEND_PORT` | Yes | `8000` | Uvicorn bind port |

## Implemented Endpoints (Phase 1)

- `GET /` and `GET /api` — Basic project metadata
- `GET /api/health` — Application, backend, SQLite, dataset, and Groq config status
- `GET /api/health/groq` — Groq provider configuration check (makes no LLM requests)
- `GET /api/datasets/sample` — Sample dataset availability and validation summary
- `GET /api/datasets/sample/preview` — Bounded row preview (`limit` 1..50, `offset` >= 0)
- `POST /api/datasets/sample/load` — Idempotent sample dataset registration in SQLite

## Running Tests

```bash
cd backend
source venv/bin/activate
pytest -v
```
