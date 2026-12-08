#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "==> Running backend tests..."
(cd "$ROOT_DIR/backend" && ./venv/bin/pytest -v)

echo "==> Running frontend lint, typecheck, and production build..."
(cd "$ROOT_DIR/frontend" && npm run lint && npm run typecheck && npm run build)

echo "==> Phase 1 verification complete."
