# GPS-mast bak v5: SKISSFÖRSLAG (ej godkänt, ej printfil)

Status: förslag till Jakob. Aktiv del är fortfarande **v4** (`../SO1V6_GPS_mast_rear_v4_print.stl`).
`SO1V6_GPS_mast_rear_v5_SKISS_mounted.stl` är bara en ungefärlig skissgeometri (trimesh/manifold) för mått,
frigång och vikt. Den riktiga v5 byggs i FreeCAD efter godkännande.

## Nuvarande svaga punkt (v4)
- Stammen är **5 mm bred (x) × 8,0 mm** vinkelrätt mot sin axel (9,3 mm i y), lutar 31° bakåt.
- Den möter en **5 mm** tjock fot vid z = 105 med **skarpt hörn, ingen radie eller kil**. Ingen förstärkning alls.
- Två buntbandsslitsar 1,6 × 4,6 mm går rakt igenom foten på x = ±5,5, bara **2,2 mm** från stammens sidor,
  alltså precis där brottet uppstår.
- M3-insertfickorna Ø4,0 × 4,0 i 5 mm foten lämnar 1,0 mm golv.
- Foten (34 × 17,25 mm) har plattkontakt bara på y 73,75–84,9 (toppplattan slutar vid 84,9).
- Böjmotstånd vid roten: framåt/bakåt W ≈ 53 mm³, i sidled W ≈ 33 mm³ (svagast i sidled).

## Batterihållare v11 runt foten (det som styr måtten)
- Hållarens två bakre flikar (z 105–110, y 74,5–86,5, |x| 6,7–17) ligger **ovanpå** mastens fot och kläms
  av samma M3-skruvar. Mellan flikarna finns en öppen kanal **|x| < 6,7**.
- Hållarens sidoskenor ligger på |x| 17–20 vid z 100–110. Foten kan alltså inte bli bredare än 34 mm
  eller tjockare under flikarna utan att hållaren lyfts.

## Förslag v5 (mått i mm, ramkoordinater, y bakåt)
1. **Stam 8 × 10** (v4: 5 × 8), samma axel och 31° lutning, GPS-plattan oförändrad.
2. **Sockel i kanalen**: |x| ≤ 5,7, y 74,25–100, z 105 → 110 (plant med hållarens flikar). Foten blir lokalt 10 mm.
3. **Bakre block** bakom flikarna: 30 bred (|x| ≤ 15), y 87,5–100, z 105 → 112. Foten där blir 12 mm totalt.
4. **Foten förlängd bakåt** y 91 → 100 (5 mm tjock, x ±17 som förut).
5. **Kil bak** under stammens bakre yta, 8 bred, från blocket (z 112) upp till z 124.
6. **Radie/kil fram** R4 mellan stam och sockel.
7. Buntbandsslitsarna vid stammen tas bort och flyttas till bakre blocket (x = ±10, 1,6 × 4,6).
8. **Oförändrat**: M3-hål Ø3,3 + insertficka Ø4,0 × 4,0 på (±11, 80,75), fotens undersida z 100, bredd 34,
   framkant y 73,75, GPS-plattan 34 × 34 × 7 med M2-inserts.

Böjmotstånd vid stamroten (bara stammen, utan kilar): framåt/bakåt 53 → 133 mm³ (×2,5),
sidled 33 → 107 mm³ (×3,2). Roten flyttas dessutom upp till z 110/112 där sockel och kil tar lasten.

## Kontroll (skissgeometrin mot montaget holder v11 / lid v12)
| Mot | Krock | Minsta frigång, ny geometri |
|---|---|---|
| Batterihållare v11 | 0 mm³ | **1,0 mm** (sockel mot flikarna i x, bakre block mot flikarnas bakkant i y; mätt 0,9 med sampling) |
| Tattu 2200 | 0 | 19,9 mm |
| GPS-puck v4 | 0 | 8,6 mm |
| Distanser 7/8 | 0 | 7,3 mm |
| Propellrar (motoraxel, xy) | – | 75,9 mm, oförändrat mot v4 |

Kåpa v6 ingår inte i montaget (överlappar hållarens främre ringar) och sitter längst fram, långt från masten.

## Vikt (100 % massiv PETG 1,27 g/cm³, övre gräns)
v4 12,78 cm³ = 16,2 g → v5-skiss 20,04 cm³ = 25,4 g, **+9,2 g** (≈ +6 g med normal infill).

## Filer
- `skiss_v5_1_sida_fore_efter.png` – snitt x = 0 från sidan, före/efter med mått, hållare och batteri.
- `skiss_v5_2_iso_fore_efter.png` – snett ovanifrån, före/efter med hållare v11 och batteri.
- `skiss_v5_3_ovanifran_frigang.png` – snitt z = 107,5 ovanifrån (kanal, sockel, frigång 1,0) och snitt genom M3-hålet.
- `build_skiss_v5.py`, `render_skiss_v5.py`, `render_iso_v5.py`, `skiss_v5_data.json`.
