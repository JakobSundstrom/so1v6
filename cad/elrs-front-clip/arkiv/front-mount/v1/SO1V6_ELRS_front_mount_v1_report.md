# SO1V6 – ELRS-fäste FRAM v1 (Matek ELRS-R24-TD) – CAD-rapport

Byggd med **FreeCAD 1.1.4 (freecadcmd)** från skiss v1 (`ELRS_front_mount_sketch_v1.md`), skript `build_elrs_front_v1.py` (alla mått = parametrar i `P` högst upp).
Kontroll: B-rep giltig, **1 solid**; STL **vattentät**, 1 kropp, konsekvent winding.

## Filer (/workspace/elrs-mount/)
| Fil | Innehåll |
|---|---|
| `SO1V6_ELRS_front_mount_v1.stl` | **utskriftsklar** (mm), flänsen ned på bädden (Z=0), centrerad |
| `SO1V6_ELRS_front_mount_v1.FCStd` | FreeCAD-dok: `ELRS_front_mount_v1` + dold PCB-referens 28×16×1 |
| `SO1V6_ELRS_front_mount_v1.step` / `.brep` | exakt solid, lokala koordinater |
| `SO1V6_ELRS_front_mount_v1_mounted_local.stl` | monterat läge, lokala koordinater |
| `SO1V6_ELRS_front_mount_v1_global.stl` | monterat läge i SO1V6-sammanställningens koordinater (passar `so1v6-assembly/parts_out/bottom-plate.stl`) |
| `*_preview_iso.png`, `*_preview_iso_top.png`, `*_preview_bottom.png`, `*_preview_side.png` | förhandsbilder |
| `build_elrs_front_v1.py`, `render_elrs_front_v1.py`, `build_elrs_front_v1_out.json` | skript + alla mätvärden |

## Koordinater / placering
- Lokalt: origo = mitten på främre 29,2×25-mönstret, X tvärs, **FRAM = −Y**, Z=0 = bottenplattans undersida, delen hänger mot −Z.
- **Lokal → global:** X = X, **Y_glob = Y_lok − 40,38**, Z_glob = Z_lok + 65,5 (plattans undersida i assembly-STL:en).
- Delen spänner globalt Y **−70,88 … −22,58** (nosen på plattan −82,46 → 11,6 mm marginal). Bakänden ligger 2,8 mm framför Ø4-kabelhålen (±8, −19,75).
- Ingen interferens med bottenplattan (0,000 mm³).

## Hålcentra (uppmätta på färdig solid)
| Lokalt (X, Y) | Globalt (X, Y) |
|---|---|
| (−14,6, −12,5) | (−14,6, −52,88) |
| (+14,6, −12,5) | (+14,6, −52,88) |
| (−14,6, +12,5) | (−14,6, −27,88) |
| (+14,6, +12,5) | (+14,6, −27,88) |
→ **29,200 × 25,000 C–C** ✔ (= holes.json).

## Huvudmått
- Total: **38,2 (X, över öronen) × 48,3 (Y) × 22,0 (Z, rör A)**; fickkropp 9,0 under plattan, öron 7,0.
- Fläns/tak 2,0 (Z 0…−2), takfönster 12×20 (lokalt Y −8…+12).
- Öron: Ø9-bossar på (±14,6, ±12,5), armar 9 breda × 2,0 i flänsplanet + 6 mm bred fullhöjdsvägg boss↔fickvägg.
- Insatsficka: **Ø5,2 × 4,0** från flänsytan + 90°-kon till spets Z −6,6; 0,4 mm botten kvar; gods runt insats 1,9.

## Fickan – uppmätt på solid (mål från GPS-kombon)
| Detalj | Uppmätt | Mål |
|---|---|---|
| Inre bredd | **16,500** | 16,50 |
| Inre längd (sidoväggar) | **32,600** (Y −14,8…+17,8) | 32,60 |
| Bay | **17,500 × 3,0** (Y −17,8…−14,8), golv 1,4 | 17,5 × 3,0 |
| Lister | 1,70 × 1,40, längd **29,6** (Y −13,8…+15,8) | idem |
| Kanal mellan lister | **13,100** | 13,10 |
| PCB-sits under tak | **4,00** (Z −6,0) | 4,00 |
| Golv / golvslits | 1,60 / **12,700**, tvärbrygga 4,0 (Y −2…+2) | idem |
| Väggar | 1,60 (ytter 19,70) | idem |
| Nabbar | 2 st 0,55×2,0×1,0, bredd mellan **15,40**, Y −13,8…−11,8 | idem |
| Ändar | öppna båda (+Y inskjut/kablar, −Y bay/coax) | idem |
| PCB 28×16×1 på sitsen | 0,000 mm³ interferens | – |

## Antenner
- **A (lodrät ned):** rör OD 7,1 / ID 5,1, Z 0…−22, centrum (X +6, lokalt Y **−21,0**); hålet går genom flänsen; coax-slits 3 bred × 4 hög (Z −2…−6) på bakre sidan överst, öppnar mot bayen.
- **B (sidled −X):** U-spår ID 5,2 längs X (lokalt Y −26,5, X −9,85…+1,5), skenor 1,2 × Z −2…−8, öppet nedåt, **snäpplister 0,45/sida** vid Z −7,2…−8 med infasning (öppning 4,3) – antennen trycks in underifrån och ligger mot taket (centrum Z −4,6). Komplettera med en droppe lim/buntband.

## Vikt
- Solid volym **4 663 mm³ → 5,92 g PETG** (1,27 g/cm³, 100 %).
- Utskriven (3 perimetrar, 30 % infill): **≈ 5,3–5,9 g** (nästan allt gods ≤ 2 mm blir massivt av perimetrarna).
- + 4× M3×4×5 mässingsinsats (~0,25 g st) + 4× M3×6 (stål ~0,4 g st / alu ~0,15 g st) ≈ 1,6–2,6 g. RX 4 g.

## Utskrift (PETG, inga supports)
- **Flänsytan ned** (STL:en är redan vänd, Z=0 = bädd, 904 mm² bäddkontakt). Allt byggs uppåt.
- Insatsfickor börjar på bädden och slutar i 45°-kon – inget tak.
- Överhäng som finns (alla OK i PETG utan support): PCB-lister 1,7 mm konsol; bay-golvets kanter 2,4 mm konsol (3 mm långa); golvets tvärbrygga 12,7 mm; coax-slitsens överkant 3 mm brygga; snäpplistens överdel är 45°.
- 0,2 mm lager, 3 perimetrar, 30 % infill, ev. brim (stor bäddyta – brukar inte behövas).

## Montering
1. Pressa 4× **M3×4×5** värmeinsatser plant i flänsytan (TS101 ~230 °C).
2. Skjut in RX från **+Y (bak)**, IPEX-änden först, komponentsidan upp mot taket/kolfibern.
3. Coax: A via slitsen in i röret (antennen ned genom röret), B snäpps in i spåret och pekar ut åt −X.
4. Signalkablar ut i +Y-änden, upp genom Ø4-hålen (±8, glob. −19,75) till FC.
5. 4× **M3×6** ovanifrån genom 2,5 mm kolfiber (3,5 mm gänga i insatsen; max M3×7).

## Avvikelser från skiss v1
1. **Bosshöjd 6,6 → 7,0** – med 90°-kon från Ø5,2 hamnar spetsen på −6,6; 7,0 ger 0,4 mm sluten botten i stället för en spets i ytan.
2. **Fullhöjds-vägg 6 mm** mellan varje boss och fickväggen – annars blev det en 0,26 mm smal spalt under armen (Z −2…−7) som inte går att skriva ut snyggt. +0,09 g.
3. **Rör A flyttat Y −21,5 → −21,0** så det smälter ihop med fickans framkant (vid −21,5 blev det en 0,15 mm spalt). Rörets bakvägg sticker 0,35 mm in i bayens mynning (X ≈ 3,7…8) – coax till B passerar fritt på −X-sidan.
4. U-spår B gjort rakt (plant tak = takets undersida) med snäpplister 0,45 i nederkant; hål för rör A genom flänsen.

## Att notera
- Öronen (±19,1) sticker ut **~1,0 mm** utanför plattans hålöron (plattan ±18,09 vid hålen) – som i skissen; ofarligt, men går att trimma (t.ex. `BOSS_D` 8,0 → 0,7 mm utstick, gods 1,4).
- Flänsen täcker plattans öppningar vid glob. (0, −57,4) och (±5, −66) – kolla att de inte behövs för buntband/batterirem.
- Snäpptoleransen på B (0,45) och fickbredd 16,5 kan behöva ±0,1 beroende på skrivare.
