#!/usr/bin/env bash

set -euo pipefail
export COMPOSE_PROGRESS=plain

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
APP_DIR="$ROOT_DIR/app"
BACKEND_ENV="$BACKEND_DIR/.env"
APP_ENV="$APP_DIR/.env"
API_BASE_URL="http://127.0.0.1:8000"
WEB_PORT="${WEB_PORT:-7357}"
MODE="${1:-start}"

read_env_value() {
  local file="$1"
  local key="$2"
  awk -F= -v wanted="$key" '$1 == wanted {sub(/^[^=]*=/, ""); print; exit}' "$file" \
    | sed -e 's/^"//' -e 's/"$//' -e "s/^'//" -e "s/'$//"
}

fail() {
  echo "[run] ERROR: $*" >&2
  exit 1
}

command -v docker >/dev/null 2>&1 || fail "Docker is required."
docker compose version >/dev/null 2>&1 || fail "Docker Compose plugin is required."
command -v flutter >/dev/null 2>&1 || fail "Flutter is required."
command -v curl >/dev/null 2>&1 || fail "curl is required."

case "$MODE" in
  start|--check|--backend-only) ;;
  *) fail "Usage: ./run.sh [--check|--backend-only]" ;;
esac

[ -f "$BACKEND_ENV" ] || fail "Missing backend/.env. Copy backend/.env.example and set real secrets first."

postgres_password="$(read_env_value "$BACKEND_ENV" POSTGRES_PASSWORD)"
auth_secret="$(read_env_value "$BACKEND_ENV" AUTH_SECRET)"

[ -n "$postgres_password" ] || fail "POSTGRES_PASSWORD is empty in backend/.env."
[ "$postgres_password" != "CHANGE_ME_TO_A_STRONG_PASSWORD" ] || fail "Replace the PostgreSQL password in backend/.env."
[ -n "$auth_secret" ] || fail "AUTH_SECRET is empty in backend/.env."
[ "$auth_secret" != "replace-with-a-long-random-secret" ] || fail "Replace AUTH_SECRET in backend/.env."

google_client_id=""
backend_google_client_id="$(read_env_value "$BACKEND_ENV" GOOGLE_WEB_CLIENT_ID)"
if [ -f "$APP_ENV" ]; then
  google_client_id="$(read_env_value "$APP_ENV" GOOGLE_APP_CLIENT_ID)"
  if [[ "$google_client_id" == YOUR_* ]]; then
    google_client_id=""
  fi
fi
if [ -n "$google_client_id" ] && [ "$google_client_id" != "$backend_google_client_id" ]; then
  fail "GOOGLE_APP_CLIENT_ID in app/.env must match GOOGLE_WEB_CLIENT_ID in backend/.env."
fi

(
  cd "$BACKEND_DIR"
  docker compose config --quiet
)

if [ "$MODE" = "--check" ]; then
  echo "[run] Configuration is valid. App data uses the local PostgreSQL backend."
  exit 0
fi

echo "[run] Starting PostgreSQL, Redis, Ollama and local email inbox..."
(
  cd "$BACKEND_DIR"
  docker compose up -d --wait db redis ollama mailpit
  docker compose build backend
  docker compose run --rm backend alembic upgrade head
  docker compose up -d --wait backend
)

curl --fail --silent --show-error --max-time 5 "$API_BASE_URL/health" >/dev/null \
  || fail "Backend health check failed at $API_BASE_URL/health."

if ! (
  cd "$BACKEND_DIR"
  docker compose exec -T backend python -c \
    'from src.agents.rag_retriever import get_intent_retriever; matches = get_intent_retriever().retrieve("ghi sổ chi cà phê muối", limit=1); assert matches, "RAG index returned no matches"; print("[run] RAG intent corpus is ready.")'
); then
  fail "RAG corpus is missing or could not be loaded by the backend."
fi

ollama_model="$(read_env_value "$BACKEND_ENV" OLLAMA_MODEL)"
ollama_model="${ollama_model:-qwen2.5:3b}"
echo "[run] Ensuring Ollama model $ollama_model is available..."
(
  cd "$BACKEND_DIR"
  if ! docker compose exec -T ollama ollama show "$ollama_model" >/dev/null 2>&1; then
    docker compose exec -T ollama ollama pull "$ollama_model"
  fi
)

echo "[run] Backend: $API_BASE_URL"
echo "[run] Local verification emails: http://127.0.0.1:8025"
if [ "$MODE" = "--backend-only" ]; then
  exit 0
fi

echo "[run] Starting Flutter Web at http://localhost:$WEB_PORT"
cd "$APP_DIR"
flutter pub get
flutter_args=(
  run -d chrome
  --web-hostname localhost
  --web-port "$WEB_PORT"
  "--dart-define=API_BASE_URL=$API_BASE_URL"
)
if [ -n "$google_client_id" ]; then
  flutter_args+=("--dart-define=GOOGLE_APP_CLIENT_ID=$google_client_id")
fi
exec flutter "${flutter_args[@]}"
