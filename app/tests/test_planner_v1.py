#!/usr/bin/env python3
"""Huvudlös v1-validering av ruttplaneraren: plan, export, telemetri, SITL-flygning."""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from core.mission import validate_qgc_plan
from core.plan import DEFAULT_HOME_LAT, DEFAULT_HOME_LON

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080"

# Kort ledning: två stolpar, 60 m isär, första ca 50 m nordost om hemmet.
# Samma geometri som början av line_demo, så flygningen landar på ett par minuter.
SHORT_LINE = {
    "name": "v1-test-ledning",
    "mode": "ledning",
    "home": {"lat": DEFAULT_HOME_LAT, "lon": DEFAULT_HOME_LON, "alt_m": 20},
    "params": {
        "survey_alt_m": 30,
        "offset_m": 25,
        "offset_side": "right",
        "speed_m_s": 5,
        "photo_spacing_m": 20,
        "pole_hover_s": 3,
        "camera_yaw_deg": -30,
        "geofence_radius_m": 400,
        "geofence_alt_max_m": 120,
        "rtl_at_end": True,
    },
    "poles": [
        {"id": 1, "lat": 64.7510176, "lon": 20.95354457, "height_m": 12},
        {"id": 2, "lat": 64.75139872, "lon": 20.95443805, "height_m": 12},
    ],
}


def http(method: str, path: str, body: dict | None = None, timeout: float = 30) -> tuple[int, dict]:
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw.decode("utf-8")) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw else {"error": str(exc)}
        except json.JSONDecodeError:
            parsed = {"error": raw.decode("utf-8", "replace")}
        return exc.code, parsed


def fail(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    raise SystemExit(1)


def main() -> int:
    print(f"=== SO1V6 planner v1-test mot {BASE} ===")

    # 1. Sidan laddas.
    req = urllib.request.Request(BASE + "/")
    with urllib.request.urlopen(req, timeout=10) as resp:
        html = resp.read().decode("utf-8", "replace")
        if resp.status != 200:
            fail(f"GET / status {resp.status}")
        if "SO1V6 ruttplanerare" not in html or "riktig farkost" not in html:
            fail("Startsidan saknar titel eller sim-only-varning")
        print("OK: sidan laddas och visar sim-only-varningen")

    # 2. Bygg ledningsrutt via API.
    code, plan = http("POST", "/api/plan", {"route": SHORT_LINE})
    if code != 200:
        fail(f"/api/plan {code}: {plan}")
    if not plan.get("preflight_ok"):
        fail(f"preflight borde vara OK: {plan.get('preflight')}")
    n = len(plan.get("points") or [])
    if n < 3:
        fail(f"förväntade minst 3 fotopunkter, fick {n}")
    print(f"OK: plan med {n} fotopunkter, {plan['preflight']['distance_m']:.0f} m, "
          f"{plan['battery']['total_mah']:.0f} mAh (korrigerad)")

    # 3. Underkänd preflight (för hög höjd) ska spärra export.
    bad = json.loads(json.dumps(SHORT_LINE))
    bad["params"]["survey_alt_m"] = 150
    code, payload = http("POST", "/api/export", {"route": bad, "name": "ska-faila"})
    if code == 200 and payload.get("ok"):
        fail("export av 150 m-rutt skulle ha avvisats")
    print("OK: export spärrad vid höjd 150 m")

    # 4. Export av giltig rutt, validera QGC-plan.
    code, exported = http("POST", "/api/export", {"route": SHORT_LINE, "name": "v1-test-ledning"})
    if code != 200 or not exported.get("ok"):
        fail(f"export misslyckades: {code} {exported}")
    doc = exported["plan"]
    errs = validate_qgc_plan(doc)
    if errs:
        fail("ogiltig .plan: " + "; ".join(errs))
    if doc.get("fileType") != "Plan" or doc.get("version") != 1:
        fail("fileType/version fel")
    if not doc["mission"]["items"]:
        fail("mission.items tom")
    if not doc["geoFence"]["circles"]:
        fail("geofence saknas")
    print(f"OK: .plan validerad ({len(doc['mission']['items'])} items), sparad som {exported['plan_path']}")

    # 5. Telemetri från SITL.
    code, tel = http("GET", "/api/telemetry")
    if code != 200:
        fail(f"telemetry {code}")
    t = tel.get("telemetry") or {}
    if not t.get("connected"):
        fail(f"SITL inte ansluten: {t}")
    print(f"OK: telemetri ansluten, mode={t.get('mode')} batt={t.get('battery_pct')} alt={t.get('alt_m')}")

    # 6. Simulera till landning.
    code, started = http("POST", "/api/simulate", {"route": SHORT_LINE, "wait_qgc": 5})
    if code != 200 or not started.get("ok"):
        fail(f"simulate startade inte: {code} {started}")
    print("OK: simulering startad, väntar på landning ...")
    t0 = time.time()
    last = ""
    landed = False
    while time.time() - t0 < 400:
        time.sleep(2)
        _, tel = http("GET", "/api/telemetry")
        t = tel.get("telemetry") or {}
        job = t.get("job") or {}
        line = f"t={time.time()-t0:5.0f}s state={job.get('state')} mode={t.get('mode')} alt={t.get('alt_m')} batt={t.get('battery_pct')} armed={t.get('armed')}"
        if line != last:
            print("  " + line)
            last = line
        if job.get("state") == "error":
            fail(f"simulering fel: {job}")
        if job.get("state") == "landed":
            landed = True
            break
        # Fallback: disarmad på marken efter att ha varit i luften
        if job.get("state") in ("flying", "rtl") and job.get("air_s") and not t.get("armed") and (t.get("alt_m") or 0) < 1:
            # vänta lite så runner hinner sätta landed
            continue
    if not landed:
        fail("landet inte inom 400 s")
    print(f"OK: landad efter {time.time()-t0:.0f} s")

    # Telemetri ska fortfarande svara efteråt.
    code, tel = http("GET", "/api/telemetry")
    if code != 200 or not (tel.get("telemetry") or {}).get("connected"):
        fail("telemetri tappades efter flygningen")
    print("OK: telemetri lever efter landning")
    print("=== ALLA TEST GODKÄNDA ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
