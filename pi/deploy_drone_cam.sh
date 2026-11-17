#!/usr/bin/env bash
# Kopiera pi/drone_cam.py till Pi:n och starta om user-tjänsten drone-cam.
#
# Kör INTE när Pi:n är avstängd. Skriptet kräver --ja och en svarande värd.
# Det ändrar inte FC-parametrar, GPIO-ägare utöver den vanliga kamera-LED:n,
# eller nätverksinställningar.
#
#   pi/deploy_drone_cam.sh --ja [värd]
#   pi/deploy_drone_cam.sh --dry-run
#
# Steg:
# 1. Kontrollera att värden svarar på SSH.
# 2. Säkerhetskopia: ~/bin/drone_cam.py.bak_prepipeline (skrivs bara om den saknas)
#    plus en tidsstämplad kopia ~/bin/drone_cam.py.bak_YYYYMMDD_HHMMSS.
# 3. Ladda upp till ~/bin/drone_cam.py.new och kör python3 -m py_compile där.
# 4. Byt ut ~/bin/drone_cam.py.
# 5. systemctl --user restart drone-cam (linger, ingen sudo).
# 6. Om tjänsten inte är active, eller nya loggrader visar Traceback /
#    ImportError / SyntaxError: återställ senaste kopia och starta om igen.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/pi/drone_cam.py"
HOST="jakobpi-ts"
REMOTE_DIR="/home/jakobpi/bin"
REMOTE="$REMOTE_DIR/drone_cam.py"
LOG="/home/jakobpi/logs/drone_cam.log"
JA=0
DRY=0

usage() {
  sed -n '2,20p' "$0"
  exit 2
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --ja) JA=1; shift ;;
    --dry-run) DRY=1; shift ;;
    -h|--help) usage ;;
    --) shift; break ;;
    -*) echo "Okänd flagga: $1" >&2; usage ;;
    *) break ;;
  esac
done
if [[ $# -gt 0 ]]; then
  HOST="$1"
fi

remote() {
  ssh -o BatchMode=yes -o ConnectTimeout=8 "$HOST" "$@"
}

if [[ ! -f "$SRC" ]]; then
  echo "Saknar $SRC" >&2
  exit 1
fi

if [[ "$DRY" -eq 1 ]]; then
  echo "Dry-run (ingen SSH, inget skrivs till Pi:n):"
  echo "  källa: $SRC"
  echo "  värd:  $HOST"
  echo "  mål:   $REMOTE"
  echo "  1. ssh $HOST 'test -f $REMOTE'"
  echo "  2. kopiera befintlig fil till $REMOTE.bak_prepipeline om den saknas"
  echo "  3. tidsstämplad kopia $REMOTE.bak_<UTC>"
  echo "  4. scp till $REMOTE.new och python3 -m py_compile"
  echo "  5. mv $REMOTE.new $REMOTE"
  echo "  6. XDG_RUNTIME_DIR=/run/user/\$(id -u) systemctl --user restart drone-cam"
  echo "  7. is-active; vid Traceback/ImportError/SyntaxError i nya loggrader: återställ och starta om"
  echo "Kör inte utan --ja när Pi:n är på och du medvetet vill publicera."
  exit 0
fi

if [[ "$JA" -ne 1 ]]; then
  echo "Avbryter. Ange --ja när Pi:n är på och du vill publicera, eller --dry-run för att bara se stegen." >&2
  exit 2
fi

echo "Kontrollerar SSH till $HOST ..."
if ! remote 'echo ssh-ok && test -f '"$REMOTE"; then
  echo "FAIL: $HOST svarar inte, eller $REMOTE saknas. Inget är ändrat." >&2
  exit 1
fi

STAMP="$(date -u +%Y%m%d_%H%M%S)"
BAK_PRE="$REMOTE.bak_prepipeline"
BAK_TS="$REMOTE.bak_$STAMP"
NEW="$REMOTE.new"

echo "Säkerhetskopierar på Pi:n ..."
remote "set -e
  mkdir -p '$REMOTE_DIR' /home/jakobpi/logs
  if [ ! -f '$BAK_PRE' ]; then
    cp -a '$REMOTE' '$BAK_PRE'
    echo 'skapade $BAK_PRE'
  else
    echo 'behåller befintlig $BAK_PRE'
  fi
  cp -a '$REMOTE' '$BAK_TS'
"

echo "Laddar upp ny fil och syntaxkollar på Pi:n ..."
scp -o BatchMode=yes -o ConnectTimeout=8 "$SRC" "$HOST:$NEW"
if ! remote "python3 -m py_compile '$NEW'"; then
  echo "FAIL: py_compile misslyckades. Den körande filen är orörd. Tar bort .new." >&2
  remote "rm -f '$NEW'" || true
  exit 1
fi

echo "Byter ut $REMOTE ..."
remote "mv -f '$NEW' '$REMOTE'"

restore() {
  echo "Återställer $BAK_TS och startar om tjänsten ..." >&2
  remote "cp -a '$BAK_TS' '$REMOTE'
    export XDG_RUNTIME_DIR=/run/user/\$(id -u)
    systemctl --user restart drone-cam
    sleep 2
    systemctl --user is-active drone-cam || true
  " || true
}

LOG_MARK="DEPLOY_${STAMP}"
remote "echo '$LOG_MARK' >> '$LOG'" || true

echo "Startar om drone-cam ..."
if ! remote "export XDG_RUNTIME_DIR=/run/user/\$(id -u)
  systemctl --user restart drone-cam
"; then
  echo "FAIL: kunde inte starta om drone-cam." >&2
  restore
  exit 1
fi

sleep 3

STATE="$(remote "export XDG_RUNTIME_DIR=/run/user/\$(id -u); systemctl --user is-active drone-cam" || true)"
echo "Tjänsteläge: ${STATE:-okänt}"

TAIL="$(remote "awk 'BEGIN{p=0} /${LOG_MARK}/{p=1;next} p' '$LOG' | tail -n 80" || true)"
if [[ -n "$TAIL" ]]; then
  echo "Ny logg efter deploy:"
  echo "$TAIL"
fi

if echo "$TAIL" | grep -Eq 'Traceback|SyntaxError|ModuleNotFoundError|ImportError'; then
  echo "FAIL: ny logg visar ett Python-fel. Återställer." >&2
  restore
  exit 1
fi

# inactive/failed: återställ. activating/active är ok (Restart=on-failure
# kan visa activating om FC saknas; det är inte ett skriptfel).
if [[ "$STATE" == "failed" || "$STATE" == "inactive" ]]; then
  echo "FAIL: drone-cam är $STATE. Återställer." >&2
  restore
  exit 1
fi

if echo "$TAIL" | grep -q 'FAIL: ingen heartbeat'; then
  echo "Varning: skriptet startade men fick ingen heartbeat från FC. Ingen återställning."
fi

echo "Deploy klar. Säkerhetskopior: $BAK_PRE och $BAK_TS"
