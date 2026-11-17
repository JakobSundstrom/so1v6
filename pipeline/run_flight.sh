#!/usr/bin/env bash
# Kör efterbehandlingskedjan för en flygning. Träning och granskning ingår inte.
#
#   pipeline/run_flight.sh [--skip-hamta] [--skip-detektera] [--colab] [--since TID] [--until TID] <flight_id>
#
# Standard: detektion på lokal CPU om en befordrad modell finns, annars hoppas
# detektionen över. --colab startar en T4-session och förbrukar compute units;
# använd inte den flaggan förrän det är avsiktligt.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
PY="${PYTHON:-python3}"

SKIP_HAMTA=0
SKIP_DETEKTERA=0
USE_COLAB=0
SINCE=""
UNTIL=""
ALLA=0

usage() {
  sed -n '2,9p' "$0"
  exit 2
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --skip-hamta) SKIP_HAMTA=1; shift ;;
    --skip-detektera) SKIP_DETEKTERA=1; shift ;;
    --colab) USE_COLAB=1; shift ;;
    --alla-bilder) ALLA=1; shift ;;
    --since) SINCE="$2"; shift 2 ;;
    --until) UNTIL="$2"; shift 2 ;;
    -h|--help) usage ;;
    --) shift; break ;;
    -*) echo "Okänd flagga: $1" >&2; usage ;;
    *) break ;;
  esac
done

if [[ $# -ne 1 ]]; then
  usage
fi
FLIGHT="$1"
DATA_ROOT="${SO1V6_DATA:-/home/box/so1v6-data}"
DATA_DIR="$DATA_ROOT/flygningar/$FLIGHT"

if [[ "$SKIP_HAMTA" -eq 0 ]]; then
  hamta_args=("$PY" pipeline/hamta.py "$FLIGHT")
  if [[ -n "$SINCE" ]]; then hamta_args+=(--since "$SINCE"); fi
  if [[ -n "$UNTIL" ]]; then hamta_args+=(--until "$UNTIL"); fi
  if [[ "$ALLA" -eq 1 ]]; then hamta_args+=(--alla-bilder); fi
  "${hamta_args[@]}"
else
  echo "Hoppar över hämtning."
  if [[ ! -d "$DATA_DIR/bilder" ]]; then
    echo "Saknar $DATA_DIR/bilder" >&2
    exit 1
  fi
fi

"$PY" pipeline/efterbehandla.py "$FLIGHT"

if [[ "$SKIP_DETEKTERA" -eq 1 ]]; then
  echo "Hoppar över detektion."
elif [[ "$USE_COLAB" -eq 1 ]]; then
  echo "Startar Colab-GPU. Detta förbrukar compute units."
  echo "Använd colab/kor_detektion.sh när uppladdning av bilder är på plats."
  echo "Avbryter här så att en session inte startas av misstag." >&2
  exit 3
else
  MODEL=""
  if [[ -f "$ROOT/modeller/aktuell.json" ]]; then
    MODEL="$("$PY" -c 'import json,sys; p=json.load(open("modeller/aktuell.json")); print(p.get("modell") or "")')"
  fi
  if [[ -z "$MODEL" || ! -f "$MODEL" ]]; then
    echo "Ingen befordrad modell i modeller/aktuell.json. Hoppar över detektion."
  else
    mkdir -p "$DATA_DIR/detektion"
    "$PY" colab/detect.py --images "$DATA_DIR/bilder" --out "$DATA_DIR/detektion/detections.json" --model "$MODEL" --device cpu
  fi
fi

"$PY" pipeline/rapport.py "$FLIGHT" --publicera
echo "Klar: $FLIGHT"
