#!/usr/bin/env bash
# Unified standalone launcher for Voice Studio (Voicebox Studio UI + Bundled Mimvox Engine)
# 100% self-contained inside this directory — zero external repo dependencies.
#
# Usage:
#   ./start.sh                 # Auto: uses real Mimvox ML runtime if installed, else demo stub
#   ./start.sh --demo          # Force fast demo engine (no ML weights needed)
#   ./start.sh --real          # Require real Mimvox ML runtime (fail if not installed)
#   MIMVOX_PORT=8766 STUDIO_PORT=17493 ./start.sh
set -euo pipefail
umask 077

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MIMVOX_HOME="$ROOT_DIR/engines/mimvox"
MIMVOX_BIN="${MIMVOX_BIN:-$MIMVOX_HOME/bin/mimvox-server}"
MIMVOX_DATA_DIR="${MIMVOX_DATA:-$ROOT_DIR/data/mimvox}"
# Default 8766 avoids colliding with AnhEmEverlas Studio MCP on 8765
MIMVOX_PORT="${MIMVOX_PORT:-8766}"
STUDIO_PORT="${STUDIO_PORT:-17493}"
HOST="${VOICE_STUDIO_HOST:-127.0.0.1}"
MODE="auto"

for arg in "$@"; do
  case "$arg" in
    --demo) MODE="demo" ;;
    --real) MODE="real" ;;
    *) echo "Unknown argument: $arg (expected --demo or --real)" >&2; exit 2 ;;
  esac
done

# Validate ports are numeric
if ! [[ "$MIMVOX_PORT" =~ ^[0-9]+$ ]] || ! [[ "$STUDIO_PORT" =~ ^[0-9]+$ ]]; then
  echo "[voice-studio] ERROR: MIMVOX_PORT and STUDIO_PORT must be numeric" >&2
  exit 2
fi

# Fail fast if binding off-loopback without VOICEBOX_API_KEY
case "$HOST" in
  127.0.0.1|localhost|::1) ;;
  *)
    if [[ -z "${VOICEBOX_API_KEY:-}" ]]; then
      echo "[voice-studio] ERROR: Binding VOICE_STUDIO_HOST=$HOST off-loopback requires VOICEBOX_API_KEY to be set." >&2
      exit 1
    fi
    ;;
esac

# Bracket IPv6 literals for URLs and --bind
if [[ "$HOST" == *:* ]]; then
  URL_HOST="[$HOST]"
else
  URL_HOST="$HOST"
fi

PY_BIN="$ROOT_DIR/backend/.venv/bin/python"
if [[ ! -x "$PY_BIN" ]]; then
  echo "[voice-studio] ERROR: Voice Studio Python venv not found at $PY_BIN" >&2
  exit 1
fi

MIMVOX_PID=""
STUDIO_PID=""

cleanup() {
  echo ""
  echo "[voice-studio] Shutting down unified stack..."
  if [[ -n "$STUDIO_PID" ]] && kill -0 "$STUDIO_PID" 2>/dev/null; then
    kill "$STUDIO_PID" 2>/dev/null || true
    wait "$STUDIO_PID" 2>/dev/null || true
  fi
  if [[ -n "$MIMVOX_PID" ]] && kill -0 "$MIMVOX_PID" 2>/dev/null; then
    kill "$MIMVOX_PID" 2>/dev/null || true
    wait "$MIMVOX_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

# Ensure built web SPA is linked to ./frontend
if [[ ! -e "$ROOT_DIR/frontend" && -d "$ROOT_DIR/web/dist" ]]; then
  ln -s "web/dist" "$ROOT_DIR/frontend"
fi

mkdir -p "$ROOT_DIR/data" "$MIMVOX_DATA_DIR"
chmod 700 "$ROOT_DIR/data" "$MIMVOX_DATA_DIR"

REAL_RUNTIME="$MIMVOX_DATA_DIR/runtime.toml"
USE_DEMO=0
if [[ "$MODE" == "demo" ]]; then
  USE_DEMO=1
elif [[ "$MODE" == "real" ]]; then
  if [[ ! -f "$REAL_RUNTIME" ]]; then
    echo "[voice-studio] ERROR: real Mimvox runtime not found at $REAL_RUNTIME" >&2
    echo "Install it with: \"$MIMVOX_HOME/setup.sh\" --data-dir \"$MIMVOX_DATA_DIR\" --skip-toolchain --yes" >&2
    exit 1
  fi
else
  if [[ ! -f "$REAL_RUNTIME" ]]; then
    USE_DEMO=1
  fi
fi

if [[ "$USE_DEMO" -eq 1 ]]; then
  ACTIVE_MIMVOX_DATA="$ROOT_DIR/data/mimvox-demo"
  mkdir -p "$ACTIVE_MIMVOX_DATA"
  chmod 700 "$ACTIVE_MIMVOX_DATA"
else
  ACTIVE_MIMVOX_DATA="$MIMVOX_DATA_DIR"
fi

# Ensure a per-install 0600 Bearer token exists for --require-token on mimvox-server
mkdir -p "$ACTIVE_MIMVOX_DATA/api"
chmod 700 "$ACTIVE_MIMVOX_DATA/api"
TOKEN_FILE="$ACTIVE_MIMVOX_DATA/api/token"
if [[ ! -f "$TOKEN_FILE" ]]; then
  "$PY_BIN" -c 'import secrets, sys; open(sys.argv[1], "w", encoding="utf-8").write(secrets.token_urlsafe(32))' "$TOKEN_FILE"
  chmod 600 "$TOKEN_FILE"
fi
MIMVOX_TOKEN="$(tr -d '\r\n' < "$TOKEN_FILE")"

# Start bundled Mimvox engine server
if [[ ! -x "$MIMVOX_BIN" ]]; then
  echo "[voice-studio] ERROR: bundled mimvox-server binary not found at $MIMVOX_BIN" >&2
  exit 1
fi

if [[ "$USE_DEMO" -eq 1 ]]; then
  "$PY_BIN" -c 'import json, sys; open(sys.argv[1], "w", encoding="utf-8").write(f"[python]\nengine = {json.dumps(sys.argv[2])}\n")' \
    "$ACTIVE_MIMVOX_DATA/runtime.toml" "$PY_BIN"
  echo "[voice-studio] Starting bundled mimvox-server (DEMO mode, sandboxed RPC + token auth) on http://$URL_HOST:$MIMVOX_PORT"
  MIMVOX_DATA="$ACTIVE_MIMVOX_DATA" \
  MIMVOX_RUNTIME="$ACTIVE_MIMVOX_DATA/runtime.toml" \
  MIMVOX_ENGINE_SRC="$MIMVOX_HOME/crates/desktop/examples/fake_engine_src" \
    "$MIMVOX_BIN" --bind "$URL_HOST:$MIMVOX_PORT" --sandbox-rpc --require-token --data-dir "$ACTIVE_MIMVOX_DATA" &
  MIMVOX_PID=$!
else
  echo "[voice-studio] Starting bundled mimvox-server (REAL ML engine, sandboxed RPC + token auth) on http://$URL_HOST:$MIMVOX_PORT"
  MIMVOX_DATA="$ACTIVE_MIMVOX_DATA" \
  MIMVOX_RUNTIME="$REAL_RUNTIME" \
  MIMVOX_ENGINE_SRC="$MIMVOX_HOME/engine/src" \
  MIMVOX_OMNIVOICE_FIRST_STEPS="${MIMVOX_OMNIVOICE_FIRST_STEPS:-32}" \
  MIMVOX_OMNIVOICE_STEPS="${MIMVOX_OMNIVOICE_STEPS:-32}" \
    "$MIMVOX_BIN" --bind "$URL_HOST:$MIMVOX_PORT" --sandbox-rpc --require-token --data-dir "$ACTIVE_MIMVOX_DATA" &
  MIMVOX_PID=$!
fi

MIMVOX_READY=0
for _ in $(seq 1 90); do
  if ! kill -0 "$MIMVOX_PID" 2>/dev/null; then
    echo "[voice-studio] ERROR: mimvox-server exited unexpectedly during startup." >&2
    exit 1
  fi
  if curl -sf -H "Authorization: Bearer $MIMVOX_TOKEN" "http://$URL_HOST:$MIMVOX_PORT/health" >/dev/null 2>&1; then
    MIMVOX_READY=1
    break
  fi
  sleep 0.5
done

if [[ "$MIMVOX_READY" -ne 1 ]]; then
  echo "[voice-studio] ERROR: mimvox-server failed to become healthy within 45s." >&2
  exit 1
fi

echo "[voice-studio] Starting Voice Studio API + Web UI on http://$URL_HOST:$STUDIO_PORT"
echo "[voice-studio]   Studio UI:      http://$URL_HOST:$STUDIO_PORT/"
echo "[voice-studio]   Mimvox Bridge:  http://$URL_HOST:$STUDIO_PORT/mimvox/health"
echo "[voice-studio]   Mimvox Docs:    http://$URL_HOST:$MIMVOX_PORT/docs"
echo "[voice-studio]   OpenAI TTS API: http://$URL_HOST:$STUDIO_PORT/v1/audio/speech"

cd "$ROOT_DIR"
MIMVOX_REQUIRE_RVC="${MIMVOX_REQUIRE_RVC:-0}" \
MIMVOX_VOICE_MATCH="${MIMVOX_VOICE_MATCH:-0.0}" \
MIMVOX_EXPRESSIVENESS="${MIMVOX_EXPRESSIVENESS:-0.65}" \
MIMVOX_SPEED="${MIMVOX_SPEED:-1.04}" \
MIMVOX_ACOUSTIC_MATCH="${MIMVOX_ACOUSTIC_MATCH:-1}" \
MIMVOX_DATA="$ACTIVE_MIMVOX_DATA" \
MIMVOX_URL="http://$URL_HOST:$MIMVOX_PORT" \
  "$PY_BIN" -m uvicorn backend.main:app \
    --host "$HOST" \
    --port "$STUDIO_PORT" &
STUDIO_PID=$!

wait "$STUDIO_PID"
