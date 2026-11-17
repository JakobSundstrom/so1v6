# SO1V6 – status och beslut så här långt

Kort översikt över vad som är beslutat. Det här är **inte**
kommandobiblioteket (ett kommando per fil, recept, klasser på varje
kommando) – den specifikationen är inte skriven ännu och ska inte låsas
här.

## Hårdvara (målbild)

- Ram: 5-tums X, BetaFlightX (`FRAME_TYPE=12`)
- Motorer: iFlight XING2 2207 1750KV
- Propellrar: HQ Ethix S5 5×4×3
- ESC: Sequre E70 70A
- Batteri: Tattu R-Line V5 2200 mAh 6S (22,2 V nominellt, 25,2 V fullt).
  Paketet väntas 2026-11-16; batterihållare v11 är provpassning.
- Flygkontroll: ArduPilot (Copter; SITL just nu 4.7.2)
- Dator ombord: Raspberry Pi Zero 2 W + IMX477-kamera (sida ~30°)
- Radio: ELRS, sändare Radiomaster
- GPS: M9N (eget puck- och mastfäste)
- Uppskattad AUW: cirka 855 g

Gällande 3D-modeller och vad som sitter på drönaren:
[cad/AKTIVT_PA_DRONAREN.md](../cad/AKTIVT_PA_DRONAREN.md).

## Säkerhetsklasser (0–3)

Varje kommando (när biblioteket väl skrivs) ska ha en klass:

- **0** – ofarligt, ingen motor/rörelse (t.ex. status, foto på marken)
- **1** – begränsad, förutsägbar rörelse
- **2** – flygning med tydlig avgränsning
- **3** – högst risk, kräver extra bekräftelse

Exakta gränser per kommando hör hemma i kommandospecen, inte här.

## Batterikostnad

Inget flygkommando ska starta om kalkylen inte går ihop, allt-eller-inget:

> kvarvarande − uppdragskostnad − RTL-hem − 25 % reserv ≥ 0

25 % av 2200 mAh är 550 mAh. I SITL är `BATT_LOW_MAH=550` / `BATT_LOW_VOLT=21.0`
kopplade till RTL, och `BATT_CRT_MAH=330` (15 %) / 20,4 V till landning.
Siffrorna är tänkta även för den riktiga FC:n men sätts inte där automatiskt
från simuleringsfilerna.

Hovring i SITL med SO1V6-ramen drog cirka 10 A; låg-failsafe (spänning 21,0 V)
kom efter 9,5 min på 26 % kvar, lite före mAh-tröskeln.

## RTL

RTL ska alltid vara ett knapptryck bort:

- Switch på Radiomaster
- Kommandot «hem» (när kommandosystemet finns)
- Automatisk failsafe (batteri, länk, geofence)

## Recept

Sammansatta uppdrag (t.ex. stolpinspektion) ska ligga som recept i
`commands/recipes/`, byggda av enkla kommandon. Inte implementerat ännu.
Den simulerade ledningsinspektionen (`sim/missions/inspect_line.py`) är
ett SITL-uppdrag, inte det operativa receptet.

## Öppen kategori (Sverige)

Flygning i öppen kategori: visuell sikt (VLOS), max 120 m höjd, och övriga
gällande begränsningar. Första utomhusflygningen ska ha
`FENCE_ENABLE=1` (plus lämplig typ, radie och maxtak) **innan** start.
I SITL har en demonstrations-geofence (cirkel 400 m, tak 120 m) använts
endast i simulatorn.

## USB 5 V backfeed

Pi och flygkontroll får inte mata 5 V in i varandra via USB så att en sida
hålls igång eller skadas när den andra är släckt. Koppling och eventuella
säkring/data-only-kablar ska hållas under uppsikt vid montage.

## LED

Röd kamera-LED sitter på **GPIO27** (blink vid bild). Status-LED på
**GPIO17**. Se `pi/drone_cam.py`.

## Simulator och QGC

SITL körs på boxen med SO1V6-ram och Tattu 2200-parametrar, hem i
Skellefteå (64.7507, 20.9528). MAVProxy exponerar UDP 14550 och TCP 5770.
QGroundControl på Macen når SITL via Tailscale
(`tailscale serve --tcp 5770` på boxen, relä i `sim/qgc_relay/`).
Rör inte `tailscaled` eller den serve-regeln i onödan. Rör inte den riktiga
flygkontrollen eller Pi-nätet från de här verktygen.

## Ruttplanerare

Webbappen i `app/` (v1) ritar rutter och simulerar dem i SITL eller exporterar till QGC. Den skickar aldrig något till en riktig farkost.

## Efterbehandling och AI

Beslut: ingen objektdetektion ombord på Pi Zero. Bilderna tas under
flygningen och analyseras efteråt på boxen och i Colab. Pipelinen finns
i [PIPELINE.md](PIPELINE.md). Ingen riktig flygning är körd ännu.
