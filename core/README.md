# core – gemensam rutt- och säkerhetslogik

Används av både ruttplaneraren (`app/`) och SITL-skripten (`sim/missions/`).

| Modul | Innehåll |
|---|---|
| `geo.py` | Avstånd, bäring, offset på WGS84 |
| `battery.py` | All-or-nothing-kalkyl (kvar − kostnad − 25 % reserv ≥ 0) |
| `plan.py` | Lednings- och friplansrutter, preflight (höjd, geofence, batteri) |
| `mission.py` | MAVLink-färdplan, QGC `.plan` / `.waypoints`, SITL-geofence |

Appen lägger på batterikorrektionen 594/539 från den första
SITL-inspektionen. `inspect_line.py` anropar kalkylen med korrektion 1,0
så att dess tidigare siffror förblir jämförbara.
