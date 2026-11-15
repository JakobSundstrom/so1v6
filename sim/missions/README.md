# Simulerade inspektionsuppdrag

Här ligger färdplaner som bara körs mot ArduCopter SITL. De pratar
aldrig med den riktiga Pi:n eller flygkontrollern.

## `inspect_line.py` – ledningsinspektion

Receptet är `survey line A→B h=30`: flyg parallellt med en ledning på
25 m sidoavstånd och 30 m höjd, ta kort vid varje stolpe och ungefär
var 20 m däremellan, vänd hem med RTL.

```bash
# Visa plan och batterikalkyl, flyg inte
python3 sim/missions/inspect_line.py --dry-run

# Flyg (simulatorn måste redan köra). Väntar 20 s efter uppladdning
# så att QGroundControl hinner visa spåret på kartan.
python3 sim/missions/inspect_line.py
```

Logg: `logs/sim/inspect_line.csv` och `logs/sim/inspect_line.summary.txt`.

### Geometri

Standardlinjen `line_demo.json` är fiktiv, nordost om SITL-hemmet i
Skellefteå:

- Fem stolpar, 12 m höga, 60 m mellanrum (240 m ledning).
- Första stolpen 50 m från hemmet, kurs 45° (nordost).
- Inspektionsspåret ligger 25 m till **höger** om ledningen (sett i
  ledningens riktning). Drönaren flyger alltså aldrig över linjen.
- Kameran sitter fast 30° åt **vänster**. Farkosten krävar till
  kurs 345° så att kamerans axel pekar vinkelrätt mot ledningen
  (bäring 315°): `345° + (−30°) = 315°`. Vid varje stolpe pekar
  kameran därmed mot stolpen, inte snett framåt längs linjen.

Öppen kategori i Sverige: VLOS och max 120 m. Färdplanen ligger på
30 m AGL. I SITL sätts en cirkel-geofence på 400 m runt hemmet med
maxhöjd 120 m (`FENCE_ENABLE=1`, `FENCE_TYPE=3`). Det rör bara
simulatorn.

### Batteri

Före start räknas en all-or-nothing-kalkyl: uppdraget flygs bara om

```
kvar − beräknad kostnad − 25 % reserv  ≥  0
```

Kostnaden bygger på hovringsströmmen från ramfilen (10 A) och 12 A
i 5 m/s-cruise, plus stigning och RTL hem från sista punkten.
Standardkalkylen för `line_demo` är ungefär 540 mAh (~2,7 min),
långt under 1650 mAh användbart (2200 − 550).

### Färdplan i QGroundControl

Uppdraget laddas upp som AUTO-mission (TAKEOFF, DO_CHANGE_SPEED 5 m/s,
CONDITION_YAW, waypoints med 3 s hovring vid stolpar, DO_DIGICAM_CONTROL
vid varje foto, RTL). Index 0 är hem och ignoreras av ArduPilot, så
första riktiga kommandot är start. Efter uppladdning väntar skriptet
20 s medvetet så att QGC hinner hämta punkterna.

Foton i SITL är simulerade: de loggas när farkosten är framme vid
punkten (inom 4 m, rätt höjd). DIGICAM-kommandot skickas ändå så att
en kamera-händelse kan synas i QGC om den stöds.

### Flaggor

- `--dry-run` – bara plan och kalkyl
- `--line SÖKVÄG.json` – annan stolplinje
- `--wait-qgc N` – andra väntetiden efter uppladdning
- `--no-reset-battery` – behåll aktuellt SoC
- `--conn`, `--csv` – som i smoke testet

## Första körningen (2026-11-15)

Copter 4.7.2, SO1V6-ram, Tattu 2200, speedup 1 (så det gick att följa i
QGroundControl). Batteriet nollställdes till 100 % före start.

- Flygtid armad→landad: 227 s (3,78 min). Total tid inkl. 20 s QGC-väntan: 250 s.
- Sträcka (GPS): 589 m (planen 56 + 240 + 291 = 587 m).
- Foton: 13/13. Nos 345°, kameraaxel 315° på alla kort.
- Avstånd till ledningen vid foto: 23,3–25,0 m, alltid på offset-sidan.
  Första kortet togs strax före exakt hoverpunkt vid stolpe 1 (23,3 m);
  övriga låg på 25,0 m. Aldrig över linjen.
- Höjd under inspektionen (första till sista fotot): 29,9–30,0 m.
- Batteri: kalkyl 539 mAh, verklig förbrukning 594 mAh (100 % → 73 %).
  Avvikelsen är ca 10 %, fortfarande långt över 25 % reserv.
- Ingen oväntad failsafe. RTL var sista punkten i färdplanen (läget
  stannade i AUTO). SITL-geofence 400 m / 120 m lämnades påslagen.

