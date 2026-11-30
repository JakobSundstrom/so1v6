# Kamerabilder mörka/röda/suddiga – analys 2026-11-28 (AI-botten)

Underlag: bara befintliga bilder på boxen, Pi och kamera orörda. Kontaktark: `2026-11-28_kamerabilder_kontakt.png`.

| Bild | Datum | Medel R/G/B | Skärpa (Laplace-varians) | Innehåll |
|---|---|---|---|---|
| insp_20261026_180710_0000.jpg | 26/10 | 158/93/46 | 40 | Riktig scen (rum, växt, person). Vidvinkel, varmt inomhusljus, OK |
| banktest_0000.jpg | 17/11 | 61/15/11 | 7 | Jämn rödbrun yta, ingen scen |
| drone_kamera_test.jpg | ≤18/11 | 16/6/1 | 2 | Nästan svart, bara en grön LED-fläck |
| syscheck.jpg | 19/11 | 32/8/4 | 32 | Jämn rödbrun yta med textur, ljusfläck i hörnet |
| syscheck2.jpg | 22/11 | 128/31/10 | 45 | Samma rödbruna yta, ljusare, ljuskälla nere till höger |

## Uppdatering 2026-11-28 efter CAD-botten
Skydd v1 och fäste v6 ligger utanför synfältet (`cad/kamera-skydd/kamera_skydd_v1_report.json`, `cad/kamera-faste/fov/`). Kameran pekar 22° från lodrätt nedåt, så på bänken ser den underlaget några cm bort. Huvudhypotesen är nu att bilderna visar bord/golv ofokuserat, inte något som täcker linsen. Testbild tas med drönaren ≥1 m över ljust golv eller under hovringen.

## Ursprunglig slutsats
Kedja: lins → bild → analys. Kameran och sensorn fungerar (26/10-bilden visar en riktig scen). Alla bilder efter monteringen på drönaren visar ingen scen alls, bara en rödbrun, ofokuserad yta som fyller hela bilden och ljusreflexer i ett hörn. Det tyder starkt på att något sitter några mm framför linsen: troligast kameraskyddet v1 eller fästet (22° v6) som skymmer, alternativt att drönaren stod med kameran mot en yta (bord, låda) vid alla tester.

Att det är rött och inte bara mörkt pekar på ljus som går igenom eller reflekteras i ett färgat/halvgenomskinligt material nära linsen. Mörkret är inte i första hand ett exponeringsfel.

## Undantag
- Kan inte uteslutas från bilderna: drönaren stod inomhus mot en vägg eller bordsyta vid alla tre tester.
- Ett fel IR-filter/AWB förklarar rödtonen men inte att scenen saknas helt.

## Checklista (efter hovringen, via Elektronikbotten och CAD-botten)
1. Jakob tittar på linsen: sitter skyddet/fästet eller något annat i bildfältet? Skyddsfilm kvar på linsen?
2. Ta en testbild med drönaren riktad mot ett ljust rum på ≥2 m avstånd (Elektronikbotten).
3. Samma bild med kameraskyddet borttaget, för jämförelse.
4. CAD-botten: kontrollera att skydd v1 och fäste v6 ger fritt synfält för IMX477-objektivet (vidvinkel).
5. När scen syns: AI-botten tar fram blur-tröskel och kollar AWB/exponering.
