# ProfitPilot AI — Frontend

Next.js (App Router, TypeScript, Tailwind CSS) application shell for ProfitPilot AI (Phase 1 Foundation).

## Prerequisites (macOS)

- Node.js 20+ (tested with Node.js v24.19.0)
- npm 10+

## Local Setup & Run Commands (macOS)

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

## Environment Variables

Create `frontend/.env.local` from `frontend/.env.example`:

```bash
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
```

- `NEXT_PUBLIC_API_BASE_URL` must contain only the FastAPI backend URL.
- Never place `GROQ_API_KEY` or any `NEXT_PUBLIC_GROQ_API_KEY` in frontend environment files.

## Verification Commands

```bash
cd frontend
npm run lint
npm run typecheck
npm run build
```
