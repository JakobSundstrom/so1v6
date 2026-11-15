#!/usr/bin/env python3
"""Validering av ruttplaneraren: rörligt hem, export, telemetri, SITL-flygning, QGC-port."""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from core.geo import distance_m
from core.mission import validate_qgc_plan

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080"

# Ledning ca 4,2–4,5 km nordost om det gamla SITL-hemmet 64.7507, 20.9528.
FAR_HOME = {"lat": 64.77170, "lon": 21.02470, "alt_m": 20, "source": "user", "set": True}
FAR_LINE = {
    "name": "v1-far-ledning",
    "mode": "ledning",
    "home": dict(FAR_HOME),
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
        {"id": 1, "lat": 64.77200, "lon": 21.02500, "height_m": 12},
        {"id": 2, "lat": 64.77240, "lon": 21.02620, "height_m": 12},
    ],
}
OLD_HOME = (64.7507, 20.9528)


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


def mavproxy_5770_pid() -> str | None:
    import subprocess
    try:
        out = subprocess.check_output(["ss", "-ltnp"], text=True, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        return None
    for line in out.splitlines():
        if ":5770" in line and "pid=" in line:
            return line.split("pid=")[1].split(",")[0]
    return None


def main() -> int:
    print(f"=== SO1V6 planner-test mot {BASE} ===")
    d_old = distance_m(OLD_HOME[0], OLD_HOME[1], FAR_HOME["lat"], FAR_HOME["lon"])
    print(f"Ny rutt ligger {d_old:.0f} m från gamla SITL-hemmet")
    if d_old < 3000:
        fail("testruttan är inte tillräckligt långt från gamla hemmet")

    pid_5770_before = mavproxy_5770_pid()
    print(f"MAVProxy på 5770 före test: PID {pid_5770_before}")

    req = urllib.request.Request(BASE + "/")
    with urllib.request.urlopen(req, timeout=10) as resp:
        html = resp.read().decode("utf-8", "replace")
        if resp.status != 200 or "Sätt startpunkt" not in html or "riktig farkost" not in html:
            fail("startsidan saknar startpunktsverktyg eller sim-only-varning")
        print("OK: sidan laddas, med 'Sätt startpunkt' och sim-only-varning")

    # Automatiskt hem nära rutten ska gå igenom preflight.
    auto = json.loads(json.dumps(FAR_LINE))
    auto["home"] = {"source": "auto"}
    code, plan = http("POST", "/api/plan", {"route": auto})
    if code != 200:
        fail(f"auto-home /api/plan {code}: {plan}")
    if not plan.get("preflight_ok"):
        fail(f"automatiskt hem borde klara preflight: {plan.get('preflight')}")
    if plan.get("home", {}).get("source") != "auto":
        fail(f"förväntade source=auto, fick {plan.get('home')}")
    d_auto = distance_m(plan["home"]["lat"], plan["home"]["lon"], FAR_LINE["poles"][0]["lat"], FAR_LINE["poles"][0]["lon"])
    if d_auto > 150:
        fail(f"auto-hem {d_auto:.0f} m från första stolpen, för långt")
    print(f"OK: automatiskt hem {plan['home']['lat']:.6f},{plan['home']['lon']:.6f} ({d_auto:.0f} m från stolpe 1), preflight OK")

    # Samma stolpar men hem kvar på gamla SITL-positionen ska falla, med kort text.
    bad = json.loads(json.dumps(FAR_LINE))
    bad["home"] = {"lat": OLD_HOME[0], "lon": OLD_HOME[1], "source": "user", "set": True}
    code, payload = http("POST", "/api/plan", {"route": bad})
    if code != 200:
        fail(f"old-home plan {code}")
    if payload.get("preflight_ok"):
        fail("preflight borde underkännas med hem 4 km bort")
    shorts = [c.get("short") or c.get("detail") for c in payload["preflight"]["checks"] if not c["ok"]]
    if not any("Avstånd från hem: längst" in s and "max 400 m" in s for s in shorts):
        fail(f"saknar kondenserad avståndstext: {shorts}")
    if any("spår 1" in s and "spår 2" in s for s in shorts):
        fail(f"feltexten listar fortfarande varje punkt: {shorts}")
    print("OK: hem kvar i Skellefteå ger kort fel: " + " | ".join(shorts))

    # Export med valt hem nära rutten.
    code, plan = http("POST", "/api/plan", {"route": FAR_LINE})
    if code != 200 or not plan.get("preflight_ok"):
        fail(f"user-home preflight fail: {plan.get('preflight')}")
    print(f"OK: valt hem nära rutten, {len(plan.get('points') or [])} fotopunkter, "
          f"{plan['battery']['total_mah']:.0f} mAh")

    code, exported = http("POST", "/api/export", {"route": FAR_LINE, "name": "v1-far-ledning"})
    if code != 200 or not exported.get("ok"):
        fail(f"export misslyckades: {code} {exported}")
    doc = exported["plan"]
    errs = validate_qgc_plan(doc)
    if errs:
        fail("ogiltig .plan: " + "; ".join(errs))
    home_pos = doc["mission"]["plannedHomePosition"]
    if abs(home_pos[0] - FAR_HOME["lat"]) > 1e-5 or abs(home_pos[1] - FAR_HOME["lon"]) > 1e-5:
        fail(f"plannedHomePosition {home_pos} matchar inte valt hem")
    center = doc["geoFence"]["circles"][0]["center"]
    if abs(center[0] - FAR_HOME["lat"]) > 1e-5 or abs(center[1] - FAR_HOME["lon"]) > 1e-5:
        fail(f"geofence-centrum {center} matchar inte valt hem")
    wpl = exported["waypoints"]
    first = [ln for ln in wpl.splitlines() if ln and not ln.startswith("QGC")][0].split("\t")
    # index current frame command p1 p2 p3 p4 lat lon alt auto
    wlat, wlon = float(first[8]), float(first[9])
    if abs(wlat - FAR_HOME["lat"]) > 1e-5 or abs(wlon - FAR_HOME["lon"]) > 1e-5:
        fail(f".waypoints item 0 är {wlat},{wlon}, inte hem")
    print(f"OK: export inkluderar hem i .plan och .waypoints ({exported['plan_path']})")

    # Simulera: SITL ska flyttas, sedan landa.
    code, started = http("POST", "/api/simulate", {"route": FAR_LINE, "wait_qgc": 5})
    if code != 200 or not started.get("ok"):
        fail(f"simulate startade inte: {code} {started}")
    print("OK: simulering startad, väntar på nytt hem och landning ...")

    t0 = time.time()
    last = ""
    saw_near_home_before_takeoff = False
    landed = False
    while time.time() - t0 < 420:
        time.sleep(1.5)
        _, tel = http("GET", "/api/telemetry")
        t = tel.get("telemetry") or {}
        job = t.get("job") or {}
        line = (
            f"t={time.time()-t0:5.0f}s stage={job.get('stage')} state={job.get('state')} "
            f"mode={t.get('mode')} alt={t.get('alt_m')} batt={t.get('battery_pct')} "
            f"armed={t.get('armed')} lat={t.get('lat')} lon={t.get('lon')}"
        )
        if line != last:
            print("  " + line)
            last = line
        if job.get("state") == "error":
            fail(f"simulering fel: {job}")
        lat, lon, alt = t.get("lat"), t.get("lon"), t.get("alt_m")
        if (
            not saw_near_home_before_takeoff
            and t.get("connected")
            and isinstance(lat, (int, float))
            and isinstance(lon, (int, float))
            and (alt is None or alt < 3)
            and not t.get("armed")
            and job.get("state") in ("wait_gps", "uploading", "waiting_qgc", "arming", "starting")
        ):
            d = distance_m(lat, lon, FAR_HOME["lat"], FAR_HOME["lon"])
            d_old_now = distance_m(lat, lon, OLD_HOME[0], OLD_HOME[1])
            if d <= 40 and d_old_now > 3000:
                saw_near_home_before_takeoff = True
                print(f"OK: SITL står vid nytt hem före start ({d:.1f} m ifrån, {d_old_now:.0f} m från gamla)")
        if job.get("state") == "landed":
            landed = True
            break
    if not saw_near_home_before_takeoff:
        fail("såg inte SITL vid det nya hemmet före start")
    if not landed:
        fail("landet inte inom 420 s")
    print(f"OK: landad efter {time.time()-t0:.0f} s")

    # QGC-porten 5770 ska fortfarande lyssna (samma MAVProxy).
    pid_after = mavproxy_5770_pid()
    if not pid_after:
        fail("ingen lyssnare på TCP 5770 efter flygningen")
    if pid_5770_before and pid_after != pid_5770_before:
        fail(f"MAVProxy-PID ändrades {pid_5770_before} → {pid_after} (skulle lämnas orörd)")
    print(f"OK: TCP 5770 lyssnar, MAVProxy PID {pid_after} oförändrad")

    print("=== ALLA TEST GODKÄNDA ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
