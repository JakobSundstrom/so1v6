#!/usr/bin/env python3
"""Startar onboard-kompasskalibrering UTAN autosave och loggar progress/rapport.
Sparar inget. Acceptera separat med MAV_CMD_DO_ACCEPT_MAG_CAL efter godkännande.

VARNING: Skriptet skickar MAV_CMD_DO_START_MAG_CAL till FC, alltså ett
skrivande kommando, inte bara läsning. Får bara köras efter Jakobs
uttryckliga ja. Skriptet skickar inte MAV_CMD_DO_CANCEL_MAG_CAL.
"""
import time
from pymavlink import mavutil
m = mavutil.mavlink_connection('/dev/serial0', baud=115200)
m.wait_heartbeat(timeout=10)
m.mav.command_long_send(m.target_system, m.target_component,
    mavutil.mavlink.MAV_CMD_DO_START_MAG_CAL, 0, 0, 0, 0, 0, 0, 0, 0)  # mask0=alla, retry0, autosave0
t0 = time.time(); last = -1
while time.time() - t0 < 300:
    msg = m.recv_match(type=['COMMAND_ACK','MAG_CAL_PROGRESS','MAG_CAL_REPORT','STATUSTEXT'], blocking=True, timeout=2)
    if not msg: continue
    t = msg.get_type()
    if t == 'MAG_CAL_PROGRESS':
        if msg.completion_pct != last:
            last = msg.completion_pct; print(f"PROGRESS compass{msg.compass_id} {msg.completion_pct}%", flush=True)
    elif t == 'MAG_CAL_REPORT':
        print("REPORT", msg.to_dict(), flush=True); break
    else:
        print(t, msg.to_dict(), flush=True)
