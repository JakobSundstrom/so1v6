#!/usr/bin/env bash
# Startar bara arducopter, fristående. Rör inte MAVProxy, 5770 eller tailscale.
# Används av relocate_home.py när hemmet ska flyttas.
# Argument: LAT LON ALT HDG [SPEEDUP]
set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
ARDUPILOT=${ARDUPILOT:-/workspace/ardupilot}
SITL_BIN=${SITL_BIN:-"$ARDUPILOT/build/sitl/bin/arducopter"}
BASE_DEFAULTS=${BASE_DEFAULTS:-"$ARDUPILOT/Tools/autotest/default_params/copter.parm"}
SO1V6_PARMS=${SO1V6_PARMS:-"$SCRIPT_DIR/params/so1v6_tattu2200.parm"}
FRAME_REL=${FRAME_REL:-../../sim/frames/so1v6.json}
LOG_DIR="$REPO_DIR/logs/sim"
PID_FILE="$SCRIPT_DIR/sitl.pid"
DAEMONIZE="$SCRIPT_DIR/daemonize_exec.py"

LAT=${1:?lat}
LON=${2:?lon}
ALT=${3:?alt}
HDG=${4:?hdg}
SPEEDUP=${5:-1}

if [[ ! -f "$SITL_BIN" ]]; then
  echo "Hittar inte SITL-binären: $SITL_BIN" >&2
  exit 1
fi
mkdir -p "$LOG_DIR"

# Dubbelfork + setsid: arducopter adopteras av tillsynen (ppid 54) redan
# innan det här skriptet avslutas, samma typ av fristående läge som
# ruttplaneraren och MAVProxy. setsid+nohup i bakgrunden räcker inte här —
# processen blir kvar som barn och dör när skalet går ur.
SITL_PID=$(python3 "$DAEMONIZE" --log "$LOG_DIR/sitl.log" --chdir "$LOG_DIR" -- \
  "$SITL_BIN" \
  --model "bfx:${FRAME_REL}" \
  --speedup "$SPEEDUP" \
  --home "${LAT},${LON},${ALT},${HDG}" \
  --serial0 tcp:0 \
  -I0 \
  --defaults "${BASE_DEFAULTS},${SO1V6_PARMS}")
echo "$SITL_PID" >"$PID_FILE"
echo "Startade SITL PID $SITL_PID (ppid=$(awk '/PPid/{print $2}' /proc/$SITL_PID/status 2>/dev/null || echo '?'))"

port_is_listening() {
  ss -lnt 2>/dev/null | awk '{print $4}' | grep -qE "[:(]$1$"
}

ready=0
for i in $(seq 1 75); do
  if port_is_listening 5760 && port_is_listening 5762; then
    ready=1
    break
  fi
  if ! kill -0 "$SITL_PID" 2>/dev/null; then
    echo "SITL dog under uppstart. Se $LOG_DIR/sitl.log" >&2
    exit 1
  fi
  sleep 0.2
done
if [[ "$ready" -ne 1 ]]; then
  echo "SITL lyssnade inte på 5760/5762. Se $LOG_DIR/sitl.log" >&2
  exit 1
fi
echo "SITL lyssnar på 5760 och 5762 (PID $SITL_PID)"
