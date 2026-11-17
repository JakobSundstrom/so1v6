# Fältlogg provflygning 1, 2026-11-17 (A3-plats)

- 18:39 CET: Batteri 99 % laddat enligt Jakob, före start. Spänning ej avläst ännu. Pi ej nåbar via Tailscale/hotspot vid denna tid.
- 18:41 CET: Pi nåbar via hotspot <phone-hotspot> + Tailscale. FC: 25,12 V (4,19 V/cell), 99 %. GPS fix 3, 12 sat, eph 99. Kurs 62°. PreArm-varning vid uppstart: "Check mag field (xy diff:202>100)", plus väntan på home/position.
- 18:44 CET: Kursjämförelse FC 71° mot mobil 100° (~30° fel). Kompasskalibrering beslutad.
- 18:47 CET: Kompasskalibrering (DO_START_MAG_CAL, autosave av) lyckades: fitness 8,08, orientering OK. Sparad efter Jakobs ja (ACCEPT_MAG_CAL). COMPASS_OFS = -11,2 / 361,1 / 7,7. Y-offset hög, trolig störning från kablage nära GPS-mast; utreds hemma.
- 18:49 CET: Efter omstart (batteri ur/i) visar mobilen 62°. FC-kurs kunde inte läsas.
- 18:50–19:00 CET: Ingen MAVLink-heartbeat från FC. Rå läsning av /dev/serial0 vid 57600/115200/921600 baud: 0 byte. FC har ström (lysdioder på), men det andra ESC-pipet uteblir (FC verkar inte starta firmware eller skicka till ESC). Flera kallstarter utan ändring. Kyla bedömd som osannolik orsak. Misstanke: lös ström- eller UART-kontakt efter rotationen vid kalibreringen, alternativt FC som inte bootar.
- 19:02 CET: Flygningen avbruten. Ingen flygning genomförd. Felsöks hemma via USB.
- 19:03 CET: FC-lysdiod fast grön (troligen bara strömindikering); ingen blinkande statuslampa observerad. Tyder på att firmware inte startat. USB-felsökning hemma.
- 19:07 CET: Test med GPS/kompass urkopplad: fortfarande inget andra pip. Kringenhet utesluten. Felet bedöms sitta i FC:n (ström finns, ArduPilot startar inte). BOOT-knappen fri. Felsökning via USB hemma.

## Hemma, kväll: omflashning
- USB visade "SequreH743_BL": startladdaren levde, ArduPilot startade inte.
- Flashat ArduCopter V4.7.2 (fb773567) via uploader.py, verifiering 100 %. FC startar normalt igen.
- Alla 1183 parametrar kvar, inklusive kompassoffseten. Backup: `fc/param_backups/2026-11-17_efter_omflashning/`.
- Grundorsak okänd (korrupt eller kraschande firmware efter omstart). Håll koll på om det händer igen.

## Hemma, kväll: kontroller efter omflashning (propellrar av)
- Pi får heartbeat över UART (SERIAL4) igen.
- Kurs inomhus: FC 30°, mobil ca 10° (en annan mobil 16°). Inomhusstörningar; behåller fältkalibreringen. Krav: kurskontroll ute på A3-platsen före flygning, max ca 15° skillnad.
- Switchtest: kanal 1–4 988/990–2011, kanal 5–8 999–2000. Lägen Stabilize, Alt Hold, Loiter, RTL. Arm nekas korrekt utan GPS-fix.
- Motortest (2 %, MAV_CMD_DO_MOTOR_TEST): A höger fram moturs, B höger bak medurs, C vänster bak moturs, D vänster fram medurs. Godkänt.
- Notering: Pi startade om flera gånger vid byte mellan batteri och micro-USB (väntat).
