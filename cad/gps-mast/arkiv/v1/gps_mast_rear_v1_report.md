# SO1V6 GPS-mast bak v1 (din mast, anpassad)

Källa: din `user_mast_attached.FCStd` (båda bifogade filerna är identiska). Skript: `/workspace/gps-mount/build_gps_mast_rear_v1.py`.
Koordinater: FRAM = −Y, BAK = +Y, toppplattans ovansida z = 100, stack-centrum x = y = 0 (mm).

## Vad din fil innehöll
| Del | Mått |
|---|---|
| Fotblock (Pad) | 30 × 20 × **15** mm |
| Stam (Pad001) | 5 × 8 mm, 70 mm lång, **31°** lutning, start 2 mm ner i blocket |
| Ändplatta (Pad002) | 2 mm |
| GPS-platta (Pad003) | 34 × 34 × 3,5 mm, 1° lutning, 1 mm fasningar |
| GPS-hål | 4 × Ø2,0 (M2 självgängande), 26 × 26, 25 mm djupa – passar M9N-5883 |
| Totalt | 34 × 70 × 75,2 mm, inga hål i foten |

## Vad som ändrats
- Fotblock 15 mm → **bottenplatta 5,0 mm** (z 100–105). Masten ovanför är *oförändrad* (stam, vinkel, ändplatta, GPS-platta, hål, fasningar) – den sitter bara 10 mm lägre.
- Masten är vriden 180° så den lutar **bakåt (+Y)**, ut från batteriet.
- Bottenplattan är 32 × 17,25 mm (x ±16, y 73,75–91,0) – 2 mm bredare än ditt block så insert-väggen blir 3 mm i stället för 2 mm. Framkanten 73,75 lämnar remslitsarna fria (de slutar vid 73,25). Sticker ut 6,1 mm bakom kolfiberkanten (84,9).
- Fasningar: 2 mm på hörnen, 0,6 mm upptill, 0,3 mm nedtill (elefantfot).
- Buntbandsslitsarna (±5,5 , 80,28) 1,6 × 4,6 kopierade genom plattan.

## Skruvhål + inserts
- Hål i **(±11,0 , 80,75)**, c-c **22 mm** = toppen på de bakre 22 mm-distanserna (standoff 7/8).
- Insert-ficka uppifrån: **Ø4,0 × 4,0 mm** djup + 0,4 mm infasning. Under fickan 1,0 mm plastgolv med **Ø3,3** genomgående hål ner mot kolfibern.
- Insert: **M3 kort, L ≤ 4 mm** (t.ex. M3×4×Ø4,5–5 / "M3 short" för Ø4,0-hål). Använd INTE 5,7 mm långa – de går igenom 5 mm-plattan.
- Skruv: **M3×12** (5 mm platta + 2 mm kol + ~5 mm i distansen). Om distansens gänga är grund: M3×10.
- Så funkar genomskruvningen: skruven gängar genom inserten (M3×0,5) och fortsätter in i distansen (samma stigning). När skallen landar på inserten drar distansens gänga ner allt – inserten blir en metallbricka som tar klämkraften och 1 mm-golvet + kolet kläms. Håll basen nedtryckt mot kolet medan du skruvar så gängfasen inte lyfter den. Vill du hellre ha ren genomgång: borra ur inserten till Ø3,2 – geometrin är densamma.
- Skruvskallen (Ø5,5) har fri lodrät väg – stammen är x ±2,5, GPS-plattan ligger bakom (y ≥ 106,7).

## Lägen (mm, monterad)
- Stammens fot vid basens ovansida: y 77,3–86,7, x ±2,5.
- GPS-platta: x ±17, y 106,7–140,7, z 160,7–165,2. M2-hål i (±13, 110,7) och (±13, 136,7).
- Total höjd 65,2 mm över toppplattan.

## Krockkontroll (trimesh/manifold)
- Toppplatta 0 mm³ överlapp (ligger an), distanser 2,0 mm fritt, batteri 35 mm fritt.
- Närmaste punkt till bakre motoraxlar (±91,92 , 77,14) i XY: 75,9 mm > 63,5 mm propradie (5") → 12 mm marginal, och 60 mm högre upp.

## Vikt och utskrift
- Volym 8,95 cm³ → **≈ 11 g** PETG massivt (≈ 7–8 g med 3 väggar/25 % infill).
- Skriv ut stående, bottenplattan mot bädden (`..._print.stl` är redan orienterad). Stammen 31° överhäng klarar sig utan stöd; GPS-plattan behöver **trädstöd** under (precis som ditt original). Balanced PETG, P2S.

## Filer (`/workspace/gps-mount/mast_rear_v1/`)
`SO1V6_GPS_mast_rear_v1.FCStd`, `.step`, `_print.stl`, `_mounted.stl`, `gps_mast_rear_v1_{iso,side,rear,base_top,section_insert}.png`, `gps_mast_rear_v1_data.json`.
Montering: `/workspace/so1v6-assembly/SO1V6_assembly_ELRS_v11_GPS_mast.stl` + 3D-viewer `web-viewer/SO1V6_assembly_ELRS_v11_GPS_mast_viewer.html`.
