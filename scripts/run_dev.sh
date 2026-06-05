#!/usr/bin/env bash
set -e

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# Start the WhatsApp bridge in background if Node.js is available
if command -v node &>/dev/null && [ -f bridge/package.json ]; then
  echo "Starting WhatsApp bridge..."
  WHATSAPP_BRIDGE_SECRET="${WHATSAPP_BRIDGE_SECRET:-changeme}" node bridge/index.js &
  BRIDGE_PID=$!
  trap "kill $BRIDGE_PID 2>/dev/null" EXIT
else
  echo "Node.js not found — skipping WhatsApp bridge"
fi

echo "Starting FastAPI (uvicorn)..."
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
