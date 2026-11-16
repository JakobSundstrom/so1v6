#!/usr/bin/env python3
# Läser bara batteridata från FC via /dev/serial0 (115200) och loggar till CSV. Skriver inga parametrar.
import time, datetime, os
from pymavlink import mavutil
fn=os.path.expanduser("~/logs/batteri_%s.csv"%datetime.datetime.now().strftime("%Y-%m-%d_%H%M"))
m=mavutil.mavlink_connection("/dev/serial0",baud=115200)
m.wait_heartbeat(timeout=10)
m.mav.request_data_stream_send(m.target_system,m.target_component,mavutil.mavlink.MAV_DATA_STREAM_EXTENDED_STATUS,1,1)
with open(fn,"w",buffering=1) as f:
    f.write("tid,spanning_V,strom_A,kvar_pct,forbrukat_mAh,celler_V\n")
    mah=""; cells=""
    while True:
        s=m.recv_match(type=["SYS_STATUS","BATTERY_STATUS"],blocking=True,timeout=5)
        if s is None: continue
        if s.get_type()=="BATTERY_STATUS":
            mah=s.current_consumed; cells=";".join("%.3f"%(c/1000) for c in s.voltages if c not in (0,65535))
            continue
        f.write("%s,%.3f,%.2f,%d,%s,%s\n"%(datetime.datetime.now().strftime("%H:%M:%S"),s.voltage_battery/1000,s.current_battery/100,s.battery_remaining,mah,cells))
