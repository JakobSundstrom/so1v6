# SO1V6 – ELRS-fäste FRAM (Matek ELRS-R24-TD) – skiss v1 (ingen CAD ännu)

Bild: `ELRS_front_mount_sketch_v1.png` (A plan, B snitt X–Z, C sida Y–Z, D utskrift). Skript: `sketch_v1.py` (alla mått är parametrar högst upp).

## Koordinater och hålmönster
- SO1V6: FRAM = −Y, BAK = +Y, Z = 0 vid bottenplattans **undersida**, fästet hänger nedåt (−Z).
- Bottenplattans främre fyra M3-hål (Ø3,0) från `so1v6-assembly/holes.json` / `stl-preview/bottom_plate_holes_map.png`:
  **X ±14,6 (29,2 C–C, tvärs)**, **Y −27,88 / −52,88 (25,0 C–C, längs)**. Samma orientering som kamerafäste v3 ("29.200 (X) × 25.000 (Y)").
- Lokalt origo i skissen = mönstrets mitt = globalt (0, −40,38).

## Kontur (rekommenderad)
- En smal "ficka med flik och fyra öron": kropp **19,7 bred (X) × 48,3 lång (Y)**, lokalt Y −30,5…+17,8 (globalt −70,9…−22,6). Plattans framkant ligger vid glob. Y ≈ −82,5, så inget sticker ut framför nosen.
- 4 öron: boss **Ø9 × 6,6 hög** på (±14,6, ±12,5), kopplade till fickväggen med 9 mm breda armar, 2,0 tjocka. Bredd över öronen **38,2**.
- Tak/fläns 2,0 mm ligger plant mot kolfibern (Z 0…−2). Takfönster 12 × 20 (lokalt Y −8…+12) för lägre vikt + kylning (kolfibern blir tak där).
- Total höjd under plattan: **9,0** (ficka), rör A **22**. Med benen på 65,5 mm är det ~56 mm markfrigång under fickan.

## Fickan (återanvänd 1:1 från GPS-kombon, bara flyttad)
Lokalt Y: bay −17,8…−14,8, inre −14,8…+17,8.
| Detalj | Mått |
|---|---|
| Inre bredd × längd | **16,50 × 32,60** (+ bay **17,5 × 3,0** vid −Y) → 35,6 totalt, öppen i båda ändar |
| PCB-sits | 4,00 under taket (Z −6,0) |
| Lister | **1,70 breda × 1,40 höga**, 29,6 långa (Y −13,8…+15,8), 2,0 listfritt vid +Y-ingången |
| Kanal mellan lister | **13,10 × 1,40** |
| Inre höjd golv→tak | **5,40** |
| Golv | **1,60**, slits **12,70** bred, tvärbrygga **4,0** (Y −2…+2) |
| Väggar | **1,60** (ytterbredd 19,70). Tjockare mittparti utelämnat (öronen styvar redan) |
| Hållnabbar | 2 st **0,55 inåt × 2,0 × 1,0** från taket, Y −13,8…−11,8 (antennänden) |

## Placering / kablage
- RX hänger **under** bottenplattan (som gamla kameran): långt från propellrarna (≥25 mm under propplanet, ~35 mm utanför propdiskarna i plan vid mittlinjen) och inget i stacken.
- PCB skjuts in från **+Y (bak)** med IPEX-änden först mot −Y. Signalkablarna (5V/GND/TX/RX) går ut i +Y-änden och **upp genom plattans Ø4,0-hål på (±8, glob. Y −19,75)**, ~3 mm bakom fickans ände, till FC.
- Antenner (T-diversity, 90° mot varandra som i originalet):
  - **A – lodrät nedåt:** rör OD 7,1 / ID 5,1, 22 långt, på (X +6, lokalt Y −21,5) under fliken, 3 mm slits på bakre sidan överst där coaxen går in.
  - **B – vågrät sidled (−X):** U-spår ID 5,2 längs X (lokalt Y −26,5, X −9,85…+1,5), öppet nedåt, skenor 1,2 tjocka; antennen snäpps/limmas i + buntband om spåret. Alternativ: vrid spåret 90° → antennen pekar rakt fram (−Y) på mittlinjen (fritt från proppar men mer utsatt vid krasch).
  - Coax från IPEX ut genom bayen (−Y), längs takets undersida till A och B. Överskott av 15 cm coax läggs i en ögla under fliken/längs fickans sidor.

## Utskrift (PETG, inga supports)
- **Flänsytan (Z=0) ned mot bädden** – samma stil som kamerafäste v3/v4. Allt annat byggs uppåt: väggar, bossar, rör A, spår B lodräta.
- M3-fickor börjar på bädden och slutar i 90°-spets (45°), inget tak.
- Enda överhängen: PCB-listernas undersida (1,7 mm konsol från väggen) och golvets tvärbrygga (brygga 12,7 mm) – båda OK i PETG. Valfritt 0,3×45° fas i listens inre hörn.
- 0,2 mm lager, 3 perimetrar, 30 % infill.

## Fästelement
- 4× värmeinsats **M3×4×5** (OD 5): ficka **Ø5,2 × 4,0** från flänsytan + 90°-spets till 6,6, gods runt ≥1,9 mm. Pressas in plant med TS101 (~230 °C för PETG).
- 4× **M3×6** ovanifrån genom 2,5 mm kolfiber → 3,5 mm i insatsen (max M3×7).

## Vikt (uppskattad, solid PETG 1,27 g/cm³)
tak+flik 1,42 · väggar 0,80 · golv 0,48 · lister 0,14 · öron/bossar 1,28 · rör A 0,38 · spår B 0,16 cm³ → **≈4,7 cm³ ≈ 5,9 g solid**, **≈5–6 g** utskriven. + 4 insatser och 4 skruvar ≈ 1,6 g. RX 4 g.

## Att kolla innan CAD
- Plattans kontur mellan glob. Y −22 och −71 är ≥ ±10 (fickan) – öronen (±19,1) går ut mot plattkanten vid hålen; kontrollera att inget sticker ut mer än nödvändigt.
- Fliken täcker delvis plattans hål vid (±11,1, glob. Y −66,3) och (0, −57,3) – stör det något (buntband/batterirem)?
- Bekräfta sidled (−X) eller framåt (−Y) för antenn B, och att signalkablarna ska upp via Ø4,0-hålen.
