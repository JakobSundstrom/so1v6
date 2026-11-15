#!/usr/bin/env bash
# Startar ArduCopter SITL (huvudlös) med hem i Skellefteå, plus MAVProxy.
# Användning: ./start_sim.sh [--wipe] [--speedup N] [--frame so1v6|generic] [--expose-tailscale]
# Stoppa med: ./stop_sim.sh
# Rör inte en redan igångvarande tailscale serve; den flaggan är bara om serve saknas.
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
ARDUPILOT=${ARDUPILOT:-/workspace/ardupilot}
SITL_BIN=${SITL_BIN:-"$ARDUPILOT/build/sitl/bin/arducopter"}
BASE_DEFAULTS=${BASE_DEFAULTS:-"$ARDUPILOT/Tools/autotest/default_params/copter.parm"}
SO1V6_PARMS=${SO1V6_PARMS:-"$SCRIPT_DIR/params/so1v6_tattu2200.parm"}
SO1V6_FRAME_JSON=${SO1V6_FRAME_JSON:-"$SCRIPT_DIR/frames/so1v6.json"}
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
BACKGROUND=0
# so1v6 = ramfil + Tattu-parametrar (standard). generic = ursprunglig + quad.
FRAME=${FRAME:-so1v6}

usage() {
  cat <<HELP
Användning: $0 [--wipe] [--speedup N] [--frame so1v6|generic|FIL.json] [--expose-tailscale]

  --wipe                 Rensa SITL-EEPROM (fabriksparametrar + defaults)
  --speedup N            Kör simulationen N gånger snabbare (standard: 1)
  --frame so1v6          SO1V6-ram och Tattu 2200 6S (standard)
  --frame generic        Generisk + quad, bara ArduPilots copter.parm
  --frame SÖKVÄG.json    Egen ramfil (modell bfx, plus ev. Tattu-parametrar om so1v6)
  --background           Starta och lämna processerna igång, avsluta skriptet
                         (ingen wait; lämplig bakom nohup eller i agent-skal)
  --expose-tailscale     Publicera TCP $QGC_TCP på Tailscale med 'tailscale serve'
                         så att QGroundControl på en annan dator i samma tailnet
                         kan ansluta till <app-tailscale-ip>:$QGC_TCP
                         Använd bara om serve inte redan kör. Rör inte en
                         befintlig serve-regel i onödan.

Miljövariabler: ARDUPILOT, SITL_BIN, BASE_DEFAULTS, SO1V6_PARMS, SO1V6_FRAME_JSON,
                HOME_LAT, HOME_LON, HOME_ALT, HOME_HDG, FRAME, SPEEDUP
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
    --frame)
      FRAME="${2:?--frame kräver ett värde}"
      shift 2
      ;;
    --frame=*) FRAME="${1#--frame=}"; shift ;;
    --expose-tailscale) EXPOSE_TAILSCALE=1; shift ;;
    --background) BACKGROUND=1; shift ;;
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
# Rör inte andra lyssnare än SITL/MAVProxy-portarna.
for port in $SITL_TCP $SITL_TCP2 $QGC_TCP; do
  if command -v fuser >/dev/null 2>&1; then
    fuser -k "${port}/tcp" >/dev/null 2>&1 || true
  fi
done

# Modell och defaults.
DEFAULTS_ARG=""
if [[ "$FRAME" == "generic" || "$FRAME" == "+" ]]; then
  MODEL="+"
  FRAME_DESC="generisk + quad"
  if [[ -f "$BASE_DEFAULTS" ]]; then
    DEFAULTS_ARG="$BASE_DEFAULTS"
  fi
else
  if [[ "$FRAME" == *.json ]]; then
    FRAME_JSON="$FRAME"
  else
    FRAME_JSON="$SO1V6_FRAME_JSON"
    if [[ "$FRAME" != "so1v6" && -f "$SCRIPT_DIR/frames/${FRAME}.json" ]]; then
      FRAME_JSON="$SCRIPT_DIR/frames/${FRAME}.json"
    fi
  fi
  if [[ ! -f "$FRAME_JSON" ]]; then
    echo "Ramfil saknas: $FRAME_JSON" >&2
    exit 1
  fi
  # SITL (HAL_BOARD_SITL) stryker inledande "/" och läser sökvägen relativt
  # processens cwd, som är LOG_DIR. Absolut sökväg blir därför
  # logs/sim/workspace/... och misslyckas. Skicka en relativ sökväg.
  FRAME_JSON=$(cd "$(dirname "$FRAME_JSON")" && pwd)/$(basename "$FRAME_JSON")
  FRAME_JSON_REL=$(realpath --relative-to="$LOG_DIR" "$FRAME_JSON")
  # bfx = BetaFlight X, samma motorordning som den riktiga 5-tumsramen.
  # Syntax i Copter 4.7.2: --model <mall>:<sökväg.json>  (se SIM_Frame.cpp).
  MODEL="bfx:${FRAME_JSON_REL}"
  FRAME_DESC="bfx + $FRAME_JSON (relativt logs/sim: $FRAME_JSON_REL)"
  if [[ -f "$BASE_DEFAULTS" && -f "$SO1V6_PARMS" ]]; then
    DEFAULTS_ARG="${BASE_DEFAULTS},${SO1V6_PARMS}"
  elif [[ -f "$BASE_DEFAULTS" ]]; then
    echo "Varning: $SO1V6_PARMS saknas, kör bara med copter.parm (3S-spänning)." >&2
    DEFAULTS_ARG="$BASE_DEFAULTS"
  fi
fi

SITL_ARGS=(
  --model "$MODEL"
  --speedup "$SPEEDUP"
  --home "${HOME_LAT},${HOME_LON},${HOME_ALT},${HOME_HDG}"
  --serial0 tcp:0
  -I0
)
if [[ -n "$DEFAULTS_ARG" ]]; then
  SITL_ARGS+=(--defaults "$DEFAULTS_ARG")
else
  echo "Varning: defaults-fil saknas. SITL startar med fabriksparametrar." >&2
fi
if [[ "$WIPE" -eq 1 ]]; then
  SITL_ARGS+=(-w)
fi

echo "Startar ArduCopter SITL, hem=$HOME_LAT,$HOME_LON,$HOME_ALT,$HOME_HDG speedup=$SPEEDUP"
echo "  Modell: $FRAME_DESC"
# Kör i LOG_DIR så att EEPROM/loggfiler hamnar där, inte i repots rot.
cd "$LOG_DIR"
# nohup+disown: så SITL inte dör av SIGHUP när startskriptet avslutas
# i ett vanligt terminalfönster. (I vissa agent-skal behöver processen
# hållas vid liv av ett kvarvarande skal, se README.)
# setsid: ny processgrupp så SITL överlever när startskriptets skal avslutas
# (annars kan ett agent-skal ta med sig SITL när det går ur).
if command -v setsid >/dev/null 2>&1; then
  setsid nohup "$SITL_BIN" "${SITL_ARGS[@]}" >| "$LOG_DIR/sitl.log" 2>&1 < /dev/null &
else
  nohup "$SITL_BIN" "${SITL_ARGS[@]}" >| "$LOG_DIR/sitl.log" 2>&1 < /dev/null &
fi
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
echo "  Hovringsuthållighet: python3 $SCRIPT_DIR/hover_endurance.py"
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

if [[ "$BACKGROUND" -eq 1 ]]; then
  echo "SITL lämnad i bakgrunden. Stoppa med $SCRIPT_DIR/stop_sim.sh"
  exit 0
fi

echo "SITL kör i förgrunden. Avsluta med Ctrl-C eller med $SCRIPT_DIR/stop_sim.sh i en annan terminal."
trap '"$SCRIPT_DIR/stop_sim.sh"' INT TERM
wait "$SITL_PID"
