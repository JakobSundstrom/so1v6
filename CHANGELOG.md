# Ändringslogg

## 2026-11-15 (inspektion)
- Nytt simulerat ledningsuppdrag: `sim/missions/inspect_line.py` med
  `line_demo.json` (fem fiktiva stolpar, 240 m, nordost om Skellefteå-hemmet).
  AUTO-färdplan 25 m vid sidan, 30 m höjd, 5 m/s, yaw så att kameran (30° åt
  sidan) pekar mot linjen, foto vid stolpar (3 s hovring) och var 20 m,
  RTL hem. `--dry-run` visar plan och all-or-nothing-batterikalkyl
  (kvar − kostnad − 25 % reserv). Cirkel-geofence 400 m / 120 m sätts bara
  i SITL. Efter uppladdning väntar skriptet 20 s så QGC hinner visa spåret.
- Första körningen, speedup 1: 13/13 foton, 227 s (3,8 min), 589 m,
  linjeavstånd 23,3–25,0 m (aldrig över linjen), höjd 29,9–30,0 m under
  inspektionen, batteri 100 % → 73 % (594 mAh mot kalkyl 539 mAh). Ingen
  oväntad failsafe.


## 2026-11-15
- SITL använder nu en SO1V6-ram (`sim/frames/so1v6.json`) i stället för den
  generiska quaden: 0,855 kg, 5-tums BetaFlightX, Tattu R-Line V5 2200 mAh 6S.
  Värden och källor finns i `sim/frames/README.md`. Startas med
  `--model bfx:<json>` (Copter 4.7.2). `./sim/start_sim.sh --frame generic`
  finns kvar som fallback.
- Nya batteriparametrar i `sim/params/so1v6_tattu2200.parm`: kapacitet 2200 mAh,
  full spänning 25,2 V, RTL vid 25 % kvar (550 mAh / 21,0 V) och landning vid
  15 % (330 mAh / 20,4 V). Samma `BATT_*` är tänkta för den riktiga FC:n men
  sätts inte där från den här ändringen. `MOT_BAT_VOLT_*` är uppdaterade till 6S.
- Smoke testet nollställer batteriet till 100 % som standard
  (`--no-reset-battery` för att hoppa över) och loggar ström och gas.
- Nytt skript `sim/hover_endurance.py`: hovrar på 10 m (standard speedup 5)
  tills 25 % reserv eller låg-failsafe, och återställer därefter SIM_SPEEDUP till 1.
- `stop_sim.sh` lämnar `tailscale serve` orörd så att QGroundControl på Macen
  kan återansluta till port 5770 efter en omstart av SITL. `start_sim.sh`
  har `--background` och startar SITL med `setsid`, och skickar en sökväg
  till ramfilen som är relativ till `logs/sim/` (SITL stryker inledande `/`).
- Första valideringen (Copter 4.7.2, 2026-11-15):
  - Smoke test: 24,9 s till 50 m, cirkel på 50,0–50,3 m, RTL+landning 60,4 s,
    totalt 118 s. Batteri 100 % → 88 %. Gas i cirkeln 22,0 %, ström 9,38 A,
    24,62 V. MOT_THST_HOVER inlärd 0,224.
  - Hovring på 10 m: medelgas 23,3 %, medelström 10,02 A, 23,01 V.
    Låg-failsafe (RTL) efter 9,52 min (571 s) på 20,91 V / 26 % kvar
    (spänningströskeln 21,0 V under last kom strax före 550 mAh-tröskeln).
    Det är i överkant av den tidigare grova 6–9 min-skattningen; siffrorna
    ska kalibreras mot en riktig Tattu-flygning.


## 2026-11-14
- Lagt till `sim/`: huvudlös ArduCopter SITL med hem i Skellefteå, MAVProxy
  (UDP 14550 och TCP 5770), start-/stoppskript och ett smoke test som lyfter
  till 50 m, flyger en cirkel med 20 m radie och gör RTL. Första körningen
  (Copter 4.7.2): 25 s till 50 m, cirkel på 50,1–50,2 m höjd, RTL+landning
  61 s, total 110 s, batteri 100 % → 76 % enligt SITL. QGroundControl via
  Tailscale är dokumenterat men inte testat från Macen.
- Repot skapat med grundstruktur.
