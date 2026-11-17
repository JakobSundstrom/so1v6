import sys,time
from pymavlink import mavutil
m=mavutil.mavlink_connection(sys.argv[1],baud=int(sys.argv[2]))
hb=m.wait_heartbeat(timeout=10)
if not hb: print("NO HEARTBEAT"); sys.exit(1)
print("HB sys",m.target_system,"type",hb.type,"autopilot",hb.autopilot)
m.mav.request_data_stream_send(m.target_system,m.target_component,0,0,0)
m.mav.param_request_list_send(m.target_system,m.target_component)
p={};total=None;t=time.time()
while time.time()-t<90:
  msg=m.recv_match(type=['PARAM_VALUE','STATUSTEXT','AUTOPILOT_VERSION'],blocking=True,timeout=3)
  if msg is None:
    if total and len(p)>=total: break
    continue
  if msg.get_type()=='STATUSTEXT': print("ST",msg.text); continue
  if msg.get_type()=='PARAM_VALUE':
    p[msg.param_id]=msg.param_value; total=msg.param_count
    if len(p)>=total: break
print("got",len(p),"of",total)
with open(sys.argv[3],'w') as f:
  for k in sorted(p): f.write("%s,%s\n"%(k,repr(p[k])))
for k in ['COMPASS_OFS_X','COMPASS_OFS_Y','COMPASS_OFS_Z','SERIAL4_PROTOCOL','SERIAL4_BAUD','SERIAL6_PROTOCOL','SERIAL1_PROTOCOL','BATT_MONITOR','FRAME_CLASS','INS_ACCOFFS_X','AHRS_ORIENTATION']:
  print(k,p.get(k))
