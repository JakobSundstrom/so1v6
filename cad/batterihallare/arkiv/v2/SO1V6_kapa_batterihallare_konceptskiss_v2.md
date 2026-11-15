# Konceptskiss v2 — kåpa med batterihållare

Skiss endast. Ingen CAD, inga STL/FCStd/STEP. Befintlig kåpa v6, pi-låda v11 och lock v12 är orörda. Ska godkännas innan ev. CAD.

Skiss: `/workspace/so1v6-assembly/kapa/skiss/SO1V6_kapa_batterihallare_konceptskiss_v2.png`

## Tanke

Remmen är fortfarande den primära hållningen. Sidoväggarna är styrning och skydd, inte ett grepp som klämmer packen. Långa väggar kan annars fjädra och belasta GPS-fästet, därför något tjockare vägg än kåpa v6, lägre höjd än i skiss v1, filéer och kjol mot bakre örat, och ett fäste som bara använder de gängor som redan finns.

Frontformen R4 och det öppna taket behålls. Ingen hög bakvägg i 4,75 mm-spalten mellan pack (Y=69) och GPS-bottenplatta (Y=73,75).

## Föreslagna mått (koncept, inte CAD-låsta)

| Del | Förslag | Kommentar |
|---|---|---|
| Sidovägg tjocklek | 2,0 mm | upp från kåpa v6:s 1,6 mm, för det långa spannet |
| Sidovägg höjd | 28 mm | se nedan |
| Sidospel mot pack | ~2,0 mm (inner ±19,0) | packkuvert 34 mm |
| Vägg ytter | ±21,0 mm | toppplatta slutar ±21,25 — bara 0,25 mm marginal, bevakas i CAD |
| Fot | 3 mm hög, vilar på plattan | inte 4 mm utåt — det ryms inte på plattan. Ev. tunn utkragning till ±21,25. Innermått mot pack avrundat R≥2, ingen press mot LiPo |
| Filé kåpa–vägg | R≥4 | |
| Kjol/gusset bak | ~2 mm, filéad | mot bakre örat |
| Bakre öra/fläns | 3,0 mm på GPS-plattan (z=105–108) | urtag så buntbandsslitsar (x=±5,5) och maststolpen lämnas fria |
| Klarhål | Ø3,3 | samma som befintliga genomgående M3-hål |

**Varför 28 mm och inte ~40 mm.** Skiss v1 visade ungefär kåpans bakkantshöjd (~40 mm / 39,65 mm). Det är sänkt till 28 mm som en medveten avvägning: lättare långvägg och kortare hävarm mot GPS-fästet, inte ett tyst formbyte. Nosformen R4 är orörd. Packen sticker upp ~22 mm över väggen så remmen går över. I väggens överkant en avrundad sadel för remmen — ingen sluten slits mitt på väggen, och inga vassa kanter mot packen.

## Fäste — klarhål in i befintliga gängor, inga nya insert i kåpan

Fram, oförändrat: klarhål Ø3,3 + försänk Ø6,4, M3×8 i distans 2/5 vid (±14,6, −52,88). Inga insert i kåpan.

Bak, enligt GPS-mast v4 (build + section_insert, inte gissat):

- 5 mm bottenplatta, Y=73,75–91, z=100–105.
- Insert-ficka Ø4,0×4,0 mm uppifrån (z=101–105, 0,4 mm fas) och Ø3,3 genom 1 mm golv, vidare genom kolfibern (z=98–100) ner i distans 7/8 vid (±11,0, 80,75).
- Befintlig skruv är redan M3×12 uppifrån längs den banan.

Förslaget är därför en 3 mm fläns *ovanpå* bottenplattan med enbart klarhål Ø3,3, och en längre skruv uppifrån (koncept M3×16* — längden är inte provad) genom fläns → samma ficka → golv → kolfiber → distans. Ingen andra insert i örat. Det är fysiskt trovärdigt om den monterade inserten är genomgående: CAD visar redan en öppen bana, och rapporten beskriver M3×12 genom ner i distanserna.

Om en *sluten* insert sitter i fickan når skruven inte distansen. Då krävs genomgående insert eller en ändrad GPS-fog — endast som koncept; GPS-CAD är inte ändrad här.

Insertens artikel, ytterdiameter och längd är inte angivna i källorna. Bara fickan Ø4,0×4,0 är verifierad. Inga mått har hittats på. En M2,5-ficka (t.ex. Ø3,5) har inte återanvänts som M3. Övre GPS-platta använder M2-insert Ø3,2×4,0 — det är en annan fog.

Ramhål under packen (±14,6, −27,88 / +27,88) används inte.

## XT60

Ovalt **hål** (inte öppen slits) i vänster vägg: −X, vänster i flygriktningen, nos uppåt i planen. 20×12 mm, rundat, dimensionerat för kontakt-hus — inte bara kabel. Offentlig Amass-referens 16,0×8,1 mm (längd typiskt 20,5 mm) plus spel. Varianter (t.ex. XT60H) finns, så måttet är villkorat mot det faktiska huset på packen. Preliminär plats Y≈−30, Z≈112, nära packens framkant; packens kontaktsida är inte känd, så läget är justerbart och inte slutgiltigt.

## Grov vikt (inte CAD-validerad)

Tilläggsvolym räknad på förslagsmåtten, inte på en solid: två väggar 110×28×2,0 minus hålet, plus öron och kjol ≈ 13 cm³. Med PETG 1,27 g/cm³ (samma densitet som i mast v4) ≈ 17 g vid 100 %. Kåpa v6 är 11,4 g vid 100 % (ur v6-rapporten). Typisk utskrift med infill väger mindre. Ingen hållfasthetsberäkning, inga lastgränser.

## Kvar att mäta innan CAD

- Faktisk XT60 på Tattu-packen (hus, kabelriktning, var kontakten sitter).
- Bakre propellmarginal (preliminärt ~8–9 mm, måste kollas, inte satt som OK).
- Kantavstånd vägg/fot mot toppplattans ytterkant ±21,25.
- Skruvlängd och gängingrepp i distans 7/8 med 3 mm extra fläns.
- Om den monterade GPS-inserten faktiskt är genomgående.
- En- eller tvådelad utskrift — senare CAD-fråga.
