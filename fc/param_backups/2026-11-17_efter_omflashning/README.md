# FC-parameterbackup 2026-11-17 (efter omflashning)

FC:n (Sequre H743 V2) slutade starta efter en omstart i fält 2026-11-17: startladdaren gick men ArduPilot startade aldrig (USB visade "SequreH743_BL").
Åtgärd hemma via Mac-USB: identifiering (board_type 1195, STM32H743 rev V, bootloader rev 5) och sedan omflashning med
`firmware.ardupilot.org/Copter/stable/SequreH743/arducopter.apj` (ArduCopter V4.7.2, git fb773567) via ArduPilots `uploader.py`.

Resultat: alla 1183 parametrar överlevde, inget skrevs till FC:n.
- COMPASS_OFS_X/Y/Z = -11.16 / 361.12 / 7.74 (fältkalibrering 2026-11-17, fitness 8.08)
- SERIAL4 = MAVLink2 @115200 (Pi), SERIAL6 = GPS, SERIAL1 = RCIN (ELRS), BATT_MONITOR = 4, Frame QUAD/BF_X

Filer: `params_after_flash.csv` (namn,värde), `arducopter.param` (tab-separerad, laddbar i Mission Planner), `pread.log`, `ident.log`, `flash_summary.log`.
