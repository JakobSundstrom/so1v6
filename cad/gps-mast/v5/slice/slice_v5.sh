#!/bin/bash
# Slicar GPS-mast v5 för Bambu Lab P2S 0.4 / Textured PEI / Bambu PETG Basic med styrkeprofil (Bambu Studio CLI på boxen)
set -e
H=$(cd "$(dirname "$0")" && pwd); SR=/workspace/autodarts/slicer/squashfs-root
export LD_LIBRARY_PATH=$SR/usr/lib:$SR/bin:$LD_LIBRARY_PATH LC_ALL=C
mkdir -p "$H/out"
$SR/bin/bambu-studio --datadir /tmp/bbs_datadir_so1v6 \
  --load-settings "$H/profiles/machine_p2s_04_texturedPEI.json;$H/profiles/process_020_styrka_petg_p2s.json" \
  --load-filaments "$H/profiles/filament_petg_basic_p2s_styrka.json" \
  --orient 0 --arrange 1 --slice 0 --outputdir "$H/out" \
  --export-3mf SO1V6_GPS_mast_rear_v5_P2S_PETG_styrka.3mf --debug 2 \
  "$H/../SO1V6_GPS_mast_rear_v5_print.stl" > "$H/out/cli.log" 2>&1
echo exit=$?
