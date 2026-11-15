#!/usr/bin/env bash
# Stoppar ruttplaneraren. Rör inte SITL, MAVProxy eller tailscale serve.
set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PID_FILE="$SCRIPT_DIR/app.pid"

if [[ -f "$PID_FILE" ]]; then
  pid=$(cat "$PID_FILE")
  if kill -0 "$pid" 2>/dev/null; then
    echo "Stoppar ruttplaneraren (PID $pid)"
    kill "$pid" 2>/dev/null || true
    for i in $(seq 1 20); do
      kill -0 "$pid" 2>/dev/null || break
      sleep 0.1
    done
    if kill -0 "$pid" 2>/dev/null; then
      kill -9 "$pid" 2>/dev/null || true
    fi
  fi
  rm -f "$PID_FILE"
fi
# Städa ev. kvarvarande server från den här appen, inget annat.
pkill -f "python3 -m app.server" 2>/dev/null || true
echo "Ruttplaneraren är stoppad. (SITL och tailscale serve lämnade orörda)"
