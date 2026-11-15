# SO1V6 ruttplanerare (v1)

Webbapp för att rita en rutt, kontrollera preflight och antingen
**simulera i SITL** eller **exportera** en QGroundControl-plan.
Version 1 skickar aldrig något till en riktig farkost.

## För Jakob: så här använder du den

1. Öppna [http://<app-tailscale-ip>:8080](http://<app-tailscale-ip>:8080) i webbläsaren
   på Macen (samma Tailscale-nät som boxen). Alternativt
   `http://dronarbotten-box.taila3e945.ts.net:8080`.
2. Välj **Ledning** och klicka ut stolpar (eller **Fria punkter**).
   Startpunkten (hem) är *inte* låst till Skellefteå: klicka
   **Sätt startpunkt** och placera hus-markören, eller låt appen lägga
   den automatiskt (40 m bakom början av offset-spåret, eller första
   vägpunkten). Geofencen ritas runt det hemmet.
3. Titta på preflight: batteri (kvar − kostnad − RTL hem − 25 % reserv),
   max 120 m och avstånd från *din* startpunkt (standard 400 m). Om något
   faller blir spåret rött, Simulera/Exportera spärras, och en röd lista
   över felen syns högst upp i panelen (en kort rad per kontroll).
4. **Simulera** flyttar först SITL till startpunkten (startar om bara
   arducopter, MAVProxy/QGC på 5770 lämnas), nollställer batteriet och
   flyger. Statusen visas i panelen (flyttar hem, väntar på GPS, armar,
   flyger, RTL, landad). **Avbryt/RTL** avbryter. **Exportera** laddar
   ner `.plan` / `.waypoints` med hem och geofence och sparar kopior i
   `missions/`. Inför en riktig flygning: öppna `.plan` i QGC, håll VLOS,
   max 120 m, kolla Dronechart.

## Start på boxen

```bash
./app/start_app.sh --expose-tailscale
# stoppa bara appen (inte SITL eller serve):
./app/stop_app.sh
```

Servern binder `127.0.0.1:8080`. I userspace-Tailscale måste den publiceras
med `tailscale serve --tcp 8080` **utöver** den befintliga regeln för QGC
på TCP 5770. `start_app.sh --expose-tailscale` lägger till 8080 och rör
inte 5770. `stop_app.sh` lämnar båda serve-reglerna och SITL orörda.

Loggar: `logs/app/planner.log` och `logs/app/planner.stdout.log`.

## Vad v1 gör

- Karta: OpenStreetMap + valfritt Esri World Imagery (ingen nyckel).
  Lantmäteriets ortofoto kräver typiskt API-nyckel och är inte inkopplat.
- Ledning: offset-spår parallellt med stolplinjen, foto vid stolpar
  (hovring) och var N m, yaw så att kameran (standard −30° vänster)
  pekar mot linjen. Samma logik som `sim/missions/inspect_line.py`,
  utbruten till `core/`.
- Batterikalkyl med 10 A hovring / 12 A cruising / 2200 mAh, plus
  korrektionen 594/539 från den första SITL-inspektionen.
- Simulera ansluter bara till `tcp:127.0.0.1:5762`. Om startpunkten inte
  är där SITL redan står startas arducopter om med nytt `--home`
  (speedup 1). MAVProxy-portarna 5770/14550 lämnas så QGC återansluter.
  SIM_OPOS + reboot används inte: den här SITL-processen har `--home`
  på kommandoraden, och en MAVLink-reboot gör `execv` med samma argv.

## Tester

```bash
python3 app/tests/test_planner_v1.py          # mot 127.0.0.1:8080
python3 app/tests/test_planner_v1.py http://127.0.0.1:8080
```

Testet bygger en kort ledning via API, validerar en exporterad `.plan`
(`fileType=Plan`, `version=1`, mission items + geofence), läser telemetri
och flyger rutten i SITL tills landning.
