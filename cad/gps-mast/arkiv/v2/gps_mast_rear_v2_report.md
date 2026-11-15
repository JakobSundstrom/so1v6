# SO1V6 GPS-mast bak v2

Bygger på v1 (din mast, 5 mm bottenplatta, M3-inserts på (±11, 80,75), lutar 31° bakåt). Skript: `/workspace/gps-mount/build_gps_mast_rear_v2.py`.

## 1. Plattan inåt mot kroppen
- I v1 stack GPS-plattan ut **20,5 mm** bakom stammens topp (utåt, bort från drönaren), och bara 4,0 mm inåt.
- v2: plattan är förskjuten **20,5 mm inåt (mot kroppen)** längs sitt eget plan. Ytterkanten är nu i linje med stammens ytterkant, så inget sticker ut bakåt längre. Plattan går i stället 24,5 mm in över drönaren.
- Plattan: **y 86,2–120,2** (v1: 106,7–140,7), x ±17, ovansida z ≈ 165,6. Stam, vinkel och bottenplatta är oförändrade.
- Total djupled bakom toppplattans kant (84,9): 35,3 mm (v1: 55,8 mm).

## 2. M2-inserts i GPS-plattan (Matek M9N-5883)
- Kontrollerat mot Mateks STEP: kortet är 32 × 32 × 0,62 mm med 4 × Ø2,1 hål, **26 × 26 mm (±13)** → M2. Det stämmer med ditt hålmönster.
- Fickor uppifrån: **Ø3,2 × 4,0 mm** + 0,3 mm infasning, och sedan en **Ø2,2** svans genom resten.
- Plattan är bara 3,5 mm tjock, så varje hål har en **boss Ø6,5 × 2,5 mm under plattan** (0,5 mm fas). Det ger totalt 6,0 mm materialdjup.
- Insert: **M2 × 3 eller M2 × 4** heat-set (Ø ca 3,5). Skruv: M2 × (kort + distans + ~3 mm).
- Hålens lägen (monterad, ovansida): (±13, 90,2) och (±13, 116,2).
- OBS: M9N har komponenter upp till **4,35 mm** på sidan som vänds mot plattan (keramikantennen uppåt), så kortet behöver **≥ 5 mm distanser**, precis som med ditt original.

## Fritt avstånd
- Bakre propellrar (5", R 63,5): närmaste punkt 75,5 mm från motoraxlarna i XY → **12 mm marginal**, och ca 60 mm högre upp.
- Batteri (CNHL 6S 1500 ovanpå): plattan är **51 mm** från batteriet, masten som helhet 35 mm (bottenplattan).
- Toppplatta 0 mm³ krock, distanser 2,0 mm.
- M3-skruvarna i (±11, 80,75) går fortfarande att nå rakt uppifrån: plattans framkant ligger på y 86,2, alltså 2,7 mm bakom skruvskallen. Plattan sitter ändå 60 mm ovanför, så använd ett långt insexbits (≥ 65 mm) eller skruva fast foten innan GPS:en sätts på.

## Vikt och utskrift
- 9,15 cm³ → **≈ 11,6 g** massivt PETG (≈ 8 g normal infill).
- Skrivs ut stående med foten mot bädden och trädstöd under plattan och bossarna, som v1.
- Pressa M2-inserts uppifrån med lödpenna.

## Filer (`/workspace/gps-mount/mast_rear_v2/`)
- `SO1V6_GPS_mast_rear_v2.FCStd`, `.step`, `_print.stl`, `_mounted.stl`
- Bilder: `gps_mast_rear_v2_{iso,side,rear,base_top,section_insert,section_m2_insert}.png`
- `gps_mast_rear_v2_data.json`
- Montering: `/workspace/so1v6-assembly/SO1V6_assembly_ELRS_v11_GPS_mast_v2.stl`, renders `SO1V6_assembly_ELRS_v11_GPS_mast_v2_*.png`, 3D-viewer `web-viewer/SO1V6_assembly_ELRS_v11_GPS_mast_v2_viewer.html`
