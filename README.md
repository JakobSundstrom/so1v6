# SO1V6 – inspektionsdrönare

Prototyp för inspektion av kraftledningar (kamera vinklad ~30° åt sidan, 20–30 m sidoavstånd).
Raspberry Pi Zero 2 W + IMX477-kamera ombord, ArduPilot-flygkontroller, styrs via korta kommandon.

## Struktur
| Mapp | Innehåll |
|---|---|
| `docs/` | Säkerhetsklasser, kommandolista, batterimodell, checklistor |
| `commands/` | Ett kommando per fil (led, photo, takeoff …) |
| `commands/recipes/` | Sammansatta kommandon (t.ex. inspect_pole) |
| `core/` | Säkerhetskontroller, batterivakt, MAVLink-anslutning, loggning |
| `pi/` | systemd-tjänster, installationsskript, Pi-konfiguration |
| `sim/` | ArduCopter SITL: startskript, smoke test, anvisningar för QGroundControl |
| `cad/` | STL/STEP/FCStd för låda, lock, hållare m.m. |
| `logs/` | Utvalda flygloggar för analys (bl.a. `logs/sim/` för simulatorn) |

## Principer
1. Ett kommando per fil, inga dolda beroenden.
2. Säkerhetsklass på varje kommando (0–3).
3. Batterikostnad på varje flygkommando.
4. Debugging först: strukturerad logg, `--dry-run`, simulator (SITL), `drone doctor`.
5. RTL ska alltid vara ett knapptryck bort (switch på Radiomaster).

Se `CHANGELOG.md` för vad som ändrats och varför.
