# Konceptskiss v3 — kåpa med batterihållare

Skiss endast. Ingen CAD, inga STL/FCStd/STEP. Kåpa v6, pi-låda v11 och lock v12 är orörda.

Skiss: `/workspace/so1v6-assembly/kapa/skiss/SO1V6_kapa_batterihallare_konceptskiss_v3.png`

Ändringar mot v2: XT60-hålet i vänster vägg är borttaget. En rundad tvärbalk bakom packen ger extra stöd. Kåpans tak sänks så det ligger i linje med väggarna (28 mm / z=128). Samma väggmått och samma GPS-fog som i v2.

## Tvärbalk (förslag)

| | |
|---|---|
| Tvärsnitt | 5 × 5 mm, rundad R≈1,5 |
| Läge Y | 70,5–75,5 (bakom packens bakkant Y=69, inte över packen) |
| Spel | 1,5 mm till packen, 1,8 mm till GPS-stolpen (Y=77,34) |
| Höjd | ovansida z=128 (i linje med väggarna), undersida z=123 |
| Mot GPS-plattan | balken går 1,75 mm in över plattans framkant (Y=73,75) men 18 mm ovanför den (platta z=100–105) — ingen konflikt med M3-flänsen vid Y=80,75 |

Packen kan lyftas rakt upp. Balken sitter bakom fotavtrycket, inte över det. 4,75 mm-spalten vid plattan räcker inte för en 5 mm balk *i plathöjd*; därför ligger balken uppe vid väggtoppen, delvis ovanför GPS-plattans framkant och framför stolpen.

## Kabel och öppning bak

XT60-hålet behövs inte när bakkanten är öppen. Kandidatöppning *under* balken, i spalten pack–GPS-platta (snitt Y≈72):

- fri bredd 38 mm (innervägg ±19)
- höjd ≈23 mm (z=100–123)
- över GPS-plattans framkant blir höjden ≈18 mm (z=105–123)
- Y-djupet i den rena spalten är bara ~3,25 mm

Det är tillgänglig area, inte en verifierad kabelväg eller böjradie. Ett XT60-hus (~16×8 mm) rör sig inte fritt i det djupet. Om kabeln lämnar nära packens ovansida (z=150) sitter den 22 mm *ovanför* balken och måste gå över eller runt, inte under. Under-väg är bara tänkbar om kabeln kommer lägre. Det faktiska läget på packen är inte känt.

## Sänkt tak

Vägghöjd 28 mm (z=128) som i v2. Kåpans tak kapas dit så väggtoppen blir en linje. Rundad nos R4 behålls: där v6 redan är lägre än 28 mm (framför Y≈−60,5) ändras inte profilen.

Ur v6-mesh: taket ligger över z=128 just från Y≈−60,5 till bakkanten Y=−41 (zmax 139,6). Vid de främre M3-bultarna (Y=−52,88) är v6-taket z≈133,8–136,5. Försänkningen Ø6,4 går redan genom taket (z=102,5–135,7). Det sänkta taket lämnar hålet öppet ovanifrån, med god marginal till huvudet vid z≈102,5.

## Vad som finns inne i kåpan

Inga modellerade elektronikdelar sitter i kåpans hålrum ovanför barlastfickan.

- Barlastficka 0,84 cm³ (valfritt bly, rapport 8,6 g): X=±6, Y=−65,5…−54,5, z≤106,4. Cirka 22 mm under det nya taket.
- ELRS-clip v10 sitter *under* toppplattan, z=72–98, Y=−69…−46. Rapporten ger 2,0 mm spel mot kåpan. Inte inne i kåpan.
- Kamera/kamerafäste enligt befintliga bbox: z≤74, mest bakom/under plattan. Inte under det sänkta taket.

Sänkt tak till z=128 når inte dessa.

## Oförändrat från v2

Sidovägg 2,0 × 28 mm, sidospel ~2 mm, fot 3 mm på plattan (inte 4 mm utåt), filéer R≥4 / R≥2, kjol ~2 mm, bakre öra 3 mm med klarhål Ø3,3 in i befintlig GPS-ficka Ø4,0×4,0, koncept M3×16* uppifrån. Ingen ny insert. Insertartikel ej känd. Remmen är primär hållning.

## Grov vikt

Samma klass som v2 (~13 cm³, ≈17 g vid 100 %), plus balk ~1 cm³, minus sänkt tak (litet). Grovt ~14 cm³, ≈18 g PETG vid 100 % (densitet 1,27). Ej CAD-validerat, ingen FEA.

## Kvar att mäta

- Kabelläge och kontakt på Tattu-packen (behövs för att säga om vägen blir under, över eller runt balken).
- Böj och passage bak, inklusive Y-djupet i spalten.
- Bakre propellmarginal (preliminärt ~8–9 mm, inte OK-satt).
- Kantavstånd mot toppplattan ±21,25.
- Om GPS-inserten är genomgående, skruvlängd i distansen.

CAD först efter godkännande.
