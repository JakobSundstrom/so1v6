#!/usr/bin/env bash
# Kör detektion i Colab med T4. INTE testat mot en riktig GPU-session.
# Startar en VM och förbrukar compute units. Använd inte förrän avsiktligt.
#
# Bilderna finns inte på den nya VM:n. Det här skriptet packar bilderna,
# skapar en session, laddar upp, kör detect.py och hämtar resultatet.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ $# -lt 1 ]]; then
  echo "Användning: colab/kor_detektion.sh <flight_id> [modell]" >&2
  exit 2
fi

echo "Det här skriptet startar en Colab-GPU och är ännu inte verifierat." >&2
echo "Avbryter. Ta bort den här spärren bara när en körning är avsiktlig." >&2
exit 3

FLIGHT="$1"
MODEL="${2:-yolov8n.pt}"
DATA_ROOT="${SO1V6_DATA:-/home/box/so1v6-data}"
DATA_DIR="$DATA_ROOT/flygningar/$FLIGHT"
SESSION="so1v6-det-${FLIGHT}"
ZIP="/tmp/${SESSION}-bilder.zip"

# Nedan är den tänkta kedjan (otestad):
# (cd "$DATA_DIR/bilder" && zip -r "$ZIP" .)
# colab new --gpu T4 --session "$SESSION"
# colab upload --session "$SESSION" "$ZIP"
# colab upload --session "$SESSION" "$ROOT/colab/detect.py"
# colab exec --session "$SESSION" 'import zipfile; zipfile.ZipFile("'"$(basename "$ZIP")"'").extractall("bilder")'
# colab exec --session "$SESSION" -- python detect.py --images bilder --out detections.json --model "$MODEL" --device 0
# mkdir -p "$DATA_DIR/detektion"
# colab download --session "$SESSION" detections.json "$DATA_DIR/detektion/detections.json"
# colab stop --session "$SESSION"
