# Ändringslogg

## 2026-11-14
- Lagt till `sim/`: huvudlös ArduCopter SITL med hem i Skellefteå, MAVProxy
  (UDP 14550 och TCP 5770), start-/stoppskript och ett smoke test som lyfter
  till 50 m, flyger en cirkel med 20 m radie och gör RTL. Första körningen
  (Copter 4.7.2): 25 s till 50 m, cirkel på 50,1–50,2 m höjd, RTL+landning
  61 s, total 110 s, batteri 100 % → 76 % enligt SITL. QGroundControl via
  Tailscale är dokumenterat men inte testat från Macen.
- Repot skapat med grundstruktur.
