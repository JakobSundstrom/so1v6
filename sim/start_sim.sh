#!/usr/bin/env bash
# Startar ArduCopter SITL (huvudlös) med hem i Skellefteå, plus MAVProxy.
# Användning: ./start_sim.sh [--wipe] [--speedup N] [--expose-tailscale]
# Stoppa med: ./stop_sim.sh
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
ARDUPILOT=${ARDUPILOT:-/workspace/ardupilot}
SITL_BIN=${SITL_BIN:-"$ARDUPILOT/build/sitl/bin/arducopter"}
DEFAULTS=${DEFAULTS:-"$ARDUPILOT/Tools/autotest/default_params/copter.parm"}
LOG_DIR="$REPO_DIR/logs/sim"
PID_DIR="$SCRIPT_DIR"
TS_BIN=${TS_BIN:-/home/box/tailscale/tailscale}
TS_SOCK=${TS_SOCK:-/home/box/tailscale/tailscaled.sock}

# Skellefteå, ungefärlig position (WGS84), altitud 20 m, nos norrut.
HOME_LAT=${HOME_LAT:-64.7507}
HOME_LON=${HOME_LON:-20.9528}
HOME_ALT=${HOME_ALT:-20}
HOME_HDG=${HOME_HDG:-0}

# Portar:
#  5760  SITL: primär MAVLink-TCP (MAVProxy ansluter hit)
#  5762  SITL: extra MAVLink-TCP (smoke test / lokal GCS)
#  5770  MAVProxy tcpin: avsedd för QGroundControl via Tailscale
# 14550  MAVProxy UDP ut (lokal GCS)
SITL_TCP=5760
SITL_TCP2=5762
QGC_TCP=5770
UDP_OUT=14550

WIPE=0
SPEEDUP=${SPEEDUP:-1}
EXPOSE_TAILSCALE=0

usage() {
  cat <<HELP
Användning: $0 [--wipe] [--speedup N] [--expose-tailscale]

  --wipe                 Rensa SITL-EEPROM (fabriksparametrar)
  --speedup N            Kör simulationen N gånger snabbare (standard: 1)
  --expose-tailscale     Publicera TCP $QGC_TCP på Tailscale med 'tailscale serve'
                         så att QGroundControl på en annan dator i samma tailnet
                         kan ansluta till <app-tailscale-ip>:$QGC_TCP

Miljövariabler: ARDUPILOT, SITL_BIN, DEFAULTS, HOME_LAT, HOME_LON, HOME_ALT, HOME_HDG
HELP
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --wipe) WIPE=1; shift ;;
    --speedup)
      SPEEDUP="${2:?--speedup kräver ett värde}"
      shift 2
      ;;
    --speedup=*) SPEEDUP="${1#--speedup=}"; shift ;;
    --expose-tailscale) EXPOSE_TAILSCALE=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Okänt argument: $1" >&2; usage; exit 1 ;;
  esac
done

if [[ ! -x "$SITL_BIN" ]]; then
  echo "Hittar inte SITL-binären: $SITL_BIN" >&2
  echo "Bygg först: cd $ARDUPILOT && ./waf configure --board sitl && ./waf copter" >&2
  exit 1
fi

mkdir -p "$LOG_DIR"

if [[ -f "$PID_DIR/sitl.pid" ]] && kill -0 "$(cat "$PID_DIR/sitl.pid")" 2>/dev/null; then
  echo "SITL kör redan (PID $(cat "$PID_DIR/sitl.pid")). Stoppa med $SCRIPT_DIR/stop_sim.sh först." >&2
  exit 1
fi

# Frigör portar om en tidigare process dog utan att städa.
for port in $SITL_TCP $SITL_TCP2 $QGC_TCP; do
  if command -v fuser >/dev/null 2>&1; then
    fuser -k "${port}/tcp" >/dev/null 2>&1 || true
  fi
done

SITL_ARGS=(
  --model +
  --speedup "$SPEEDUP"
  --home "${HOME_LAT},${HOME_LON},${HOME_ALT},${HOME_HDG}"
  --serial0 tcp:0
  -I0
)
if [[ -f "$DEFAULTS" ]]; then
  SITL_ARGS+=(--defaults "$DEFAULTS")
else
  echo "Varning: defaults-fil saknas ($DEFAULTS). SITL startar med fabriksparametrar." >&2
fi
if [[ "$WIPE" -eq 1 ]]; then
  SITL_ARGS+=(-w)
fi

echo "Startar ArduCopter SITL, hem=$HOME_LAT,$HOME_LON,$HOME_ALT,$HOME_HDG speedup=$SPEEDUP"
# Kör i LOG_DIR så att EEPROM/loggfiler hamnar där, inte i repots rot.
cd "$LOG_DIR"
# nohup+disown: så SITL inte dör av SIGHUP när startskriptet avslutas
# i ett vanligt terminalfönster. (I vissa agent-skal behöver processen
# hållas vid liv av ett kvarvarande skal, se README.)
nohup "$SITL_BIN" "${SITL_ARGS[@]}" >| "$LOG_DIR/sitl.log" 2>&1 < /dev/null &
SITL_PID=$!
disown "$SITL_PID" 2>/dev/null || true
echo "$SITL_PID" >"$PID_DIR/sitl.pid"

# Vänta tills SITL lyssnar på 5760. Anslut inte (det kan döda ett :wait-lyssnande).
port_is_listening() {
  ss -lnt 2>/dev/null | awk '{print $4}' | grep -qE "[:(]$1$"
}
ready=0
for i in $(seq 1 50); do
  if port_is_listening "$SITL_TCP"; then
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
  echo "SITL lyssnar inte på port $SITL_TCP. Se $LOG_DIR/sitl.log" >&2
  exit 1
fi

export PATH="$HOME/.local/bin:$PATH"
if ! command -v mavproxy.py >/dev/null 2>&1; then
  echo "mavproxy.py saknas i PATH. Installera med: pip3 install --user MAVProxy" >&2
  kill "$SITL_PID" 2>/dev/null || true
  exit 1
fi

echo "Startar MAVProxy (udp:$UDP_OUT, tcpin:0.0.0.0:$QGC_TCP)"
nohup mavproxy.py \
  --master="tcp:127.0.0.1:${SITL_TCP}" \
  --out="udp:127.0.0.1:${UDP_OUT}" \
  --out="tcpin:0.0.0.0:${QGC_TCP}" \
  --daemon \
  --non-interactive \
  >| "$LOG_DIR/mavproxy.log" 2>&1 < /dev/null &
disown $! 2>/dev/null || true
# --daemon fork:ar oftast; spara PID via pgrep efter en kort väntan
sleep 1
MAV_PID=$(pgrep -f "mavproxy.py --master=tcp:127.0.0.1:${SITL_TCP}" | head -n1 || true)
if [[ -z "${MAV_PID:-}" ]]; then
  echo "MAVProxy dog under uppstart. Se $LOG_DIR/mavproxy.log" >&2
  kill "$SITL_PID" 2>/dev/null || true
  exit 1
fi
echo "$MAV_PID" >"$PID_DIR/mavproxy.pid"

echo
echo "SITL kör (PID $SITL_PID), MAVProxy kör (PID $MAV_PID)."
echo "  Lokal smoke test:  python3 $SCRIPT_DIR/smoke_test.py"
echo "  Lokal MAVLink:     tcp:127.0.0.1:${SITL_TCP2}  eller  udpin:127.0.0.1:${UDP_OUT}"
echo "  QGroundControl:    TCP <app-tailscale-ip> port ${QGC_TCP} (kräver Tailscale + ev. --expose-tailscale)"
echo "  Stoppa:            $SCRIPT_DIR/stop_sim.sh"

if [[ "$EXPOSE_TAILSCALE" -eq 1 ]]; then
  if [[ ! -x "$TS_BIN" || ! -S "$TS_SOCK" ]]; then
    echo "Varning: Tailscale-socket $TS_SOCK saknas, hoppar över --expose-tailscale." >&2
  else
    echo "Publicerar TCP $QGC_TCP på tailnet via tailscale serve..."
    "$TS_BIN" --socket="$TS_SOCK" serve --bg --tcp "$QGC_TCP" "tcp://127.0.0.1:${QGC_TCP}" || {
      echo "Varning: 'tailscale serve' misslyckades. QGC via Tailscale är troligen inte nåbart." >&2
    }
    "$TS_BIN" --socket="$TS_SOCK" serve status || true
  fi
fi

echo "SITL kör i förgrunden. Avsluta med Ctrl-C eller med $SCRIPT_DIR/stop_sim.sh i en annan terminal."
trap '"$SCRIPT_DIR/stop_sim.sh"' INT TERM
wait "$SITL_PID"

