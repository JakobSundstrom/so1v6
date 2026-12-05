# SO1V6 – inspektionsdrönare

SO1V6 is a custom power-line inspection drone running ArduPilot, with a Raspberry Pi Zero 2 W and an IMX477 camera on board. Post-flight image processing runs on a separate computer, not on the aircraft. Status: prototype, not yet flown.

Prototyp för inspektion av kraftledningar (kamera vinklad ~30° åt sidan, 20–30 m sidoavstånd).
Raspberry Pi Zero 2 W + IMX477-kamera ombord, ArduPilot-flygkontroller, styrs via korta kommandon.

## Struktur
| Mapp | Innehåll |
|---|---|
| `docs/` | Status och beslut ([docs/STATUS.md](docs/STATUS.md)). Efterbehandling och träning: [docs/PIPELINE.md](docs/PIPELINE.md). |
| `HANDOFF.md` | Överlämning för ny chat (ägs av Drönarbotten). |
| `TEAM_ARBETSFLODE.md` | Teamets roller, kedja, grindar och lean. Frågor till Jakob går via Drönarbotten. |
| `pipeline/` | Hämta, efterbehandla och rapportera en flygning (på boxen, inte på Pi:n). |
| `colab/` | Detektion och träning med YOLO, körs efter landning (lokal CPU eller Colab). |
| `flygningar/` | Manifest och resultat per flygning. JPEG ligger utanför git. |
| `modeller/` | Klasslista, mått och pekare till befordrad modell. Vikter utanför git. |
| `app/` | Ruttplanerare (webb, v1). Se [app/README.md](app/README.md). |
| `missions/` | Sparade rutter och exporterade QGC-planer. |
| `rutter/` | Flygbara fältrutter, senast `rutter/2026-11-17_ledningsgata/` längs 150 kV-ledningen norr om Medle. |
| `simuleringar/` | Varje SITL-körning från ruttplaneraren (plan, spår, batteri). Se [simuleringar/README.md](simuleringar/README.md). |
| `cad/` | Alla versioner av STL/STEP/FCStd m.m. Aktiv fil överst i `cad/<del>/`, äldre i `cad/<del>/arkiv/`. |
| `cad/AKTIVT_PA_DRONAREN.md` | Tabell över vilken del och version som är gällande / monterad. |
| `commands/` | Ett kommando per fil (led, photo, takeoff …) – ännu inte ifyllt. |
| `commands/recipes/` | Sammansatta kommandon (t.ex. inspect_pole) – ännu inte ifyllt. |
| `core/` | Gemensam rutt- och säkerhetslogik för ruttplaneraren och SITL (`geo.py`, `battery.py`, `plan.py`, `mission.py`). Se [core/README.md](core/README.md). |
| `pi/` | Kameraskript och systemd-enhet kopierade från boxen. Se `pi/README.md` för luckor. |
| `sim/` | ArduCopter SITL: SO1V6-ram, Tattu 2200, startskript, smoke test, ledningsinspektion. |
| `sim/qgc_relay/` | Relä så att QGroundControl på Macen når SITL över Tailscale. |
| `logs/` | Utvalda flygloggar för analys (bl.a. `logs/sim/` för simulatorn). |
| `tools/` | Läs-verktyg mot FC via MAVLink på Pi:n: `fc_halsokoll.py`, `fc_kurs.py`, `fc_magcal.py`. |
| `loggbok/` | Kortare fält- och kalibreringsanteckningar, t.ex. kompasskalibreringen 2026-11-24. |
| `fc/` | Parameterbackuper från flygkontrollen (bl.a. efter omflashningen 2026-11-17). |

## Principer
1. Ett kommando per fil, inga dolda beroenden.
2. Säkerhetsklass på varje kommando (0–3).
3. Batterikostnad på varje flygkommando (kvar − kostnad − RTL − 25 % reserv ≥ 0).
4. Debugging först: strukturerad logg, `--dry-run`, simulator (SITL), `drone doctor`.
5. RTL ska alltid vara ett knapptryck bort (switch på Radiomaster).

Läget mer i detalj: [docs/STATUS.md](docs/STATUS.md).
Vad som sitter på drönaren: [cad/AKTIVT_PA_DRONAREN.md](cad/AKTIVT_PA_DRONAREN.md).
Ruttplaneraren: [app/README.md](app/README.md) — öppnas på http://<app-tailscale-ip>:8080 när appen kör.
Efterbehandling och träning: [docs/PIPELINE.md](docs/PIPELINE.md).
Se `CHANGELOG.md` för vad som ändrats och varför.

Teamets arbetsflöde: [TEAM_ARBETSFLODE.md](TEAM_ARBETSFLODE.md).
Överlämning till ny chat: [HANDOFF.md](HANDOFF.md).
