# Ändringar på riktiga flygkontrollern

## 2026-11-16 19:10, batteri (Tattu 2200 6S), godkänt av Jakob
Skrivet från Pi via /dev/serial0. Före → efter:
- BATT_CAPACITY 3300 → 2200
- BATT_LOW_VOLT 14.4 → 21.0 (3,5 V/cell, FS_LOW_ACT=2 RTL)
- BATT_CRT_VOLT 14.0 → 19.8 (3,3 V/cell, FS_CRT_ACT=1 Land)
- BATT_ARM_VOLT 14.7 → 21.6
- BATT_AMP_OFFSET 0 → 0.12 (viloström 2,34 A → 0,27 A; grov, kalibrera PERVLT efter flygning)
Oförändrat: BATT_MONITOR 4, BATT_VOLT_MULT 11, BATT_AMP_PERVLT 17.2. Spänning 22,83 V stämmer mot H6 Pro 22,84 V.

## 2026-11-16 21:25, bänktest failsafe (utan propellrar)
- RC-länk (ELRS, 16 kanaler) frisk. Radio av → RC health = false inom sekunder, FC avväpnad, kvar i STABILIZE (korrekt). Radio på → health = true igen. GODKÄNT.
- FS_THR_ENABLE 1 (RTL), FS_THR_VALUE 975, FS_GCS_ENABLE 0, FS_OPTIONS 16.
- FENCE_ENABLE 0 (TYPE 7, ACTION 3, ALT_MAX 120, RADIUS 150). GPS inomhus 0 sats.
- FLTMODE1–6 alla 0 (Stabilize), FLTMODE_CH 5. Måste sättas före flygning.
- Kameratjänsten drone-cam höll /dev/serial0; process stoppad tills nästa omstart (Restart=no).
