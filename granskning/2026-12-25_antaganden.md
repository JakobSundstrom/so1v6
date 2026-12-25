# Granskning av antaganden 2026-12-25

Veckovis fredagsgranskning av SO1V6. Underlag: lokala repot /workspace/so1v6 (9 nya lokala commits sedan 2026-12-18: c43e9ac till 1956f92), genomgång av HANDOFF.md, docs/FC_PARAMETERANDRINGAR.md, de tre parameterkopiorna från 2026-12-20, sim/params/so1v6_fc_2026-12-20.parm, sim/frames/so1v6.json och samtliga filer i sim/imac_flightgear/, kontrollerat mot ArduPilots källkod (tag Copter-4.7.2). Inga FC-parametrar skrevs, inga kommandon skickades till FC:n och Pi:ns nätverk rördes inte. Inga andra filer rättades i denna körning; allt nedan är förslag.

Säkerhet: **Hög** = kontrollerat mot källa eller kod. **Medel** = starkt stöd men något är inte verifierat. **Låg** = möjligt fel, bör kontrolleras.

## Status sedan 2026-12-18

Sedan förra granskningen har 9 nya commits gjorts på lokala `main` (2026-12-20 till 2026-12-23): fem parameterändringar på riktiga FC:n med säkerhetskopior före och efter, installation av lokal 3D-simulator på iMacen (ArduCopter 4.7.2 SITL, FlightGear 2024.1.8 och joystickbrygga för Radiomaster Pocket) samt ett simulerat 1 m batteritest i SITL.

Status på tidigare öppna fynd (från `2026-12-11_antaganden.md` och `2026-12-18_antaganden.md`):
- **Delvis åtgärdat:** `MOT_THST_HOVER` skrevs 2026-12-20 till `0,125` (giltigt minimum i ArduPilot) i stället för det ogiltiga `0,08`. Det ogiltiga förslaget `0,08` står dock fortfarande kvar i `flights/2026-12-06/ANALYS.md` och i avsnittet "Status 2026-12-06" i `HANDOFF.md`. Tre nya parameterkopior togs 2026-12-20, men punkten i `HANDOFF.md` ("senaste backupen är från 17/11") är inte uppdaterad.
- **Fortfarande öppet:** GitHub-divergensen på lokala `main` (nu ytterligare 9 opushade commits utöver 2026-12-06 med `log8.bin`), CAD-felen i landningsben v4 (saknade F1-hylshål samt stående printorientering i `make_leg_v4.py`/`PARAMS_v4.txt` mot liggande i `SKISS_v4.md`), skymningsnoteringen från 2026-12-06, inaktuell checklista och ej noterad paus av botteamet i `HANDOFF.md`, samt samtliga 7 fynd från 2026-12-18 (`docs/TATTU_2200_FORSTA_ANVANDNING.md`, motstridiga batteri-/motorparametrar inkl. `MOT_BAT_VOLT_MIN/MAX = 0`, okalibrerad batterikalkyl i `core/battery.py` och `sim/frames/so1v6.json`, `pi/drone_cam.py` `hdg == 0`, GPIO17-kollision i `pi/drone_cam_thermal.py` och inaktuell `docs/STATUS.md`).

## Nya fynd

### 1. `docs/FC_PARAMETERANDRINGAR.md` saknar alla fem FC-parameterändringar från 2026-12-20 (Säkerhet: Hög)
- **Vad står:** Ändringsloggen `docs/FC_PARAMETERANDRINGAR.md` ("Ändringar på riktiga flygkontrollern") slutar fortfarande den 2026-11-16, där bland annat `RC8_OPTION 0 -> 4 (RTL)` anges som gällande.
- **Var:** `docs/FC_PARAMETERANDRINGAR.md` (ej uppdaterad i commit `c43e9ac` eller `fd697d5`).
- **Varför det kan vara fel:** Den 2026-12-20 ändrades fem parametrar på den riktiga flygkontrollen: `MOT_THST_HOVER` (0,35 -> 0,125), `PILOT_SPD_UP` (2,5 -> 0,5), `ATC_INPUT_TC` (0,10 -> 0,05), `THR_DZ` (100 -> 60) och `RC8_OPTION` (4 RTL -> 18 Land). Den som läser ändringsloggen riskerar att tro att SD-knappen fortfarande ger RTL och saknar spårbarhet för de övriga ändringarna.
- **Källa:** Diff mellan `fc/param_backups/2026-12-20_fore_andring/params.csv`, `2026-12-20_efter_andring/params.csv` och `2026-12-20_efter_landningsknapp/params.csv`, samt `HANDOFF.md`.
- **Föreslagen rättelse:** Lägg in de två ändringstillfällena från 2026-12-20 i `docs/FC_PARAMETERANDRINGAR.md` med före-/eftervärden och hänvisning till säkerhetskopiorna.

### 2. Det simulerade batteritestet 2026-12-22 ("9 min 39 s" / "snitt 10,0 A") är cirkulärt och speglar antagandet i `so1v6.json` (Säkerhet: Hög)
- **Vad står:** `HANDOFF.md` (Status 2026-12-22) redovisar 9 min 39 s hovring till batterifailsafe (RTL), 9 min 48 s till markkontakt, 25 % / 1636 mAh och snittström ca 10,0 A, med förbehållet att *"Vikt (0,855 kg) och `hoverThrOut` (0,22) är fortfarande uppskattade i simulatorn."*
- **Var:** `HANDOFF.md`, avsnitt "Status 2026-12-22 (batteritest i simulatorn avläst)".
- **Varför det kan vara fel:** I ArduPilot SITL (`libraries/SITL/SIM_Frame.cpp`, rad 613 till 616) beräknas simulatorns hovringseffekt direkt som `hover_power = model.refCurrent * model.refVoltage`. I `sim/frames/so1v6.json` är `refCurrent` hårdkodat till `10.0` A (tillsammans med antagen `refBatRes = 0.024` ohm och `battCapacityAh = 2.2` Ah). Att SITL-testet gav ca 10,0 A och 9 min 39 s är därför i huvudsak det inmatade antagandet tillbaka, inte en fysikalisk prognos för den riktiga drönaren. Verklig hovringsström på SO1V6 är fortfarande ouppmätt (och logg 8 från 2026-12-06 visade en helt annan hovringsgas, ca 0,075 mot SITL:s 0,22).
- **Källa:** ArduPilot `Copter-4.7.2` `libraries/SITL/SIM_Frame.cpp`, `sim/frames/so1v6.json`, `HANDOFF.md`, `flights/2026-12-06/ANALYS.md`.
- **Föreslagen rättelse:** Förtydliga i `HANDOFF.md` att testet verifierar ArduCopters failsafe-logik (RTL vid `BATT_LOW_VOLT = 21 V` efter 10 s), men att tiden 9 min 39 s styrs direkt av den okalibrerade gissningen `refCurrent = 10,0 A` i `so1v6.json` och inte får användas för verklig flygplanering före uppmätt hovring med H6 Pro.

### 3. `sim/imac_flightgear/README.md` motsäger `start_so1v6_sim.sh`, `so1v6_sitl_override.parm` och `HANDOFF.md` (Säkerhet: Hög)
- **Vad står:** Under "Begränsningar (viktigt)" står att SITL visar ca `27,4 V` i stället för `25,2 V` på grund av `BATT_VOLT_MULT=11`, att det inte blockerar armering men påverkar batterilarmens tidpunkt. Filen nämner inte `so1v6_sitl_override.parm` alls och anger fortfarande att Radiomaster Pocket inte var inkopplad vid installationen.
- **Var:** `sim/imac_flightgear/README.md` (avsnitten "Vad som är installerat", "Radiomaster Pocket (USB Joystick)" och "Begränsningar (viktigt)").
- **Varför det kan vara fel:** I commit `ca0e1a1` och `83eeebe` lades `so1v6_sitl_override.parm` till och laddas sist av `start_so1v6_sim.sh`. Den sätter `BATT_VOLT_MULT 10.1`, `BATT_AMP_PERVLT 17.0`, `BATT_AMP_OFFSET 0`, `LOG_BACKEND_TYPE 1` samt återställer hårdvaruspecifika sensor-ID:n och `RELAY2_PIN -1` (som faktiskt blockerade armering i SITL innan åtgärden). Spänningen i SITL är alltså rättad till ca 24,4 till 25,2 V. Dessutom läser `start_so1v6_sim.sh` filen från `~/so1v6-sim/params/so1v6_sitl_override.parm`, medan den i repot ligger i `sim/imac_flightgear/` utan att `README.md` dokumenterar kopieringsplatsen.
- **Källa:** `sim/imac_flightgear/README.md`, `sim/imac_flightgear/so1v6_sitl_override.parm`, `sim/imac_flightgear/start_so1v6_sim.sh`, `HANDOFF.md`.
- **Föreslagen rättelse:** Uppdatera `sim/imac_flightgear/README.md` så att den beskriver `so1v6_sitl_override.parm` (och dess plats i `~/so1v6-sim/params/`), den rättade batteritelemetrin, fil-loggningen (`LOG_BACKEND_TYPE=1`) och att Radiomaster Pocket nu är testad mot bryggan.

### 4. `rc_joystick.py` beräknar "batteritid kvar" till 0 % (2200 mAh) i stället för till batterifailsafe (Säkerhet: Hög)
- **Vad står:** `left_mah = max(0.0, batt_cap_mah - batt_used_mah)` med hårdkodad `batt_cap_mah = 2200.0`, vilket skrivs ut som `"ca X min YY s kvar (uppskattat, Z A)"`.
- **Var:** `sim/imac_flightgear/rc_joystick.py` rad 150 och rad 205 till 209.
- **Varför det kan vara fel:** Uträkningen anger tid kvar tills batteriet är helt tomt (0 % / 2200 mAh). I batteritestet 2026-12-22 löste lågspänningsfailsafe (`BATT_LOW_VOLT = 21,0 V`, RTL) ut redan vid 1610 mAh förbrukat (25 % kvar). Strax innan RTL tar över visar statusraden i `rc_joystick.py` alltså över 3 minuter kvar. Det ger fel förväntning på när failsafe slår till och stämmer inte med säker LiPo-användning (20 till 25 % reserv).
- **Källa:** `sim/imac_flightgear/rc_joystick.py` rad 150 och 205 till 211, samt `HANDOFF.md` (Status 2026-12-22).
- **Föreslagen rättelse:** Beräkna återstående flygtid mot användbar kapacitet (t.ex. 75 till 80 % av 2200 mAh) eller märk utskriften tydligt som "tid till 0 % (failsafe löser ut tidigare vid 21,0 V)".

### 5. `ATC_INPUT_TC = 0,05` ("Very Crisp") är aggressivt innan 4,5 Hz roll-svängningen är utredd (Säkerhet: Medel)
- **Vad står:** På riktiga FC:n sänktes `ATC_INPUT_TC` den 2026-12-20 från `0,10` till `0,05` för snabbare spaksvar. Ingen flygning är gjord efter ändringen.
- **Var:** `fc/param_backups/2026-12-20_efter_andring/params.csv`, `2026-12-20_efter_landningsknapp/params.csv` och `HANDOFF.md`.
- **Varför det kan vara fel:** Värdet `0,05` är giltigt i ArduCopter 4.7 (`Range: 0 1`, märkt `0.05:Very Crisp` i `AC_AttitudeControl.cpp`), men det är ett vasst värde för vältrimmade farkoster. SO1V6 hade en olöst 4,5 Hz roll-rate-svängning vid låg gas den 2026-12-06 (`flights/2026-12-06/ANALYS.md`) och har dessutom verklig hovringsgas kring `0,075` mot lägsta tillåtna `MOT_THST_HOVER = 0,125`. Skarpare spakfiltrering ökar risken för överstyrning och förstärkta svängningar vid en första låg hovring på 0,5 m.
- **Källa:** ArduPilot `Copter-4.7.2` `libraries/AC_AttitudeControl/AC_AttitudeControl.cpp` rad 134, `flights/2026-12-06/ANALYS.md`, `HANDOFF.md`.
- **Föreslagen rättelse:** Notera `ATC_INPUT_TC = 0,05` som riskpunkt före nästa hovring och överväg (efter Jakobs godkännande) att först bekräfta stabil hovring på standardvärdet `0,10` innan värdet skärps.

### 6. Oklar version på de nya landningsbenen i `HANDOFF.md` (Säkerhet: Medel)
- **Vad står:** Under "Status 2026-12-20" står att *"nya ben är monterade och sitter bra"*. Under "Status 2026-12-06" i samma fil står fortfarande *"Landningsben v4 CAD klar ... Ej printad. v3 sitter kvar på drönaren. Grind 3 hos Rättaren före flygning."*
- **Var:** `HANDOFF.md`, avsnitten "Status 2026-12-20" och "Status 2026-12-06".
- **Varför det kan vara fel:** Det framgår inte vilken version (nyprintad v3, v4 eller annan) som faktiskt sitter på drönaren. Om de monterade benen kommer från nuvarande `cad/landningsben/DroneLeg_v4_PRINT.stl` har de de kända felen från tidigare granskningar (saknade F1-hylshål samt stående printorientering tvärs mot skissens hållfasthetskrav).
- **Källa:** `HANDOFF.md`, `granskning/2026-12-11_antaganden.md`, `granskning/2026-12-18_antaganden.md`.
- **Föreslagen rättelse:** Bekräfta med Jakob vilken benversion och printorientering som sitter monterad och uppdatera `HANDOFF.md` så att de två avsnitten inte motsäger varandra.

### 7. Overifierade spak-/brytarriktningar och detaljfel i iMac-simulatorns konfiguration (Säkerhet: Låg)
- **Vad står:** `HANDOFF.md` anger att spakriktningar (roll, pitch, yaw) och brytarlägen (SB, SC, SD) inte är kontrollerade en och en, och att SA (kanal 5) låg på 1900 med okänt fysiskt brytarläge. I `sim/imac_flightgear/joystick_map.json` är fallback `trim_pwm` för CH3 (Throttle) satt till `1509`. I `start_so1v6_sim.sh` återställer flaggan `--bikf` bara `USE_SKELLEFTEA=0` men inte `HOME_LAT`/`HOME_LON`/`HOME_ALT`.
- **Var:** `sim/imac_flightgear/joystick_map.json` rad 27, `sim/imac_flightgear/start_so1v6_sim.sh` rad 27 till 38, `HANDOFF.md`.
- **Varför det kan vara fel:** Om SA, SD eller någon spakaxel har omvänd riktning i EdgeTX HID jämfört med riktiga drönaren tränar man in fel muskelminne. Om gasaxeln skulle saknas i `rc_joystick.py` ger fallback `1509` halvgas i `STABILIZE` i stället för min-gas (`988`). Och flaggan `--skelleftea --bikf` startar SITL i Skellefteå medan FlightGear öppnar BIKF.
- **Källa:** `sim/imac_flightgear/joystick_map.json`, `sim/imac_flightgear/rc_joystick.py` rad 58 till 60, `sim/imac_flightgear/start_so1v6_sim.sh`.
- **Föreslagen rättelse:** Verifiera alla fyra spakar och SA/SB/SC/SD en i taget med `rc_joystick.py --test` före flygträning, sätt CH3 fallback `trim_pwm` till `988` i `joystick_map.json`, och låt `--bikf` återställa BIKF-koordinaterna i `start_so1v6_sim.sh`.

## Kontrollerat utan anmärkning
- **`RC8_OPTION = 18` (Land):** Kontrollerat mot ArduPilot `Copter-4.7.2` (`libraries/RC_Channel/RC_Channel.h` rad 160 och `ArduCopter/RC_Channel_Copter.cpp` rad 322). Värdet `18` är `AUX_FUNC::LAND` och växlar till `LAND` vid hög signal och tillbaka till SC:s flygläge vid låg signal.
- **`PILOT_SPD_UP = 0.5` och `PILOT_SPD_DN = 0`:** Kontrollerat mot `ArduCopter/Parameters.cpp` (`Copter-4.7.2`, rad 1152 till 1160). Enheten i 4.7 är m/s (intervall 0,5 till 5 m/s), och `PILOT_SPD_DN = 0` använder `PILOT_SPD_UP` (0,5 m/s även nedåt).
- **`MOT_THST_HOVER = 0.125` och `THR_DZ = 60`:** Båda ligger inom giltiga gränser i ArduCopter 4.7.2 (`MOT_THST_HOVER` min 0,125; `THR_DZ` 0 till 300 PWM).
- **Parameterkopiorna 2026-12-20 och SITL-paramfilen:** Diff mellan kopiorna före/efter ändring och efter landningsknapp visar exakt de 4 + 1 dokumenterade ändringarna (utöver `STAT_RUNTIME` och `BARO1_GND_PRESS`). `sim/params/so1v6_fc_2026-12-20.parm` har 0 numeriska avvikelser mot `fc/param_backups/2026-12-20_efter_landningsknapp/params.csv` (1 183 parametrar).
- **Landningsparametrar:** `LAND_SPD_MS = 0.5`, `LAND_ALT_LOW_M = 10`, `LAND_SPD_HIGH_MS = 0` och `WP_SPD_DN = 1.5` stämmer med `HANDOFF.md`.
- **Säkerhetsspärr i `rc_joystick.py`:** Skriptet tillåter bara anslutning till `127.0.0.1` och kan inte av misstag ansluta till riktiga Pi:n eller flygkontrollen.
