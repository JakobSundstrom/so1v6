#!/usr/bin/env python3
"""Read-only: skriver ut FC:ns kurs (VFR_HUD heading) i N sekunder, plus STATUSTEXT.
Stoppa drone-cam först. Anv: python3 fc_kurs.py [sekunder]"""
import sys, time
from pymavlink import mavutil
dur = float(sys.argv[1]) if len(sys.argv) > 1 else 6
m = mavutil.mavlink_connection('/dev/serial0', baud=115200)
m.wait_heartbeat(timeout=10)
m.mav.request_data_stream_send(m.target_system, m.target_component, mavutil.mavlink.MAV_DATA_STREAM_ALL, 4, 1)
t0 = time.time(); hs = []
while time.time() - t0 < dur:
    msg = m.recv_match(type=['VFR_HUD', 'STATUSTEXT'], blocking=True, timeout=1)
    if not msg: continue
    if msg.get_type() == 'VFR_HUD':
        hs.append(msg.heading); print(f"kurs {msg.heading:3d}°")
    else:
        print("STATUSTEXT:", msg.text)
if hs: print(f"min {min(hs)}  max {max(hs)}  senaste {hs[-1]}")
