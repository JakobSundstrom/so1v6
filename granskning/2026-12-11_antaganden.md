# Granskning av antaganden 2026-12-11

Veckovis fredagsgranskning av SO1V6. Underlag: lokala repot /workspace/so1v6 (inklusive 6 lokala commits från 2026-12-06 som inte finns på GitHub, se fynd 1), commits sedan förra granskningen 2026-12-04, Rättarens anteckningar från 2026-12-06 och ArduPilots källkod. Inga FC-parametrar skrevs, inga kommandon skickades till FC:n och Pi:ns nätverk rördes inte. Inga filer rättades i denna körning; allt nedan är förslag.

Säkerhet: **Hög** = kontrollerat mot källa eller kod. **Medel** = starkt stöd men något är inte verifierat. **Låg** = möjligt fel, bör kontrolleras.

## 1. Repot på GitHub saknar allt från 2026-12-06 (process) – Hög
- **Vad:** origin/main skrevs om 2026-12-05 (redigering av personliga och nätverksuppgifter, repot är nu publikt). Lokala main skrevs aldrig om och har därför divergerat (ahead 72, behind 66). De 6 commits som gjordes 2026-12-06 (fältlogg, logganalys med `log8.bin` och `params.csv`, skisser och CAD för landningsben v4) finns bara lokalt.
- **Varför fel:** HANDOFF och fältloggen hänvisar till filer som inte finns på GitHub. Rättarens granskning av flygningen (2026-12-06) ligger bara i Rättarens egen arbetsyta, inte i repot.
- **Förslag:** En ren gren `sync-2026-12-11` finns lokalt med de 6 commits ovanpå origin/main (cherry-pick utan konflikter). Den är **inte** pushad, eftersom repot är publikt och `log8.bin`/`params.csv` innehåller GPS-position för flygplatsen (och därmed troligen var Jakob bor). Jakob avgör: pusha allt, pusha utan loggfilen (lägg `*.bin` i .gitignore), eller göra repot privat igen. Säkerhetskopia av gamla lokala main: gren `backup/pre-rebase-2026-12-11`.

## 2. Parameterförslaget MOT_THST_HOVER 0,08 är ogiltigt men står kvar i repot – Hög
- **Vad står:** `flights/2026-12-06/ANALYS.md` (tabell, steg 1) och `HANDOFF.md` (status 2026-12-06): "MOT_THST_HOVER 0,08 ... MOT_HOVER_LEARN 2 finjusterar sedan".
- **Varför fel:** ArduPilot har @Range 0,125 till 0,6875. `get_throttle_hover()` klampar till `AP_MOTORS_THST_HOVER_MIN = 0.125` och hover learn klampar också dit. 0,08 lagras men används som 0,125, och learn kan aldrig komma under 0,125.
- **Källa:** ArduPilot `libraries/AP_Motors/AP_MotorsMulticopter.h` och `.cpp` (master, kontrollerat 2026-12-11). Rättaren gav samma STOPP 2026-12-06 och föreslog i stället MOT_SPIN_MAX 0,70 + MOT_THST_HOVER 0,14 + LEARN 2 (avsteg från doc-intervallet 0,9 till 1,0 för SPIN_MAX), med THST_HOVER 0,125 som minsta alternativ.
- **Förslag:** Märk raden STOPP i ANALYS.md och HANDOFF och lägg in Rättarens alternativ som förslag som väntar på Jakobs val. Inget skrivs till FC:n utan Jakobs ja.

## 3. Landningsben v4: hylsorna (krypfix F1) finns inte i CAD-geometrin – Hög
- **Vad står:** `cad/landningsben/PARAMS_v4.txt` säger både "4x Ø3,4 genomgående + Ø6,2 försänkning 4 mm djup underifrån (4 mm klämtjocklek)" och "F1: mässingshylsa Ø6 x 7,8 mm i varje hål". SKISS_v4.md säger att skruvhålen ska vara Ø6,2 för hylsor och att TPU bara ska klämmas ca 0,2 mm.
- **Var:** `make_leg_v4.py` rad 11 (`CLAMP, P, HOLE, CB = 4.0, 6.18, 3.4, 6.2`) och rad 255 till 262: loopen som ska "skära F1-hålen igen" skapar cylindern men använder den aldrig, så v3-hålen lämnas som de är.
- **Varför fel:** En Ø6×7,8 mm hylsa får inte plats i en 4 mm djup Ø6,2-försänkning med Ø3,4 genomgång. Som STL:en ser ut nu klämmer skruvhuvudet 4 mm TPU, alltså exakt det kryp i skruvförbandet som fältloggen 2026-12-06 varnar för ("Inte TPU i fästblocket"). Påståendet "skruvarna cirka +8 mm längre" bygger också på den hylsa som inte finns. `DroneLeg_v4_PRINT.stl` och `DroneLeg_v4_x4_TPU.3mf` är redan klara för print.
- **Förslag:** Printa inte v4 innan detta är rättat. Alternativ: (a) Ø6,2 genomgående hål för 8 mm hylsor och längre skruvar (mät dagens skruvlängd först), eller (b) 4 mm hylsor i nuvarande försänkning med samma skruvlängd som idag. CAD-ändring kräver skiss och Jakobs ok. Kontrollera hålen i slicern (mät försänkningens djup).

## 4. Flygningen 2026-12-06 skedde efter borgerlig skymning, och det syns inte i fältloggen – Hög (tid), Medel (lampa)
- **Vad står:** HANDOFF: "Ingen flygning efter civil skymning utan grön blinkande lampa ... I Skellefteå slutar civil skymning ca 15:00 i december." ANALYS.md: lyft 16:46:46 svensk tid.
- **Varför fel:** Beräknat slut på borgerlig skymning i Skellefteå 2026-12-06 är ca 14:55 (Rättaren: ca 14:57). Flygningen skedde nästan två timmar senare, alltså natt enligt EU-definitionen. Ingen grön blinkande lampa finns dokumenterad på drönaren (NTF_LED_TYPES gäller FC:ns egna LED, "rött LED-test" står som öppen punkt). Rättaren noterade att det är andra gången. Fältloggen och ANALYS.md nämner inte mörkret, och flygplatsen (A3-avstånd) är inte loggad.
- **Källa:** Förordning (EU) 2019/947, bilaga, UAS.OPEN.060 punkt 2 (grön blinkande lampa vid flygning nattetid, tillagd genom 2020/639); punktens bokstav (g) i HANDOFF är inte omkontrollerad. Solberäkning för 64,75° N, 20,95° E.
- **Förslag:** Skriv in i fältloggen att flygningen var efter skymning. Lägg till en rad i checklistan: "Klockan före dagens borgerliga skymning (kolla dagens tid), annars grön blinkande lampa monterad och tänd." Logga plats och avstånd till bebyggelse vid varje flygning.

## 5. HANDOFF: "Kvar före hovringsförsök 2" är inaktuell, och flera grindar är inte dokumenterade som gjorda – Medel
- **Vad står:** HANDOFF och `cad/AKTIVT_PA_DRONAREN.md`: "Lastbärande del: grind 3 hos Rättaren (inklusive dragprov) krävs innan hovringsförsök 2" för batterihållare v11, samt ny parameterbackup, vägning, A3-plats i dagsljus.
- **Varför fel:** Flygningen 2026-12-06 har gjorts. Det finns ingen grind 3 för batterihållare v11 i Rättarens filer, ingen ny parameterbackup (utom `params.csv` läst efter flygningen) och ingen vägning. Listan ser ut som om försöket inte skett.
- **Förslag:** Byt rubrik till "Kvar före flygning 2", notera vilka punkter som hoppades över 2026-12-06 och behåll dem som krav. Vikten (AUW ≈ 855 g) används i lastberäkningen för v4 men är skattad, inte vägd.

## 6. HANDOFF: "tomgång drar grovt 14-25 A" står som skäl att stänga av batteriet – Hög (formulering)
- **Vad står:** HANDOFF status 2026-12-06: "stäng av eller koppla ur batteriet när inget ska göras (tomgång drar grovt 14-25 A)".
- **Varför fel:** Siffran i ANALYS.md gäller armad drönare med motorer på MOT_SPIN_MIN, inte disarmad. Disarmad strömförbrukning är inte mätt; ESC-telemetrin har dessutom ca 11 A offset med stillastående motorer, och strömgivaren är okalibrerad. Formuleringen kan ge fel bild av batteriförbrukning på marken.
- **Förslag:** "Armad tomgång (SPIN_MIN) drar enligt ESC-telemetri grovt 14 till 25 A. Disarmad förbrukning är inte mätt; koppla ändå ur batteriet när inget ska göras."

## 7. ANALYS.md: olika storlek på strömgivarens fel – Låg
- "läser ungefär en storleksordning för lågt" (nyckeltal) mot "ca 20 ggr för låg" (parametertabellen), och tomgångsström "ca 22 A" mot "14-25 A". Förslag: ange ett intervall och hur det räknats. Kalibrering ska ändå mätas, inte gissas (som ANALYS.md redan säger).

## 8. ANALYS.md: sjunkfart −3,1 m/s trots PILOT_SPD_DN 0 (= PILOT_SPD_UP 2,5) – Låg
- Loggad önskad sjunkfart överstiger 2,5 m/s. Troligen positionsregulatorns korrektion ovanpå pilotens begäran, men det står inte förklarat. Förslag: notera som oförklarat eller förklara med CTUN-fälten. Påverkar inte slutsatsen att PILOT_SPD_DN bör sänkas.

## 9. HANDOFF: två olika sätt att stoppa kameran – Låg
- "pkill -f "[d]rone_cam.py"" (status 2026-12-06) mot "systemctl --user stop drone-cam" (Åtkomst), där samma fil varnar för pkill -f i ssh. Med `Restart=on-failure` i `pi/systemd/drone-cam.service` startar inte systemd om tjänsten efter SIGTERM, så båda fungerar, men tjänsten måste startas igen med systemctl. Förslag: använd bara systemctl-varianten i HANDOFF.

## 10. HANDOFF beskriver teamkanalen som aktiv – Medel
- Avsnittet "Teamet" säger inget om att bottteamet är pausat sedan 2026-11-28 (Jakobs beslut, gäller tills han säger annat; bara fredagsgranskningen med Rättaren är undantagen). En ny chat som läser HANDOFF först kan börja delegera till kanalen. Förslag: lägg till en rad om pausen.

## Kontrollerat utan anmärkning
- Propellerregeln (tjock, rundad framkant först) står rätt i HANDOFF efter förra veckans rättelse.
- `tools/fc_logdl.py` och `tools/fc_volt_params.py` är läs-bara (LOG_REQUEST_*, PARAM_REQUEST_LIST), avbryter om FC:n är armad respektive vid låg spänning. Liten brist: `fc_volt_params.py` kraschar om ingen SYS_STATUS kommer inom 10 s.
- Parameternamnen i förslagen (PILOT_TKO_ALT_M, LOIT_SPEED_MS, THR_DZ m.fl.) finns i `params.csv` från ArduCopter 4.7.2. LOG_BITMASK 180222 → 180223 slår på bit 0 (ATTITUDE_FAST). MOT_BAT_VOLT_MAX/MIN 25,2/19,8 för 6S följer ArduPilots rekommendation (4,2 och 3,3 V per cell).

