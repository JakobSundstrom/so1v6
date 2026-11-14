#!/usr/bin/env bash
# Stoppar SITL och MAVProxy som startats av start_sim.sh.
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TS_BIN=${TS_BIN:-/home/box/tailscale/tailscale}
TS_SOCK=${TS_SOCK:-/home/box/tailscale/tailscaled.sock}
QGC_TCP=5770

stop_pidfile() {
  local file=$1 name=$2
  if [[ -f "$file" ]]; then
    local pid
    pid=$(cat "$file")
    if kill -0 "$pid" 2>/dev/null; then
      echo "Stoppar $name (PID $pid)"
      kill "$pid" 2>/dev/null || true
      for i in $(seq 1 20); do
        kill -0 "$pid" 2>/dev/null || break
        sleep 0.1
      done
      if kill -0 "$pid" 2>/dev/null; then
        kill -9 "$pid" 2>/dev/null || true
      fi
    fi
    rm -f "$file"
  fi
}

stop_pidfile "$SCRIPT_DIR/sitl.pid" "SITL"
stop_pidfile "$SCRIPT_DIR/mavproxy.pid" "MAVProxy"

# Städa ev. kvarvarande processer från den här simulatorn.
pkill -f "/workspace/ardupilot/build/sitl/bin/arducopter" 2>/dev/null || true
pkill -f "mavproxy.py --master=tcp:127.0.0.1:5760" 2>/dev/null || true

if [[ -S "$TS_SOCK" && -x "$TS_BIN" ]]; then
  # Ta bort ev. serve-regel för QGC-porten, lämna övrig Tailscale orörd.
  if "$TS_BIN" --socket="$TS_SOCK" serve status 2>/dev/null | grep -q ":${QGC_TCP}"; then
    echo "Tar bort tailscale serve för TCP $QGC_TCP"
    "$TS_BIN" --socket="$TS_SOCK" serve reset >/dev/null 2>&1 || true
  fi
fi

echo "Simulatorn är stoppad."
