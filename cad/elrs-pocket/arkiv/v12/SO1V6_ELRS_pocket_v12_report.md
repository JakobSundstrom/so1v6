# SO1V6 ELRS-ficka v12 – stödfri

## Utskriftsläge
**Stående på T-spetsen** (framsidan, −Y, mot bädden), fickans öppna bakände uppåt. `SO1V6_ELRS_pocket_v12.stl` är redan orienterad så: 43,1 × 20,0 × 64,2 mm.
- Supports AV. Använd **brim 5 mm**: delen är 64 mm hög och står på ca 270 mm².
- PETG Balanced, 0,2 mm lager, 3–4 perimetrar. Det går fint att skriva ut den ensam på plattan.

## Varför den inte behöver stöd
- Alla tuber som går längs Y blir lodräta i utskriften: LED-tuberna (Ø5,4), den vågräta antenntuben (Ø5,1) och fickan med hyllor. De står direkt på bädden eller växer rakt upp.
- **Kil framför fickan** (nytt): mellan kolet (Z 0) och T:ns ovansida fyller en kil ut utrymmet framför fickan. Kilens undersida är en 43,5°-kon som växer ut från T-stammen. Den bär fickans framvägg, M3-listerna och de främre öronen, som annars hängde rakt ut i luften.
  - Antennslitsen 5,5 × 5,5 och kabelurtaget 10 × 2 går rakt igenom kilen, så antennerna kommer fortfarande ut framåt.
  - Kilens ovansida ligger mot kolet, vilket ger mer anliggning (89 % av ovansidan på kolfiber).
- **Droppformade öron**: M3-öronen har en 45°-spets nedåt i utskriften i stället för att vara runda, så de växer ut ur listen.
- **Lodräta antenntuben** (+X-armen) ligger ner i utskriften. Den har en plan fot mot bädden och är droppformad uppåt, både utsida och hål. Antennen sitter fortfarande i Ø5,1 runt, med en liten 45°-topp.
- Kvar över 45° är bara taket i de fyra Ø3,2 M3-hålen (vanliga små hål, ca 8 mm² totalt) och en 0,1 mm-kant. Se `SO1V6_ELRS_pocket_v12_overhang_map.png`.
- v11 hade ca 1 800 mm² överhäng i sitt tidigare utskriftsläge.

## Ändrade mått jämfört med v11
- Vågräta antenntuben (−X-armen) börjar nu i linje med T-spetsen: **Y −47,9 … −34,9, 13 mm lång** (var 20 mm och stack ut 7 mm framför T). Bakänden ligger på samma ställe.
- Lodräta antenntuben är flyttad 0,55 mm bakåt (Y −44,35) så att framsidan ligger i linje med T-spetsen. Z +1,25 … −18,75 som förut.
- Allt annat är som i v11: ficka 16,5 × 32,6, PCB-sätet 4,0 mm under kolet, hyllor, framslits 5,5 × 5,5, LED-tuber ID 5,4 / OD 7,4 med c-c 6,4, plant bakom LED-tuberna, antenntuber ID 5,1 / OD 7,1, 4 × Ø3,2 på 29,2 × 25 för M3 genom kolet.
- Vikt 9,5 g massivt (v11: 7,4 g). Kilen väger ca 2,7 g.
- Monterad: 0 mm³ krock med bottenplatta och kamplattor (0,5 mm fritt till kamplattorna, som förut).

## Filer
- `/workspace/elrs-mount/`: `SO1V6_ELRS_pocket_v12.stl` (utskrift), `.FCStd`, `.step`, `_mounted_local.stl`, `_global.stl`, `_preview.png`, `_overhang_map.png`, `build_elrs_pocket_v12.py`, `overhang_check.py`
- Montering: `/workspace/so1v6-assembly/SO1V6_assembly_ELRS_v12.stl` med renders `SO1V6_assembly_ELRS_v12_*.png`, och 3D-viewer `web-viewer/SO1V6_assembly_ELRS_v12_viewer.html` (med GPS-mast v3 och kameracaset med det öppna sidohålet)
