# pi – programvara för Raspberry Pi Zero 2 W

Kopierat från boxen (`/workspace/drone_cam.py`, `drone_cam_thermal.py`,
`drone-cam.service`). Inget är hämtat från eller skrivet till den fysiska
Pi:n.

## Det som finns här

| Fil | Vad den gör |
|---|---|
| `drone_cam.py` | Inspektionskamera: stillbilder med MAVLink-geotagg var N meter (`rpicam-still`). Status-LED GPIO17, röd kamera-LED GPIO27. Seriell `/dev/serial0` 115200. Nya bilder i `~/bilder/<YYYY-MM-DD_HHMMSS UTC>/` vid arm. Temperaturvakter vid 70/75/80 °C. |
| `drone-cam.service` | systemd-enhet: `python3 /home/jakobpi/bin/drone_cam.py --auto-photo`, logg i `/home/jakobpi/logs/drone_cam.log`. |
| `drone_cam_thermal.py` | Variant med samma GPIO och seriella väg, mer termikfokuserad loggning. |

Inga lösenord, Wi-Fi-nycklar eller andra hemligheter fanns i filerna.

## TODO – saknas på boxen

Det här fanns **inte** bland boxens kopior och är inte inlagt:

- `config.txt` / boot-konfiguration (kamera, UART, GPU-minne)
- NetworkManager- eller `wpa_supplicant`-profiler (ska ändå inte in i git)
- Installationsskript, `requirements.txt` eller en kopia av `~/bin` från Pi:n
- Andra systemd-enheter än `drone-cam.service`

När någon av de filerna kopieras från Pi:n (USB/SD, inte över nätet mot
flygplanet) ska de in hit, efter att hemligheter rensats. Anslut inte till
Pi:n från det här repot.

## Grön status-LED (GPIO17), från 2026-11-16
- `bin/status_led.py` körs som user-service `status-led` (`systemd/status-led.service`, enabled, startar vid boot, Restart=always).
- Blinkar 0,4/0,4 s så länge Pi:n är igång. Lyser stadigt vid GPS 3D-fix (fix_type ≥ 3, ≥ 4 satelliter, giltig position).
- GPS-läget kommer från `drone_cam.py`, som skriver `/dev/shm/so1v6_gps` ("fix sats eph") en gång per sekund. Är filen äldre än 3 s räknas det som ingen fix.
- `drone_cam.py` rör inte längre GPIO17. Röd kamera-LED (GPIO27) styrs fortfarande av `drone_cam.py`.

## Sidecar-JSON, flygmappar och auto-foto (från 2026-11-17)

`drone_cam.py` skriver, efter varje lyckad bild, en JSON med samma stam
som JPEG-filen. Sidecar version 2 har position, fix, satelliter, eph,
farkostens kurs, armed, flygläge, relativ höjd (`alt_rel_m`) och
markhastighet (`groundspeed_m_s`). EXIF är oförändrad (lat, lon, höjd).
`kurs_deg` är farkostens kurs, inte kamerans sidoriktning (cirka 30° åt
sidan). Ändringen är inte installerad på Pi:n ännu.

Vid arm skapas `~/bilder/<YYYY-MM-DD_HHMMSS>/` (tiden i UTC) med
`flight.json` (start, end, count, mode). Mappen stängs vid disarm
(end och count skrivs då). Gamla platta filer i `~/bilder` lämnas orörda.
Nya bilder hamnar bara i flygmappar, inte i roten.

Auto-foto i tjänsten (`--auto-photo`) tas bara när farkosten är armed och
GPS-fix är minst 3. För bänktest utan arm, se nedan.

Avståndet mellan auto-foton är 5 m som standard. Det ändras utan
kodändring:

- `python3 drone_cam.py --auto-photo --distance 8`
- eller miljövariabeln `SO1V6_PHOTO_DISTANCE_M` (CLI vinner). I
  `drone-cam.service` finns en kommenterad `Environment=`-rad. Deployskriptet
  kopierar inte enhetsfilen; redigera den på Pi:n eller lägg en drop-in och
  kör `systemctl --user daemon-reload`.

Enhetstester (ingen hårdvara): `python3 pi/test_drone_cam.py`.

## Publicera till Pi:n

Använd `pi/deploy_drone_cam.sh` när Pi:n är på. Kör inte skriptet när den
är avstängd.

1. Kontrollera att du når Pi:n: `ssh jakobpi-ts 'echo ok'`.
2. Valfritt: `pi/deploy_drone_cam.sh --dry-run` visar stegen utan SSH.
3. `pi/deploy_drone_cam.sh --ja` (lägger en kopia i
   `~/bin/drone_cam.py.bak_prepipeline` första gången, plus en
   tidsstämplad kopia, syntaxkollar, byter fil, startar om user-tjänsten
   `drone-cam`, återställer automatiskt vid Python-fel eller om tjänsten
   är failed/inactive).
4. Kontroll: `ssh jakobpi-ts 'export XDG_RUNTIME_DIR=/run/user/$(id -u); systemctl --user is-active drone-cam'`
   och `tail` på `~/logs/drone_cam.log`. En rad `Bild N: ...` plus en ny
   `.json` i en ny mapp under `~/bilder/<YYYY-MM-DD_HHMMSS>/` efter en stillbild betyder att sidecar och flygmapp fungerar.
5. Vid fel som inte fångades automatiskt: kopiera tillbaka
   `~/bin/drone_cam.py.bak_prepipeline` och starta om tjänsten på samma sätt.

Skriptet använder inte sudo, rör inte Tailscale eller FC-parametrar, och
öppnar inte serieporten från boxen. `status-led` lämnas orörd.

## Kort bänktest, sedan tillbaka till normalt läge

Kör inte tjänsten och en manuell process samtidigt (serieporten tål bara
en ägare). Lämna inte `SO1V6_BENCH=1` i enhetsfilen.

1. `ssh jakobpi-ts`
2. `export XDG_RUNTIME_DIR=/run/user/$(id -u)`
3. `systemctl --user stop drone-cam`
4. Utomhus med GPS: `python3 /home/jakobpi/bin/drone_cam.py --auto-photo --bench`
   (gå cirka 5 m, eller `--distance` för annat avstånd). Inomhus utan fix:
   lägg till `--allow-no-gps` (då tas bild med tidsintervall,
   standard 5 s, `SO1V6_PHOTO_INTERVAL_S` eller `--interval`).
5. Ctrl-C stänger `flight.json` (end och count). Kontrollera den nya mappen
   under `~/bilder/` och att `~/bilder/insp_*.jpg` i roten är orörda.
6. Tillbaka till normalt läge (armed och fix>=3, ingen bänk):
   `systemctl --user start drone-cam`

Samma override går med `SO1V6_BENCH=1` i skalet, men rensa den innan
tjänsten startas igen.
