# Ändringslogg

## 2026-11-17 (flygmappar, auto-foto-grind och inställbart avstånd)

- `drone_cam.py` skapar `~/bilder/<YYYY-MM-DD_HHMMSS UTC>/` vid arm, med
  `flight.json` (start, end, count, mode), och stänger mappen vid disarm.
  Gamla platta filer i `~/bilder` lämnas orörda.
- Auto-foto tas bara när farkosten är armed och GPS-fix är minst 3.
  `--bench` / `SO1V6_BENCH` tillåter olarmad bänk. Inomhus: även
  `--allow-no-gps`. Avståndet är 5 m som standard och styrs med
  `--distance` eller `SO1V6_PHOTO_DISTANCE_M` (dokumenterat i
  `drone-cam.service` och `pi/README.md`).
- Sidecar version 2 lägger till armed, flygläge, relativ höjd och
  markhastighet.
- `hamta.py` och `efterbehandla.py` läser flygmappar, med fallback till
  platta filer (`--flat-only`). Inte installerat på Pi:n ännu. Publicering
  när den är på: `pi/deploy_drone_cam.sh --ja`. Kör inte skriptet mot en
  avstängd Pi.

## 2026-11-17 (sidecar-JSON och deployskript för drone_cam)
- `drone_cam.py` skriver en sidecar (`insp_....json`) bredvid varje bild,
  med position, GPS-kvalitet och farkostens kurs. EXIF är oförändrad.
  Inte installerat på Pi:n ännu (Pi:n var avstängd). Publicering när den
  är på: `pi/deploy_drone_cam.sh --ja`, med säkerhetskopia och automatisk
  återställning vid fel. Kör inte skriptet mot en avstängd Pi.
- Efterbehandling och hämtning tar med sidecar. Geotaggordning: sidecar,
  EXIF, drone_cam.log, ev. FC-logg. Syntetisk röktest uppdaterad.
- Enhetstester med fejkade MAVLink-meddelanden: `pi/test_drone_cam.py`.


## 2026-11-17 (efterbehandlings- och träningspipeline)
- Ny kedja för analys efter landning, utan AI ombord: `pipeline/` (hämta,
  efterbehandla, rapport), `colab/` (detektion och träning med YOLO),
  `flygningar/` (manifest och resultat) och `modeller/` (mått, inte vikter).
  Beskrivning i `docs/PIPELINE.md`. Bilder och vikter ligger i
  `/home/box/so1v6-data/` och checkas inte in.
- `drone_cam.py` skriver redan geotaggade JPEG i `~/bilder` på Pi:n
  (`insp_UTC-tid_löpnummer.jpg`, GPS-EXIF, logg i `~/logs/drone_cam.log`).
  Hämtningen är skrivskyddad via rsync mot `jakobpi-ts`.
- Steg 3 och 7 är körda mot en syntetisk exempelflygning
  (`flygningar/exempel_syntetisk_2026-11-17/`). Detektion, träning och
  hämtning över SSH är inte testade. Ingen Colab-GPU har startats.


## 2026-11-17 (rutter längs ledningsgata norr om Medle)
- Ny mapp `rutter/2026-11-17_ledningsgata/`: tolv flygbara inspektionsrutter
  längs 150 kV-ledningen vid 64.774781, 20.776114. Varje rutt täcker 250 m
  ledning så att den ryms inom den befintliga FC-fencen på 150 m runt hem
  (längsta avstånd 127,5 m). Inga FC-parametrar är ändrade.
- Kartor (översikt + en per rutt), QGC `.plan` / `.waypoints`, JSON till
  ruttplaneraren och en README med batterikalkyl, A3-avstånd och antaganden.
  OSM saknar stolppositioner på sträckan; foto är lagt var 20:e meter.


## 2026-11-16 (helmontage med batterihållare v11)
- Ny 3D-visare `cad/montage/SO1V6_3D_montage_holder_v11_lid_v12.html` (och
  `.glb` samt iso-PNG). Den tidigare visaren med kåpa v6 och Pi-lock v12
  innehöll ingen batterihållare — bara frontkåpan och Tattu-kuvertet liggande
  på toppplattan. Den nya visaren tar in hållare v11 i samma läge som
  hållarviewern, med paketet på bädden z=105,5 (centrerat i motorcentrum,
  5,5 mm upp och 15 mm framåt mot det gamla läget). Pi-låda v11, lock v12
  och övriga delar är oförändrade. Hållaren är fortfarande koncept /
  provpassning, inte flygklar.
- Kåpa v6 är utelämnad i den här visningen: hållaren har egna främre
  Ø10,8-ringar, och kåpa v6 krockar både med hållaren (cirka 3 980 mm³) och
  med batteriet i det nya läget (cirka 1 705 mm³). I det gamla läget på
  toppplattan hade kåpan cirka 2 mm spel, men då skär paketet hållaren
  (cirka 2 065 mm³). Hållaren krockar inte med toppplatta, GPS-mast,
  ELRS-clip, Pi-låda eller lock.
- Tidigare html/glb är flyttade till `cad/montage/arkiv/`. Byggscript:
  `cad/montage/build_montage_holder_v11_lid_v12_viewer.py`.


## 2026-11-16 (checklista för Tattu 2200)
- Ny `docs/TATTU_2200_FORSTA_ANVANDNING.md`: mottagning, första laddning,
  passning i hållaren, FC-parametrar (samma som SITL, sätts manuellt),
  bänktest utan propellrar, första hovring och kalibrering från logg.

## 2026-11-15 (SITL-omstart helt fristående)
- `relocate_home.py` startar nu arducopter via `sim/start_sitl_only.sh`,
  som använder `sim/daemonize_exec.py` (dubbelfork + `setsid`) och väntar
  tills portarna 5760/5762 lyssnar. SITL överlever därmed att appen eller
  ett skal avslutas. MAVProxy, port 5770 och Tailscale rörs inte.
- Tydligare felmeddelande om SITL dör under omstart.
- Nytt test som kontrollerar att startskriptet är fristående.


## 2026-11-15 (spara och pusha simuleringar)
- Varje **Simulera** i ruttplaneraren skapar en mapp
  `simuleringar/<ÅÅÅÅ-MM-DD_HHMM>_<namn>/` med `plan.json` (hem och
  parametrar), exporterad `.plan`, `track.csv` (ca 1 Hz), `summary.json`
  (start/slut i Europe/Stockholm, sträcka, maxhöjd, batteri och mAh mot
  kalkyl, utfall) och en kort `README.md`. När flygningen tar slut
  (landad, RTL, avbruten eller fel) committas mappen och pushas till
  GitHub i en bakgrundstråd. Ett git-fel loggas och fäller inte appen.
- Äldre körningar utan inspelare kan återskapas från SITL-dataflash:
  `python3 -m app.backfill --since 2026-11-15T16:30:00`. Sådana mappar
  markeras `kalla: "återskapad från SITL-BIN"`.
- `relocate_home.py` startar arducopter med `setsid nohup` via ett kort
  skal, så SITL överlever att ruttplaneraren startas om. MAVProxy och
  port 5770 lämnas orörda som tidigare.


## 2026-11-15 (startpunkten först, hela flygvägen)
- Första klicket i en tom karta sätter startpunkten. Därefter läggs
  stolpar eller vägpunkter. Ingen automatisk hem-gissning 40 m bakom
  spåret. Knappen «Flytta startpunkt» finns kvar.
- Kartan ritar hela uppdraget: streckad utresa hem → rutt, rutten,
  streckad återresa hem. Panelen visar avstånd, tid och mAh per
  delsträcka; totalt räknar in ut och hem. Exporterad färdplan startar
  med start/stigning vid hem och avslutas med RTL hem.

## 2026-11-15 (rörlig startpunkt i ruttplaneraren)
- Startpunkten (hem) är inte längre låst till SITL-Skellefteå. Knapp
  «Sätt startpunkt» plus dra-bart hus på kartan; om ingen sätts används
  automatiskt början av offset-spåret (ledning) eller första vägpunkten.
  Preflight, geofence, batteri-RTL, export (`.plan` plannedHomePosition
  och geofence, `.waypoints` punkt 0) utgår från det hemmet.
- Simulera flyttar SITL till valt hem genom att starta om bara
  arducopter med nytt `--home`. MAVProxy och TCP 5770 lämnas så QGC
  kan återansluta. Telemetrin återansluter efter omstarten.
- Tydligare fel: röd banner högst upp i panelen med en kort rad per
  underkänd kontroll (t.ex. «Avstånd från hem: längst 4 559 m, max
  400 m») och en statusrad under simulering (flyttar hem / väntar på
  GPS / armar / flyger / RTL / landad).

## 2026-11-15 (ruttplanerare v1)
- Ny webbapp i `app/`: rita ledning eller fria vägpunkter på en karta
  (OSM + Esri-satellit), live preflight (batteri med 594/539-korrektion,
  max 120 m, geofence), simulera i SITL eller exportera QGC `.plan` /
  `.waypoints` till `missions/`. Version 1 pratar aldrig med en riktig
  farkost. Start: `./app/start_app.sh`. UI på svenska.
- Gemensam rutt- och batterilogik flyttad till `core/` och återanvänd
  av både appen och `sim/missions/inspect_line.py` (samma dry-run-siffror
  som tidigare när korrektionen är 1,0).

## 2026-11-15 (repo-backfill)
- Importerat alla unika CAD-versioner från boxen till `cad/<del>/` (aktiv
  fil överst, äldre i `arkiv/`). 1388 filer, cirka 1,3 GB. Exakta
  dubbletter och `.pkl`/internfiler hoppades över; elva mesh-cache över
  50 MB togs inte in (git LFS behövs inte). Manifest i `cad/_manifest/`.
- Ny tabell [cad/AKTIVT_PA_DRONAREN.md](cad/AKTIVT_PA_DRONAREN.md) över
  gällande del och monteringsstatus. Pi-låda v11 och lock v12 är klara;
  batterihållare v11 är provpassning (Tattu 2200 väntas 2026-11-16).
  Övrig montering är markerad «okänt – bekräfta med Jakob» där vi inte vet.
- `pi/`: `drone_cam.py`, `drone_cam_thermal.py` och `drone-cam.service`
  kopierade från boxen (inga hemligheter). `config.txt` och
  installationsskript saknades på boxen – noterat som TODO.
- `sim/qgc_relay/`: relä från boxens Tailscale-TCP 5770 till QGC på
  UDP 14550, med automatisk återanslutning.
- `docs/STATUS.md`: kort lägesbild (säkerhetsklasser, batteriregel, RTL,
  öppen kategori, USB-backfeed, GPIO, hårdvara). Inte kommandospecen.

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
