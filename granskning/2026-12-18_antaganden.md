# Granskning av antaganden 2026-12-18

Veckovis fredagsgranskning av SO1V6. Underlag: lokala repot /workspace/so1v6 (samt origin/main 668c50e), genomgång av dokumentation, parameterdump från 2026-12-06, SITL-filer, batterikalkyl, Pi-skript, verktyg och CAD-filer för landningsben v4, kontrollerat mot ArduPilots källkod (master). Inga FC-parametrar skrevs, inga kommandon skickades till FC:n och Pi:ns nätverk rördes inte. Inga filer rättades i denna körning; allt nedan är förslag.

Säkerhet: **Hög** = kontrollerat mot källa eller kod. **Medel** = starkt stöd men något är inte verifierat. **Låg** = möjligt fel, bör kontrolleras.

## Status sedan 2026-12-11

Inga nya commits har gjorts sedan förra fredagsgranskningen 2026-12-11 (varken på `origin/main` eller lokala `main`). Samtliga 10 fynd i `granskning/2026-12-11_antaganden.md` är därför fortfarande öppna, särskilt:
- GitHub-synk/divergens (6 lokala commits från 2026-12-06, inkl. `log8.bin` med GPS-data i publikt repo, väntar på Jakobs val).
- Ogiltigt parameterförslag `MOT_THST_HOVER 0,08` i `ANALYS.md` och `HANDOFF.md`.
- Saknade F1-hylshål i `DroneLeg_v4_PRINT.stl` (printa inte v4 före rättning).
- Flygningen 2026-12-06 skedde efter borgerlig skymning utan dokumenterad grön blinkande lampa.
- Inaktuell checklista ("Kvar före hovringsförsök 2") och ej noterad paus av botteamet i `HANDOFF.md`.

Denna veckas granskning gick därför igenom övriga delar av repot (`docs/`, `core/`, `sim/`, `pi/`, `tools/`, `cad/landningsben/` och `flights/2026-12-06/params.csv`).

## Nya fynd

### 1. Omvänd och felaktig bänktestinstruktion för batterifailsafe (`docs/TATTU_2200_FORSTA_ANVANDNING.md`) (Säkerhet: Hög)
- **Vad står:** Steg 5 (Bänktest, propellrar av): *"Sänk `BATT_LOW_VOLT` tillfälligt över aktuell spänning: failsafe ska trigga (RTL-läge visas). Återställ värdet efteråt."*
- **Var:** `docs/TATTU_2200_FORSTA_ANVANDNING.md`, avsnitt 5.
- **Varför fel:** Tre fel i samma punkt:
  1. "Sänk ... över" är omvänt. För att utlösa lågspänningsfailsafe måste `BATT_LOW_VOLT` **höjas** över aktuell batterispänning, inte sänkas.
  2. På marken (bänktest) byter ArduCopter inte till RTL-läge. I `handle_battery_failsafe()` disarmerar FC:n omedelbart när fordonet står på marken (`should_disarm_on_failsafe()` ger `arming.disarm(BATTERYFAILSAFE)`, `desired_action = NONE` och STATUSTEXT `"Battery Failsafe: Disarming"`). Dessutom kräver RTL GPS-fix.
  3. Med `FENCE_ENABLE=1` (satt på FC:n 2026-11-16) nekas arming inomhus utan GPS-fix, så steget kan inte köras inomhus som beskrivet.
- **Källa:** ArduPilot `ArduCopter/events.cpp` (`handle_battery_failsafe`, kontrollerat 2026-12-18) samt `docs/FC_PARAMETERANDRINGAR.md`.
- **Föreslagen rättelse:** Ändra till "Höj `BATT_LOW_VOLT` tillfälligt över aktuell spänning", ange att förväntat utfall på marken är omedelbar disarm och STATUSTEXT `"Battery Failsafe: Disarming"` (inte RTL), och notera att arming med `FENCE_ENABLE=1` kräver GPS-fix.

### 2. Motstridiga batteri- och motorparametrar mellan dokumentation, SITL och faktisk FC (Säkerhet: Hög)
- **Vad står:** `docs/TATTU_2200_FORSTA_ANVANDNING.md`, `docs/STATUS.md` och `sim/params/so1v6_tattu2200.parm` anger `BATT_CRT_VOLT=20.4`, `BATT_LOW_MAH=550`, `BATT_CRT_MAH=330`, `BATT_ARM_VOLT=22.8` (förslag) och `MOT_BAT_VOLT_MIN/MAX=19.8/25.2`.
- **Vad som faktiskt ligger på FC:n:** Enligt `flights/2026-12-06/params.csv` (och delvis `docs/FC_PARAMETERANDRINGAR.md`): `BATT_CRT_VOLT=19.8`, `BATT_LOW_MAH=0`, `BATT_CRT_MAH=0`, `BATT_ARM_VOLT=21.6`, `MOT_BAT_VOLT_MIN=0`, `MOT_BAT_VOLT_MAX=0`.
- **Varför fel:** Dokumenten motsäger varandra om vilka skyddströsklar som faktiskt är aktiva på drönaren. Att `BATT_LOW_MAH`/`BATT_CRT_MAH` står på `0` på FC:n är i sig rimligt så länge strömgivaren (`BATT_AMP_PERVLT`) är okalibrerad och läser 10 till 20 gånger för lågt, men `docs/STATUS.md` och checklistan ger intrycket att 25 %-reserven i mAh är aktiv på farkosten. Att `MOT_BAT_VOLT_MIN/MAX` är `0` betyder att motorspänningskompensationen är avstängd på FC:n (redan föreslaget att aktivera i `ANALYS.md`).
- **Källa:** `flights/2026-12-06/params.csv`, `docs/FC_PARAMETERANDRINGAR.md`, `docs/TATTU_2200_FORSTA_ANVANDNING.md`, `docs/STATUS.md`, `sim/params/so1v6_tattu2200.parm`.
- **Föreslagen rättelse:** Synkronisera dokumentationen så att skillnaden mellan SITL och verklig FC framgår tydligt, och markera att mAh-failsafe är avstängd (`0`) tills `BATT_AMP_PERVLT` kalibrerats efter en lugn hovring.

### 3. Landningsben v4: printorienteringen i `DroneLeg_v4_PRINT.stl` motsäger hållfasthetsantagandet i `SKISS_v4.md` (Säkerhet: Hög)
- **Vad står:** `cad/landningsben/skiss-v4/SKISS_v4.md` (och `plot_skiss_v4.py`) anger som viktigaste printregel: *"TPU är svagast ACROSS lager (z: 11,2 MPa, 31 %). Därför printas ben + stag LIGGANDE på sidan (sidoplanet = byggplattan): all last går längs lagren."*
- **Var:** `cad/landningsben/make_leg_v4.py` rad 299 till 303 och `cad/landningsben/PARAMS_v4.txt` (avsnitt PRINT).
- **Varför fel:** `make_leg_v4.py` roterar modellen 180° kring X (blockets armsida mot byggplattan, samma som v3) och `PARAMS_v4.txt` föreskriver stående print med support under pinnen. I den orienteringen går drag- och böjlasten i benet och den sneda pinnen (33° mot horisontalen) över lagren (Z-riktningen), alltså i den svaga riktning som skissen uttryckligen ville undvika.
- **Källa:** `cad/landningsben/skiss-v4/SKISS_v4.md`, `cad/landningsben/make_leg_v4.py`, `cad/landningsben/PARAMS_v4.txt`.
- **Föreslagen rättelse:** Ta beslut om printorientering samtidigt som F1-hylshålen (fynd 3 från 2026-12-11) rättas, innan v4 printas. Välj antingen liggande print (starkare längs ben och pinne, utan pinnsupport) eller stående print med dokumenterad marginal i Z-riktningen.

### 4. Batterikalkyl i `core/battery.py` och SITL-ram i `sim/frames/so1v6.json` bygger på okalibrerade antaganden (Säkerhet: Medel)
- **Vad står:** `core/battery.py` (används av ruttplaneraren `app/` och `sim/missions/inspect_line.py`) använder `HOVER_CURRENT_A = 10.0`, `CRUISE_CURRENT_A = 12.0` och `CLIMB_CURRENT_A = 15.0`. `sim/frames/so1v6.json` har `"hoverThrOut": 0.22` och `"refCurrent": 10.0`.
- **Var:** `core/battery.py` rad 15 till 17, `sim/frames/so1v6.json` rad 23 och 45.
- **Varför fel:** Logg 8 från 2026-12-06 (`flights/2026-12-06/ANALYS.md`) visar verklig hovergas runt `0,075` (nästan 3 gånger lägre än SITL:s `0,22`) och enligt grov ESC-telemetri ca 14 till 25 A redan på armad tomgång samt ca 47 A i medel under den korta, stökiga flygningen. Om `core/battery.py` används för planering av riktiga flygningar utan kalibrering mot en lugn hovring riskerar kalkylen att kraftigt överskatta flygtiden.
- **Källa:** `core/battery.py`, `sim/frames/so1v6.json`, `flights/2026-12-06/ANALYS.md`.
- **Föreslagen rättelse:** Markera tydligt i `core/battery.py` och `docs/STATUS.md` att 10/12/15 A är preliminära SITL-värden och ska uppdateras mot H6 Pro-uppmätt förbrukning efter en lugn 2 till 3 minuters hovring.

### 5. `pi/drone_cam.py`: kurs rakt norrut (`hdg == 0`) behandlas som okänd kurs (Säkerhet: Medel)
- **Vad står:** `hdg = int(getattr(gpi, "hdg", 65535) or 65535)` i `kurs_from_messages()`.
- **Var:** `pi/drone_cam.py` rad 182.
- **Varför fel:** I Python ger `0 or 65535` värdet `65535` (MAVLink-värde för okänd kurs). När `GLOBAL_POSITION_INT.hdg` är `0` (0,00°, rakt norrut) kastas värdet bort och funktionen faller tillbaka på `VFR_HUD.heading` eller `ATTITUDE.yaw` (eller returnerar `None` om dessa saknas).
- **Källa:** `pi/drone_cam.py` rad 175 till 191, MAVLink-specifikation för `GLOBAL_POSITION_INT.hdg` (0 till 35999 cdeg, 65535 = okänd).
- **Föreslagen rättelse:** Byt till explicit `None`-kontroll: `raw_hdg = getattr(gpi, "hdg", None)` följt av `if raw_hdg is not None and int(raw_hdg) != 65535:`.

### 6. GPIO17-kollision i `pi/drone_cam_thermal.py` och motstridig dokumentation i `pi/` (Säkerhet: Medel)
- **Vad står:** `pi/bin/status_led.py` anger att den är ensam ägare av GPIO17 (via `status-led.service`). `pi/drone_cam.py` har `STATUS_GPIO = 17` kvar som oanvänd konstant men öppnar bara `CAMERA_GPIO = 27`. Däremot öppnar `pi/drone_cam_thermal.py` (rad 177) fortfarande `LED(STATUS_GPIO)`. Samtidigt säger tabellen i `pi/README.md` att `drone_cam.py` styr GPIO17, det finns två identiska systemd-filer (`pi/drone-cam.service` och `pi/systemd/drone-cam.service`), och `docs/FC_PARAMETERANDRINGAR.md` anger `Restart=no` trots att båda service-filerna har `Restart=on-failure`.
- **Var:** `pi/drone_cam_thermal.py` rad 177, `pi/drone_cam.py` rad 30, `pi/README.md`, `pi/drone-cam.service`, `pi/systemd/drone-cam.service`, `docs/FC_PARAMETERANDRINGAR.md`.
- **Varför fel:** Körs `drone_cam_thermal.py` medan `status-led.service` körs blir det GPIO17-kollision (`GPIOPinInUse`). Dubblettfiler för systemd-enheten riskerar att ändringar bara hamnar i ena filen.
- **Källa:** Filerna ovan i `pi/` och `docs/FC_PARAMETERANDRINGAR.md`.
- **Föreslagen rättelse:** Ta bort den oanvända konstanten `STATUS_GPIO` i `drone_cam.py`, uppdatera `pi/README.md`, avlägsna en av dubblettfilerna för `drone-cam.service` och märk `drone_cam_thermal.py` som arkiv eller ta bort dess GPIO17-styrning.

### 7. Inaktuell status i `docs/STATUS.md` (Säkerhet: Låg)
- **Vad står:** *"Paketet väntas 2026-11-16; batterihållare v11 är provpassning."* och *"Ingen riktig flygning är körd ännu."*
- **Var:** `docs/STATUS.md`, avsnitten Hårdvara och Efterbehandling och AI.
- **Varför fel:** Tattu 2200-paketet är levererat, batterihållare v11 är bekräftat monterad (2026-12-04) och första flygningen skedde 2026-12-06.
- **Föreslagen rättelse:** Uppdatera `docs/STATUS.md` så att den stämmer med `HANDOFF.md` och `faltlogg.md`.

## Kontrollerat utan anmärkning
- **`ARMING_SKIPCHK = 1` i `flights/2026-12-06/params.csv`:** Kontrollerat mot ArduPilots källkod (`libraries/AP_Arming/AP_Arming.h` och `.cpp`). Bit 0 (`1`) är oanvänd i `ARMING_SKIPCHK` (`BARO` börjar på bit 1 = `2`), så inga pre-arm-kontroller hoppas över.
- **`FS_OPTIONS = 16`:** Motsvarar ArduCopters standardvärde (`GCS_CONTINUE_IF_PILOT_CONTROL`, bit 4).
- **`tools/fc_halsokoll.py`, `tools/fc_kurs.py` och `pi/bin/batt_log.py`:** Läs-bara skript, inga skrivande FC-kommandon. `tools/fc_magcal.py` har tydlig varning om att `MAV_CMD_DO_START_MAG_CAL` är skrivande (utan autosave) och kräver Jakobs godkännande.
