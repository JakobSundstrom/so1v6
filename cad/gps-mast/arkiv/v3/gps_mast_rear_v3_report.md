# SO1V6 GPS-mast bak v3

Skript: `/workspace/gps-mount/build_gps_mast_rear_v3.py`. Bygger på v2.

## Ändringar
1. **Inga runda bossar längre.** GPS-plattan är i stället **5,0 mm tjock** (din 3,5 mm + 1,5 mm nedåt). Ovansidan ligger kvar på samma höjd.
   - M2-inserts: ficka **Ø3,2 × 4,0 mm** uppifrån + 0,3 mm infasning, **1,0 mm golv**, Ø2,2 svans genom.
   - Matek M9N-5883: kort 32 × 32, 4 × Ø2,1 hål, **26 × 26 → M2** (kollat mot Mateks STEP). Insert M2 × 3 eller M2 × 4.
2. **Plattan är centrerad på pelaren.** Plattans mitt ligger där pelarens mittlinje möter plattans undersida. Pelarens tvärsnitt under plattan har sin mitt 0,3 mm från plattans mitt.
   - Plattan: **y 98,1–132,1** (centrum y ≈ 115,1), x ±17, ovansida z ≈ 165,4.
   - Jämfört med v1 är den flyttad 8,6 mm inåt, och jämfört med v2 är den 11,9 mm längre ut. Den sticker nu ut lika mycket åt båda håll från pelaren, ca 17 mm.
   - M2-hål (ovansida): (±13, 102,1) och (±13, 128,1).

## Oförändrat
5 mm bottenplatta, M3-insert-fickor Ø4,0 × 4,0 på (±11, 80,75), c-c 22, M3 × 12 genom inserten ner i distanserna, 31° lutning bakåt, buntbandsslitsar.

## Fritt avstånd
- Bakre propellrar (5", R 63,5): 75,9 mm från motoraxlarna i XY → **12 mm marginal**, plus ca 60 mm höjdskillnad.
- Batteri: plattan **63 mm** bort, bottenplattan 35 mm. Toppplatta 0 mm³ krock, distanser 2,0 mm.
- M3-skruvarna går fritt att nå rakt uppifrån, eftersom plattan börjar vid y 98.
- M9N har komponenter upp till 4,35 mm på undersidan, så kortet behöver **≥ 5 mm distanser**.

## Vikt och utskrift
- 10,3 cm³ → **≈ 13 g** massivt PETG (≈ 9 g normal infill).
- Skrivs ut stående med foten mot bädden och trädstöd under GPS-plattan.

## Filer (`/workspace/gps-mount/mast_rear_v3/`)
- `SO1V6_GPS_mast_rear_v3.FCStd`, `.step`, `_print.stl`, `_mounted.stl`
- Bilder: `gps_mast_rear_v3_{iso,side,rear,base_top,section_insert,section_m2_insert}.png`
- `gps_mast_rear_v3_data.json`
- Montering: `/workspace/so1v6-assembly/SO1V6_assembly_ELRS_v11_GPS_mast_v3.stl`, `SO1V6_assembly_ELRS_v11_GPS_mast_v3_*.png`, 3D-viewer `web-viewer/SO1V6_assembly_ELRS_v11_GPS_mast_v3_viewer.html`
