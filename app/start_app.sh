#!/usr/bin/env bash
# Startar ruttplaneraren på 127.0.0.1:8080.
# Publicera med --expose-tailscale (lägger till TCP 8080, rör inte 5770).
# Stoppa med: ./app/stop_app.sh
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
LOG_DIR="$REPO_DIR/logs/app"
PID_FILE="$SCRIPT_DIR/app.pid"
TS_BIN=${TS_BIN:-/home/box/tailscale/tailscale}
TS_SOCK=${TS_SOCK:-/home/box/tailscale/tailscaled.sock}
BIND=${BIND:-127.0.0.1}
PORT=${PORT:-8080}
EXPOSE_TAILSCALE=0

usage() {
  cat <<HELP
Användning: $0 [--expose-tailscale] [--port N]

  --expose-tailscale   Lägg till 'tailscale serve --bg --tcp $PORT'
                       mot tcp://127.0.0.1:$PORT. Tar inte bort den
                       befintliga serve-regeln för QGC på TCP 5770.
  --port N             Lokal port (standard $PORT)

Miljövariabler: BIND, PORT, TS_BIN, TS_SOCK
HELP
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --expose-tailscale) EXPOSE_TAILSCALE=1; shift ;;
    --port) PORT="${2:?}"; shift 2 ;;
    --port=*) PORT="${1#--port=}"; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Okänd flagga: $1" >&2; usage; exit 2 ;;
  esac
done

mkdir -p "$LOG_DIR"
cd "$REPO_DIR"

if [[ -f "$PID_FILE" ]]; then
  old=$(cat "$PID_FILE")
  if kill -0 "$old" 2>/dev/null; then
    echo "Ruttplaneraren kör redan (PID $old)."
    exit 0
  fi
  rm -f "$PID_FILE"
fi

if ss -ltn 2>/dev/null | grep -qE ":${PORT} "; then
  echo "Port $PORT är upptagen." >&2
  exit 1
fi

echo "Startar ruttplanerare på ${BIND}:${PORT} ..."
# setsid så processen överlever ett kortlivat agentskal.
setsid nohup python3 -m app.server --bind "$BIND" --port "$PORT" \
  >>"$LOG_DIR/planner.stdout.log" 2>&1 < /dev/null &
echo $! > "$PID_FILE"
sleep 0.4
if ! kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
  echo "Processen dog direkt. Se $LOG_DIR/planner.stdout.log" >&2
  exit 1
fi
echo "PID $(cat "$PID_FILE"). Logg: $LOG_DIR/planner.log"

if [[ "$EXPOSE_TAILSCALE" -eq 1 ]]; then
  echo "Lägger till tailscale serve för TCP $PORT (lämnar 5770 orörd) ..."
  "$TS_BIN" --socket="$TS_SOCK" serve --bg --tcp "$PORT" "tcp://127.0.0.1:${PORT}"
  "$TS_BIN" --socket="$TS_SOCK" serve status || true
fi

echo "Lokal URL:  http://${BIND}:${PORT}"
echo "Tailnet:    http://<app-tailscale-ip>:${PORT}  (kräver serve)"
