# Simuleringar

Här sparas varje körning från ruttplaneraren (**Simulera**) så att vi kan
gå tillbaka till plan, spår och batteri. Mappen committas och pushas till
GitHub automatiskt när flygningen är klar.

## Kedja

1. Du ritar en rutt, sätter startpunkten och trycker **Simulera**.
2. Appen flyger rutten i SITL och samlar telemetri ungefär en gång i
   sekunden.
3. När flygningen tar slut (landad, RTL, avbruten eller fel) skapas en
   mapp här och pushas till repot.
4. Om inspelaren inte körde (äldre körningar) kan mappen återskapas från
   SITL-dataflash: `python3 -m app.backfill --since 2026-11-15T16:30:00`.

## Mappnamn

`simuleringar/<ÅÅÅÅ-MM-DD_HHMM>_<ruttnamn>/`

Tiden är starttiden i Europe/Stockholm. Vid namnkrock läggs `_2`, `_3`
och så vidare till.

## Filer i varje mapp

| Fil | Innehåll |
|---|---|
| `plan.json` | Planen som flögs: hem, parametrar, stolpar/punkter, ev. ursprunglig rutt och preflight. |
| `*.plan` | Samma uppdrag i QGroundControl-format, så det kan öppnas igen eller användas skarpt. |
| `track.csv` | Spår ca 1 Hz: `time`, `lat`, `lon`, `alt_rel`, `groundspeed`, `heading`, `mode`, `armed`, `battery_v`, `current_a`, `mah_used`, `battery_pct`. `time` är ISO-8601 med offset för Europe/Stockholm. |
| `summary.json` | Start och slut (Europe/Stockholm), tid, sträcka, maxhöjd, batteri start/slut %, mAh verklig mot kalkyl, `outcome` (`landed` / `RTL` / `aborted` / `error`) och ev. feltext. |
| `README.md` | Kort läsbar sammanfattning av samma siffror. |

`summary.json`-fältet `kalla` är `ruttplanerare` för en live-inspelning
och `återskapad från SITL-BIN` när mappen byggts i efterhand från
`logs/sim/logs/*.BIN`.

## Debugging

- Appen loggar sparande och git-push i `logs/app/planner.log`. Ett fel i
  git får aldrig stoppa själva simulatorn eller webbappen.
- De tunga BIN-/tlog-filerna ligger kvar i `logs/sim/` och versionshanteras
  inte (se `.gitignore`). Den här mappen ska vara liten och läsbar.
