"""Läs-bara hälsokoll av FC via MAVLink på Pi:n (skriver inga parametrar)."""
import time
from pymavlink import mavutil
m=mavutil.mavlink_connection('/dev/serial0',baud=115200)
hb=m.wait_heartbeat(timeout=10); print("HB",hb)
m.mav.request_data_stream_send(m.target_system,m.target_component,mavutil.mavlink.MAV_DATA_STREAM_ALL,4,1)
seen={};texts=[]
t=time.time()
while time.time()-t<12:
    x=m.recv_match(blocking=True,timeout=1)
    if not x: continue
    ty=x.get_type()
    if ty=='STATUSTEXT': texts.append(x.text)
    seen[ty]=x
for k in ['HEARTBEAT','SYS_STATUS','BATTERY_STATUS','ATTITUDE','RAW_IMU','SCALED_PRESSURE','VFR_HUD','RC_CHANNELS','GPS_RAW_INT','EKF_STATUS_REPORT','VIBRATION','SERVO_OUTPUT_RAW','POWER_STATUS']:
    print(k, seen[k].to_dict() if k in seen else "MISSING")
print("TEXTS",texts)
