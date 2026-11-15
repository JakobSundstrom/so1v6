# QGC över Tailscale

SITL lyssnar bara på loopback på boxen. För att öppna QGroundControl på
Macen går trafiken så här:

1. ArduCopter SITL, SERIAL0 på `tcp:127.0.0.1:5760`
2. MAVProxy: `--master tcp:127.0.0.1:5760 --out udp:127.0.0.1:14550 --out tcpin:0.0.0.0:5770`
3. På boxen: `tailscale serve --tcp 5770` (lämnas orörd av `stop_sim.sh`)
4. På Macen: det här skriptet, `sim_relay.py`, som TCP-klient mot boxens
   Tailscale-IP port 5770 och UDP-ut mot QGC på `127.0.0.1:14550`

Boxens Tailscale-IP i userspace är `<app-tailscale-ip>`. Ändra med `--host`
om den byts.

## Start på Macen

```bash
python3 sim_relay.py
# eller:
python3 sim_relay.py --host <app-tailscale-ip> --port 5770 --qgc-port 14550
```

Skriptet återansluter automatiskt om TCP-länken ramlar (t.ex. efter en
SITL-omstart). Starta QGC så att det lyssnar på UDP 14550.

Ingen kopia av reläet fanns på boxen sedan tidigare; skriptet är skrivet
efter den kedjan som redan används. Rör inte `tailscale serve` och inte
SITL från det här dokumentet.
