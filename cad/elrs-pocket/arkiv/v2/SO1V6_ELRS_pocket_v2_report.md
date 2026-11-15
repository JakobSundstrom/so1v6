# SO1V6 – ELRS-ficka v2 (enkel) – Matek ELRS-R24-TD

Det här är bara fickan: botten, en stängd ändvägg och 4 genomgående M3-hål. Inga insatser, inga antennfästen.
Skript: `build_elrs_pocket_v2.py` (FreeCAD 1.1.4 freecadcmd, alla mått ligger i `P`). B-rep giltig, 1 solid; STL:en är vattentät.

## Filer (/workspace/elrs-mount/)
- `SO1V6_ELRS_pocket_v2.stl`: utskriftsklar. Kolfibersidan (Z=0) ligger ned mot bädden, så det behövs inga supports.
- `SO1V6_ELRS_pocket_v2.FCStd`: delen plus en dold referens-PCB 28×16×1. `.step`: exakt solid i lokala koordinater.
- `SO1V6_ELRS_pocket_v2_mounted_local.stl` / `_global.stl`: monterat läge (global = passar `bottom-plate.stl`).
- `SO1V6_ELRS_pocket_v2_preview_iso.png` (render från `render_elrs_pocket_v2.py`), `build_elrs_pocket_v2_out.json`: alla mätvärden.

## Mått (uppmätt på solid, från GPS-kombon)
| | |
|---|---|
| Inre bredd × längd | **16,50 × 32,60** |
| PCB-lister | 1,70 × 1,40, hela längden; PCB-sits **4,00** under kolet |
| Kanal mellan lister | 13,10 × 1,40 |
| Golv | **1,60, helt** (ingen slits) |
| Sidoväggar / ändvägg | 1,60 |
| Inre höjd golv→kol | 5,40; total höjd 7,0 |
| Topp | **öppen: kolfiberplattan är taket**, precis som i kombon där plattan var tak (97 % täckt av kol) |
| Ände FRAM (−Y) | **stängd vägg**. Överst finns ett coax-hack 10 brett × 2,0 djupt (Z 0…−2). Väggen tar ändå i hela PCB-kanten (PCB Z −4…−3) |
| Ände BAK (+Y) | öppen: där skjuter man in RX och kablarna går ut |
| Skruvlister | 2,0 tjocka, från väggen ut till X ±14,5 (plattkanten) + en Ø7-platta runt varje hål |
| Ytter | 36,2 × 34,2 × 7,0 |

## Hål (Ø3,2 genomgående)
| Lokalt (X, Y) | Globalt (X, Y) |
|---|---|
| (±14,6, −12,5) | (±14,6, −52,88) |
| (±14,6, +12,5) | (±14,6, −27,88) |
C–C **29,200 × 25,000** ✔. Lokalt origo = globalt (0, −40,38), Z=0 = plattans undersida.

## Vikt
Solid volym 2 666 mm³ ger **3,4 g PETG**. Utskriven blir den ≈ 3,2–3,4 g (allt gods ≤ 3 mm). Med RX 4 g och 4 skruvar.

## Placering och kontroller
- Globalt ligger delen på Y −58,28 … −24,08. Ingen interferens med bottenplattan och ingen med PCB 28×16×1 på sitsen.
- 93 % av översidan ligger an mot kol. Resten hamnar under plattans egna öppningar, bland annat slitsarna vid X ±10…12 och glob. Y −46…−40, som skruvlisten täcker.

## Montering
- RX skjuts in bakifrån (+Y) med IPEX-änden mot den stängda framväggen och komponentsidan upp mot kolet. Coax går ut genom hacket.
- M3 sätts **underifrån**: genom plasten (2,0) och upp genom kolet (plattans hål Ø3,0). Ovanpå passar **M3×8 + låsmutter**. Är plattan gängad räcker M3×6.
- Den öppna bakänden kan säkras med en tejpbit eller ett buntband om det behövs.

## Utskrift
Lägg kolsidan ned (STL:en är redan vänd). PETG, 0,2 mm, 3 perimetrar. Det finns två överhäng: listerna (1,7 mm konsol) och golvet, som blir en brygga på 13,1 mm. Båda går utan support.
