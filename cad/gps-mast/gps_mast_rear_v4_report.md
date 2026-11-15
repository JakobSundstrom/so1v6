# SO1V6 GPS-mast bak v4

Skript: `/workspace/gps-mount/build_gps_mast_rear_v4.py`. Bygger på v3.

## Ändring
- GPS-plattan är **2 mm tjockare: 7,0 mm** (v3: 5,0 mm). Tillägget sitter på undersidan, så ovansidan (GPS-ytan) ligger kvar på z ≈ 165,4 och masten blir inte högre.
- Plattans kant är nu rak hela vägen ner. I v3 blev det ett litet 1 mm-steg under din nedre fasning, och det är borta nu.
- M2-inserts för Matek M9N-5883 (26 × 26): fickor **Ø3,2 × 4,0 mm** uppifrån med **3,0 mm golv** under (v3: 1,0 mm) och Ø2,2 svans genom. Inserts M2 × 3 eller M2 × 4. Hål (ovansida): (±13, 100,9) och (±13, 126,9).
- Plattan är centrerad om på pelaren vid den nya undersidan: **y 96,9–131,0**, ca 1,2 mm längre in än v3. Pelarens mitt ligger 0,3 mm från plattans mitt.

## Oförändrat
5 mm bottenplatta, M3-insert-fickor Ø4,0 × 4,0 på (±11, 80,75) med M3 × 12 genom ner i distanserna, 31° lutning bakåt, buntbandsslitsar, platta 34 × 34.

## Kontroll
- En giltig solid och vattentät STL.
- 0 mm³ krock med toppplattan.
- Propellrar: 12 mm marginal (75,9 mm från motoraxlarna).
- Batteri: 60 mm fritt.
- Vikt 12,8 cm³ → **≈ 16 g** massivt PETG (≈ 11 g normal infill).
- Skrivs ut stående med foten på bädden och trädstöd under GPS-plattan.

## Filer (`/workspace/gps-mount/mast_rear_v4/`)
- `SO1V6_GPS_mast_rear_v4.FCStd`, `.step`, `_print.stl`, `_mounted.stl`
- Bilder: `gps_mast_rear_v4_{iso,side,rear,base_top,section_insert,section_m2_insert}.png`
- `gps_mast_rear_v4_data.json`
- Montering (med ELRS v12 och kameracaset med det öppna sidohålet): `/workspace/so1v6-assembly/SO1V6_assembly_ELRS_v12_GPS_v4.stl`, `SO1V6_assembly_ELRS_v12_GPS_v4_*.png`, 3D-viewer `web-viewer/SO1V6_assembly_ELRS_v12_GPS_v4_viewer.html`
