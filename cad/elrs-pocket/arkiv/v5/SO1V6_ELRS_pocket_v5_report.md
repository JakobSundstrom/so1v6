# SO1V6 – ELRS-ficka v5 = v4 + två LED-tuber under T-stammen

v4 är helt oförändrad: fickan 16,50×32,60, botten, framvägg, Ø3,2 genomgående på 29,2×25, T 30×30×3,5, den vertikala antenntuben (+X-armen) och den horisontella (−X-armen).
**Nytt:** två LED-tuber, **Ø5,0 invändigt (fritt hål), vägg 1,0, alltså Ø7,0 utvändigt**, 20 mm långa, bredvid varandra under T-stammen och längs den (Y-led). Framänden ligger jäms med T-spetsen.
Script: `build_elrs_pocket_v5.py` (parametrar `LED_ID, LED_WALL, LED_LEN, LED_PITCH, LED_SINK`).

| | Lokalt (origo = hålmönstrets centrum, Z=0 = kolfiberns undersida, fram = −Y) |
|---|---|
| Axlar | X **−3,0 / +3,0** (c/c 6,0, 1,0 mm gemensam vägg mellan hålen), Z **−13,5** |
| Längd | Y **−47,9 … −27,9** = 20 mm (framkant = T-spetsen −47,9) |
| Utvändigt | X −6,5 … +6,5 (13 mm brett, T-stammen är 10), Z −10,0 … −17,0 |
| Fäste | tubtoppen går 0,5 mm in i T:ets undersida (−10,5); hålets topp −11,0, så hålet ligger helt under T |
| Avstånd | ca 1,0 mm fritt mot den vertikala antenntuben (X 7,5), ingen kontakt med den horisontella |

Kontroller: båda Ø5-hålen fria hela vägen, väggarna 1,0 mätta, 1 solid som är giltig, ingen krock med bottenplattan eller PCB:n.
Totalt 36,2 × 71,2 × 21 mm, 6 331 mm³, ungefär **8,0 g PETG** solid (v4 var 7,2 g).

Print: samma orientering som v4. LED-tuberna ligger horisontellt och behöver lite support under sig. Den vertikala antenntuben behöver fortfarande support eller att delen vänds.
