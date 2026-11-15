# Simulator (SITL)

ArduCopter körs som program på datorn, med fejkade sensorer och en fysikmodell
av en quad. Kommandon och MAVLink ser likadana ut som mot den riktiga
flygkontrollern, men ingenting kan gå sönder.

**Den här simulatorn pratar aldrig med den riktiga Pi:n eller drönaren.**

## Ett kommando för att starta

Från repots rot, när SITL redan är byggt på den här datorn:

```bash
./sim/start_sim.sh
```

Hempositionen är Skellefteå (lat 64.7507, lon 20.9528, alt 20 m, nos norrut).
Valfria flaggor:

- `--wipe` – rensa SITL-EEPROM och börja med defaults (använd efter byte av ram eller batteriparametrar)
- `--speedup N` – kör simulationen N gånger snabbare
- `--frame so1v6` – SO1V6-ram och Tattu 2200 6S (standard)
- `--frame generic` – ursprunglig generisk + quad, utan Tattu-parametrar
- `--expose-tailscale` – publicera QGroundControl-porten på Tailscale (se nedan).
  Använd bara om serve inte redan kör; rör inte en befintlig serve-regel.

Stoppa med:

```bash
./sim/stop_sim.sh
```

Skriptet stannar i förgrunden tills du trycker Ctrl-C (eller kör
`./sim/stop_sim.sh` i en annan terminal). Vill du köra i bakgrunden:
`nohup ./sim/start_sim.sh --wipe &`.

Smoke testet sköter RC själv: gas i botten vid arming, mittläge under
CIRCLE så att höjden hålls, sedan släpps RC vid RTL.


## Vad som lyssnar var

| Port | Vad |
|---|---|
| TCP `127.0.0.1:5760` | SITL:s primära MAVLink (MAVProxy ansluter hit) |
| TCP `127.0.0.1:5762` | SITL: extra MAVLink, används av smoke testet |
| UDP `127.0.0.1:14550` | MAVProxy skickar hit (lokal GCS lyssnar med `udpin`) |
| TCP `0.0.0.0:5770` | MAVProxy `tcpin`, avsedd för QGroundControl |

## Ram och batteri

Standardmodellen är `sim/frames/so1v6.json`: 855 g, 5-tums X (BetaFlightX),
iFlight XING2 2207 1750KV, HQ Ethix S5 5x4x3 och Tattu R-Line V5 2200 mAh 6S.
Värden, källor och osäkerheter står i `sim/frames/README.md`.

SITL startas med `--model bfx:<sökväg.json relativ till logs/sim/>` (Copter 4.7.2,
se `SIM_Frame.cpp`). Absolut sökväg fungerar inte: SITL stryker inledande `/`. Parametrarna i `sim/params/so1v6_tattu2200.parm` laddas
som tillägg till ArduPilots `copter.parm` (kommaseparerade `--defaults`).
Där finns bland annat:

- `BATT_CAPACITY=2200`, `SIM_BATT_CAP_AH=2.2`, `SIM_BATT_VOLTAGE=25.2`
- Låg nivå 21,0 V / 550 mAh kvar (25 %) → RTL (`BATT_FS_LOW_ACT=2`)
- Kritisk nivå 20,4 V / 330 mAh kvar (15 %) → Land (`BATT_FS_CRT_ACT=1`)
- `MOT_BAT_VOLT_MIN/MAX` för 6S (19,8 / 25,2 V) i stället för 3S i `copter.parm`
- `FRAME_TYPE=12` (BetaFlightX), måste matcha `--model bfx`

Samma `BATT_*` bör sättas på den riktiga flygkontrollern när Tattun används.
Filen rör bara simulatorn; rör inte Pi:n eller den riktiga FC:n.

Varje omstart av SITL börjar med fullt batteri. Smoke test och
`hover_endurance.py` nollställer dessutom SoC i början (ändrar
`SIM_BATT_VOLTAGE` / `SIM_BATT_CAP_AH` så att SITL-modellen återinitieras,
plus `MAV_CMD_BATTERY_RESET` för FC-monitorn). Hoppa över med
`--no-reset-battery`.

Efter att ha bytt ram eller batteriparametrar: starta en gång med `--wipe`
så att inte gamla 3S-värden sitter kvar i SITL-EEPROM under `logs/sim/`.

## Smoke test

Med simulatorn igång:

```bash
python3 sim/smoke_test.py
```

Testet nollställer batteriet till 100 %, väntar på GPS-fix och EKF, sätter
GUIDED, armar, lyfter till 50 m, flyger ungefär ett varv i CIRCLE med 20 m
radie, gör RTL och bekräftar att farkosten är landad och disarmad. Höjd,
läge, batteri, ström och gas skrivs till `logs/sim/smoke_test.csv`.

## Hovringsuthållighet

```bash
python3 sim/hover_endurance.py          # standard: --speedup 5, nollställ batteri
```

Lyfter till 10 m, hovrar tills 25 % reserv eller låg-failsafe (RTL) och
skriver tid, medelgas, ström och spänning till
`logs/sim/hover_endurance.csv`. Återställer `SIM_SPEEDUP` till 1 när testet
är klart, så att QGroundControl inte lämnas i snabbspolning.

## Ledningsinspektion

```bash
python3 sim/missions/inspect_line.py --dry-run
python3 sim/missions/inspect_line.py          # väntar 20 s efter uppladdning så QGC hinner visa spåret
```

Fiktiv ledning med fem stolpar nordost om hemmet, inspektion 25 m vid
sidan på 30 m höjd, 5 m/s, foto vid stolparna och var 20 m, sedan RTL.
Geometri, batterikalkyl och geofence förklaras i `sim/missions/README.md`.
Första körningen (2026-11-15, speedup 1, Copter 4.7.2): 13/13 foton,
flygtid 227 s (3,8 min), 589 m, linjeavstånd vid foto 23,3–25,0 m
(aldrig över linjen; första kortet togs ett par meter före exakt hoverpunkt),
höjd under inspektion 29,9–30,0 m, batteri 100 % → 73 % (594 mAh mot
kalkyl 539 mAh). Ingen oväntad failsafe. Färdplanen visades i QGC efter
"Flight plan received".

## Första valideringen med SO1V6-ramen (2026-11-15)

Körd mot Copter 4.7.2, hem i Skellefteå, Tattu 2200-parametrar, speedup 1
för smoke test och speedup 5 för hovring (återställd till 1 efteråt).

**Smoke test** (`sim/smoke_test.py`): 24,9 s till 50 m, cirkel 50,0–50,3 m
i 18,3 s, RTL+landning 60,4 s, totalt 118 s. Batteri 100 % → 88 %
(takeoff 3, cirkel 2, RTL 7 procentenheter). Mot slutet av stigningen:
gas 20,2 %, 8,51 A, 24,88 V. I cirkeln: gas 22,0 %, 9,38 A, 24,62 V.
`MOT_THST_HOVER` inlärd till 0,224.

**Hovringsuthållighet** (`sim/hover_endurance.py`): medelgas 23,3 %,
medelström 10,02 A, 23,01 V. Låg-failsafe (RTL) efter **9,52 min** på
20,91 V och 26 % kvar — spänningströskeln 21,0 V under last kom strax
före kapacitetströskeln 550 mAh (25 %). Det ligger i överkant av den
tidigare grova skattningen 6–9 min. SITL:s LiPo-kurva och hovringsström
är fortfarande en uppskattning tills de kalibreras mot en riktig Tattu-logg.

## QGroundControl på Macen


För att se drönaren på en karta i QGroundControl:

1. Installera [Tailscale](https://tailscale.com/download) på Macen och logga in
   på samma konto som noden `dronarbotten-box` (IP `<app-tailscale-ip>`).
2. Starta simulatorn med Tailscale-publicering:
   `./sim/start_sim.sh --expose-tailscale`
3. I QGroundControl: **Application Settings → Comm Links → Add**, typ **TCP**,
   värd `<app-tailscale-ip>`, port `5770`. Anslut.

### Vad som är testat, och vad som inte är det

Den här datorn kör Tailscale i *userspace*-läge (ingen TUN-enhet). Då når
inbyggda TCP-anslutningar till `<app-tailscale-ip>` normalt **inte** en lokal
lyssnare automatiskt. Därför används `tailscale serve --tcp 5770` som
videresändning (flaggan `--expose-tailscale`).

Lokalt har vi testat att:

- SITL och MAVProxy lyssnar på portarna ovan.
- En anslutning via `tailscale nc <app-tailscale-ip> 5770` når MAVProxy när serve
  är igång (se testanteckning vid första körningen).

Anslutning från Macen går via `tailscale serve --tcp 5770` på den här datorn
och en reläprocess på Macen som återansluter automatiskt. Direkt TCP till
`<app-tailscale-ip>:5770` utan `tailscale serve` ska du inte räkna med i
userspace-läge. Rör inte en redan igångvarande serve-regel när du startar
om bara SITL/MAVProxy.

Reläet som körs på Macen ligger i `sim/qgc_relay/sim_relay.py` (README i samma mapp). Det ansluter till `<app-tailscale-ip>:5770` och skickar vidare till QGC på UDP `127.0.0.1:14550`, och återansluter om TCP-länken ramlar.

Efter omstart av den här datorn måste userspace-tailscaled startas igen
(det finns ingen systemd här):

```bash
/home/box/tailscale/tailscaled --tun=userspace-networking   --state=/home/box/tailscale/tailscaled.state   --socket=/home/box/tailscale/tailscaled.sock   --statedir=/home/box/tailscale &
```

## Bygga SITL igen (bara om binären saknas)

Källkoden ligger utanför det här repot, i `/workspace/ardupilot`, taggen
`Copter-4.7.2` (stabil ArduCopter 4.7.2). Första bygget tar typ 15–30 minuter.

```bash
cd /workspace/ardupilot
git checkout Copter-4.7.2
git submodule update --init --recursive
./waf configure --board sitl
./waf copter
```

Python-beroenden (räcker med användarinstallation):

```bash
pip3 install --user pymavlink MAVProxy empy==3.3.4 pexpect
```

## Begränsningar

- Fysiken är en uppskattad SO1V6-ram (vikt, 5-tumsprop, 6S, Tattu 2200),
  inte en kalibrering mot en riktig flygning. Hovringsström, luftmotstånd
  och packresistans har störst osäkerhet. Kalibrera mot Tattu-logg när den
  finns.
- Batterikurvan är SITL:s generiska LiPo-tabell (vilospänning per cell),
  inte en mätning av just den här Tattu-packens spänningskurva.
- Kameran och Pi-hårdvaran simuleras inte (deras lilla tomgångsström är
  bara inbakad grovt i hovringsströmmen).
- Flygkontrollerns riktiga parameterfil är inte inläst än; SITL körs med
  `copter.parm` plus `so1v6_tattu2200.parm` (och CIRCLE-radie 20 m i
  smoke testet).
- `stop_sim.sh` rör inte `tailscale serve`. Lämna serve igång så länge
  QGroundControl på Macen ska kunna återansluta till port 5770.
