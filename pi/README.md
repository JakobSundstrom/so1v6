# pi – programvara för Raspberry Pi Zero 2 W

Kopierat från boxen (`/workspace/drone_cam.py`, `drone_cam_thermal.py`,
`drone-cam.service`). Inget är hämtat från eller skrivet till den fysiska
Pi:n.

## Det som finns här

| Fil | Vad den gör |
|---|---|
| `drone_cam.py` | Inspektionskamera: stillbilder med MAVLink-geotagg var N meter (`rpicam-still`). Status-LED GPIO17, röd kamera-LED GPIO27. Seriell `/dev/serial0` 115200. Bilder i `~/bilder`. Temperaturvakter vid 70/75/80 °C. |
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
