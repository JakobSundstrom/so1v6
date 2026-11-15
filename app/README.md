# SO1V6 ruttplanerare (v1)

Webbapp för att rita en rutt, kontrollera preflight och antingen
**simulera i SITL** eller **exportera** en QGroundControl-plan.
Version 1 skickar aldrig något till en riktig farkost.

## För Jakob: så här använder du den

1. Öppna [http://<app-tailscale-ip>:8080](http://<app-tailscale-ip>:8080) i webbläsaren
   på Macen (samma Tailscale-nät som boxen). Alternativt
   `http://dronarbotten-box.taila3e945.ts.net:8080`.
2. Välj **Ledning** och klicka ut stolpar på kartan (eller **Fria punkter**
   för vanliga vägpunkter). Justera höjd, sidled, fart och kamera i panelen.
3. Titta på preflight: batteri (kvar − kostnad − RTL − 25 % reserv), max
   120 m höjd och avstånd från hemmet (geofence, standard 400 m). Om något
   faller blir spåret rött och Simulera/Exportera spärras.
4. **Simulera** flyger rutten i SITL (syns också i QGroundControl som redan
   är kopplad). **Avbryt/RTL** avbryter. **Exportera** laddar ner en
   `.plan` och en `.waypoints` och sparar kopior i `missions/`. Inför en
   riktig flygning: öppna `.plan` i QGC, håll VLOS, max 120 m, kolla
   Dronechart.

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
- Simulera ansluter bara till `tcp:127.0.0.1:5762` och rör inte
  MAVProxy-portarna 5770/14550 som QGC använder.

## Tester

```bash
python3 app/tests/test_planner_v1.py          # mot 127.0.0.1:8080
python3 app/tests/test_planner_v1.py http://127.0.0.1:8080
```

Testet bygger en kort ledning via API, validerar en exporterad `.plan`
(`fileType=Plan`, `version=1`, mission items + geofence), läser telemetri
och flyger rutten i SITL tills landning.
