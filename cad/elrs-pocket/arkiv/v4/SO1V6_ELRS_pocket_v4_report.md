# SO1V6 – ELRS-ficka v4 = v3 + två tuber genom T-armarna

v3 oförändrad (ficka 16,50×32,60, botten, framvägg, Ø3,2 genomgående på 29,2×25, T 30×30×3,5).
**Nytt:** två tuber, **Ø3,0 invändigt (genomgående hål), vägg 1,0 → Ø5,0 utvändigt**, 20 mm långa, fusionerade genom T-armarna.
Script: `build_elrs_pocket_v4.py` (parametrar `TUBE_ID, TUBE_WALL, TUBE_X, TV_TOP, TV_LEN, TH_LEN`).

| Tub | Läge (lokalt; origo = hålmönstrets centrum, Z=0 = kolfiberns undersida) | Mått |
|---|---|---|
| Vertikal (Z) | genom **+X-armen**, centrum X +10,0 / Y −44,9 (mitt i armen) | Z −1,0 … −21,0 = 20 lång; 6,0 ovanför T, 3,5 i T, 10,5 under T |
| Horisontell (Y, fram–bak) | genom **−X-armen**, axel X −10,0 / Z −8,75 (mitt i plattan) | Y −34,9 … −54,9 = 20 lång; 7 bakom tvärbalken, 6 i den, 7 framför |

Kontroller: båda hålen fria hela vägen; vägg 1,0 mätt; horisontella tuben buktar 0,75 över/under den 3,5 tjocka plattan (Ø5 > 3,5). Ingen krock med bottenplattan eller PCB:n. 1 solid, giltig.
Totalt 36,2 × 71,2 × 21 mm, 5 675 mm³ ≈ **7,2 g PETG** solid. Globalt sticker delen nu ut 12,8 mm framför kolfibernosen (tuben).

Print: samma som v3 (T nedåt) → vertikala tubens nedre 10,5 mm sticker ner i bädden — **vänd hellre delen eller sätt tree-supports**; horisontella tuben behöver lite support under sig.
