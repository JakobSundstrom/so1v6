# Granskning av antaganden, 2026-12-04 (vecka 2026-11-27 till 2026-12-04)

Granskat: HANDOFF.md, TEAM_ARBETSFLODE.md, cad/AKTIVT_PA_DRONAREN.md, flygningar/2026-11-28_hovringsforsok1/ (faltlogg, motortest_checklista, motortest_2026-11-30), tools/*.py, commits 2026-11-27 till 2026-12-02. Inga FC-parametrar skrevs, inga kommandon skickades, Pi:n rördes inte.

Källor: ArduPilot "Connect ESCs and Motors" (https://ardupilot.org/copter/docs/connect-escs-and-motors.html), inklusive diagrammet QUAD X (BETAFLIGHT) (https://ardupilot.org/copter/_images/m_01_12_quad_x_bf.svg). EU-förordning 2019/947 (UAS.OPEN.040) för A3 och UAS.OPEN.060(2)(g) för nattbelysning.

## Status 2026-12-04 (efter Jakobs svar)

Jakob godkände dokumentationsrättelserna 2026-12-04 ca 16:30 (Europe/Stockholm). Han bekräftade att propellrarna sitter rätt efter bytet A↔B och C↔D: alla roterar rätt och har rätt blad åt rätt håll (tjock, rundad framkant först i rotationsriktningen). Batterihållaren som sitter på är den senaste versionen (v11 i cad/batterihallare/). Masten som sitter på är den senaste versionen (v5 i cad/gps-mast/). Vilken GPS-puck och vilket ELRS front clip som sitter är fortfarande inte bekräftat. Inga FC-parametrar ändrades, inga FC-kommandon skickades, Pi:n rördes inte.

Rättelserna är införda i `flygningar/2026-11-28_hovringsforsok1/faltlogg.md`, `flygningar/2026-11-28_hovringsforsok1/motortest_checklista.md`, `cad/AKTIVT_PA_DRONAREN.md`, `cad/README.md`, `cad/gps-elrs-combo/README.md`, `HANDOFF.md` och `tools/fc_magcal.py`.

## Fynd 1: kvarvarande baklänges propellerregel ("framkanten lägst")
- **Vad står:** "framkanten lägst i rotationsriktningen" (motortest_2026-11-30.md, del 1, Slutsats) och "framkant lägst i rotationsriktningen" (faltlogg.md, Nästa steg punkt 2). faltlogg.md säger också att "A:s framkant låg högt vid moturs rotation" var ett tecken på fel propeller.
- **Varför fel:** Samma fel som 2026-11-30, i andra ord. Den tjocka, rundade framkanten går först och ligger högre; den tunna bakkanten ligger lägre, så bladet trycker luft nedåt. "Framkant lägst" är omvänd stigning och ger luft uppåt. Diagnosen 2026-11-28 (byt A↔B, C↔D) byggde sannolikt på den omvända regeln, vilket förklarar att felet fanns kvar efteråt.
- **Källa:** ArduPilot: "The thicker edge is the leading edge which moves in the direction of rotation. The trailing edge is more radical scalloped and usually thinner."
- **Rättelse:** Instruktionsraderna är rättade med en markerad notering (originaltexten överstruken, historiken kvar). Diagnosmeningen i faltloggens försök 1 är kvar som historik, med en notering 2026-12-04 att "A:s framkant låg högt" faktiskt var korrekt enligt rätt regel. Jakob bekräftade samma dag att alla propellrar sitter rätt efter bytet.
- **Status:** Införd 2026-12-04.
- **Säkerhet:** Hög.

## Fynd 2: fel motornumrering i motortest-checklistan (FRAME_TYPE 12)
- **Vad står:** motortest_checklista.md kallar ramen "ArduCopter Quad X" och anger motor nr A=1, B=4, C=2, D=3. motortest_2026-11-30.md visar att FC har FRAME_TYPE 12.
- **Varför fel:** FRAME_TYPE 12 är Quad X (BetaFlight). Där är motor 1 = höger bak (B), 2 = höger fram (A), 3 = vänster bak (C), 4 = vänster fram (D). Rotationsriktningarna (A och C moturs, B och D medurs) är desamma, så motortestet och propellerplaceringen påverkas inte. Men numren styr vilken SERVO-utgång och vilken bit i SERVO_BLH_RVMASK som hör till vilken motor, och hur motorvärdena i loggar (t.ex. "motorer 1329/1348/1376/1423" i faltloggen) ska läsas.
- **Källa:** ArduPilot-diagrammet QUAD X (BETAFLIGHT).
- **Rättelse:** Tabellen i motortest_checklista.md är rättad till FRAME_TYPE 12: motor 1 = B höger bak, 2 = A höger fram, 3 = C vänster bak, 4 = D vänster fram. Bokstäverna A–D är förtydligade som testordning och positioner, inte FC-motornummer. RVMASK-bitar tillagda: B=1, A=2, C=4, D=8 (värdet 14 vänder A, C och D).
- **Status:** Införd 2026-12-04.
- **Säkerhet:** Hög för numreringen. Exakt vilken fysisk motor som sitter på vilken utgång är inte verifierat här, men motortestet 2026-11-30 bekräftade riktningarna per position.

## Fynd 3: AKTIVT_PA_DRONAREN.md motsäger sig själv om GPS-masten
- **Vad står:** GPS-mast-raden: v5 monterad, v4 sitter inte på drönaren. GPS/ELRS-kombo-raden: "separat puck v4 + mast v4 + front clip v10 är den senare uppdelade linjen".
- **Varför fel:** Inaktuellt efter rättelsen 2026-11-28. Samma typ av fel som när fel mastversion antogs tidigare.
- **Rättelse:** Kombo-raden och cad/gps-elrs-combo/README.md anger nu mast v5 (monterad). GPS-puck och ELRS front clip skrivs som designlinje v4 respektive v10, men vilken som sitter är fortfarande okänt. cad/README.md anger aktiv mast som v5.
- **Status:** Införd 2026-12-04. Puck och front clip kvarstår som obekräftade.
- **Säkerhet:** Hög att texten är inaktuell; vad som faktiskt sitter behöver Jakob bekräfta.

## Fynd 4: inaktuell batterihållarstatus
- **Vad står:** Batterihållare v11: "provpassning – Tattu R-Line V5 2200 mAh 6S väntas 2026-11-16".
- **Varför fel:** Batteriet finns (HANDOFF, faltloggen 2026-11-28 med Tattu 2200 6S). Det är inte bekräftat vilken hållare som användes vid försöket, eller om v11 fortfarande bara är provpassning. Batterihållaren är en lastbärande del (grind 3).
- **Rättelse:** Jakob bekräftade 2026-12-04 att den senaste batterihållaren sitter på (v11). Status i AKTIVT_PA_DRONAREN.md och cad/README.md är uppdaterad till monterad. Om det är just R-Line V5, och om hållaren är printad i PETG, är inte bekräftat. Grind 3 hos Rättaren (inklusive dragprov) krävs fortfarande innan hovringsförsök 2.
- **Status:** Dokumentation införd 2026-12-04. Grind 3 är kvar.
- **Säkerhet:** Medel.

## Fynd 5: hovringsförsöket 2026-11-28 skedde i mörker; nattregler inte kontrollerade
- **Vad står:** faltlogg.md: "ca 16:00–17:10, mörkt". HANDOFF säger nu att nästa försök ska ske i dagsljus.
- **Varför kan vara fel:** Inget i repot visar att reglerna för flygning i mörker i öppna kategorin (t.ex. krav på belysning) eller att platsen uppfyllde A3 (≥150 m från bostads-, kommersiella, industri- och rekreationsområden, inga oinblandade) kontrollerades. Platsen saknas i loggen.
- **Rättelse:** Dagsljusregeln är införd i HANDOFF.md: ingen flygning efter civil skymning utan grön blinkande lampa (UAS.OPEN.060(2)(g)); i Skellefteå slutar civil skymning ca 15:00 i december. Plats och A3-kontroll i fältloggmallen är fortfarande ett förslag, inte infört i denna omgång.
- **Status:** Dagsljusregeln införd 2026-12-04. Malltillägget är kvar som förslag.
- **Säkerhet:** Låg till medel (det är ett regelgap, inte ett bevisat fel).

## Fynd 6: små inkonsekvenser
- HANDOFF.md har rubriken "överlämning (2026-11-28)" men uppdaterades senast 2026-12-02. Förslag: uppdatera datumet vid varje ändring. **Status:** datumet är satt till 2026-12-04.
- HANDOFF "Prognos: lördag 28/11 ..." är passerad. Förslag: ta bort. **Status:** borttagen 2026-12-04.
- HANDOFF anger ca 850 g AUW utan vägning i repot. Förslag: väg drönaren flygklar med batteri och logga vikten (påverkar A3-klassning och tuning). **Status:** kvar före hovringsförsök 2 (vägning och tyngdpunkt).
- tools/fc_magcal.py skickar MAV_CMD_DO_START_MAG_CAL (autosave 0), alltså ett FC-kommando, inte bara läsning. Skriptet är korrekt men ska bara köras efter Jakobs ja. Förslag: skriv det överst i filen. **Status:** varning tillagd överst, inklusive att skriptet inte skickar DO_CANCEL_MAG_CAL.
- **Säkerhet:** Hög att texterna är inaktuella; låg risk.

## Kontrollerat utan fynd
- Motorriktningar i motortest_2026-11-30 (A moturs, B medurs, C moturs, D medurs) stämmer med ArduPilot Quad X och Quad X (BetaFlight).
- "Tjocka kanten först i rotationsriktningen" i HANDOFF och motortest del 2 stämmer med ArduPilot.
- "Motorerna vändes INTE (skulle invertera girstyrningen)" är rätt resonemang.
- GPS-mast v5 monterad är konsekvent mellan HANDOFF och AKTIVT (utom fynd 3).
- A3-regeln i HANDOFF (≥150 m från bebyggelse, inga oinblandade) stämmer med UAS.OPEN.040.
- fc_halsokoll.py och fc_kurs.py begär bara dataströmmar (läsning).
