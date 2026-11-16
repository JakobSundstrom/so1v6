#!/usr/bin/env python3
"""SO1V6 grön status-LED (GPIO17).

Ensam ägare av GPIO17. Startas vid boot (user-service status-led).
- Blinkar (0,4 s på / 0,4 s av) så länge Pi:n är igång.
- Lyser stadigt när GPS har 3D-fix enligt /dev/shm/so1v6_gps
  och filen är högst STALE_S sekunder gammal.

Statusfilen skrivs av drone_cam.py en gång per sekund:
  "<fix_type> <sats> <eph>"   (fix_type 0 om kvaliteten inte räcker)
"""
import os
import time

from gpiozero import LED

STATUS_GPIO = 17
STATE_FILE = "/dev/shm/so1v6_gps"
STALE_S = 3.0
MIN_FIX = 3  # 3 = 3D-fix
TICK_S = 0.4


def has_fix() -> bool:
    try:
        st = os.stat(STATE_FILE)
        if time.time() - st.st_mtime > STALE_S:
            return False
        with open(STATE_FILE) as f:
            fix = int(f.read().split()[0])
        return fix >= MIN_FIX
    except (OSError, ValueError, IndexError):
        return False


def main() -> None:
    led = LED(STATUS_GPIO)
    state = False
    while True:
        if has_fix():
            led.on()
        else:
            state = not state
            led.value = state
        time.sleep(TICK_S)


if __name__ == "__main__":
    main()
