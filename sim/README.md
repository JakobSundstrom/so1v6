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

- `--wipe` – rensa SITL-EEPROM och börja med fabriksparametrar
- `--speedup N` – kör simulationen N gånger snabbare
- `--expose-tailscale` – publicera QGroundControl-porten på Tailscale (se nedan)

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

## Smoke test

Med simulatorn igång:

```bash
python3 sim/smoke_test.py
```

Testet väntar på GPS-fix och EKF, sätter GUIDED, armar, lyfter till 50 m,
flyger ungefär ett varv i CIRCLE med 20 m radie, gör RTL och bekräftar att
farkosten är landad och disarmad. Höjd, läge och batteri skrivs till
`logs/sim/smoke_test.csv`.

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

**Anslutning från Macen / QGroundControl är inte testad ännu.** Det kräver att
Tailscale-appen körs på Macen mot samma konto, och att någon faktiskt öppnar
QGC där. Direkt TCP till `<app-tailscale-ip>:5770` utan `tailscale serve` ska du
inte räkna med i userspace-läge.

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

- Fysiken är en generisk quad, inte exakt SO1V6:s vikt och motorer.
- Batterisiffror kommer från SITL:s egen modell och måste kalibreras mot
  riktiga flygningar.
- Kameran och Pi-hårdvaran simuleras inte.
- Flygkontrollerns riktiga parameterfil är inte inläst än; SITL körs med
  standardparametrar (plus CIRCLE-radie 20 m i smoke testet).
