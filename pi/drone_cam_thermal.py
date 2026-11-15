#!/usr/bin/env python3
"""SO1V6 inspection camera: MAVLink geotagged stills every N meters."""
from __future__ import annotations

import argparse
import math
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from gpiozero import LED
from pymavlink import mavutil

try:
    import piexif
except ImportError:
    piexif = None

SERIAL = "/dev/serial0"
BAUD = 115200
OUT_DIR = Path.home() / "bilder"
DISTANCE_M = 5.0
STATUS_GPIO = 17
CAMERA_GPIO = 27
MIN_GPS_FIX = 2  # 2=2D, 3=3D
TEMP_WARN_C = 70.0   # logga varning
TEMP_PAUSE_C = 75.0  # skippa bild, vänta
TEMP_HOT_C = 80.0    # längre paus (firmware throttlar ~80–85)
TEMP_CHECK_S = 10.0


def haversine_m(lat1, lon1, lat2, lon2) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def to_deg_exif(value: float, ref_pos: str, ref_neg: str):
    ref = ref_pos if value >= 0 else ref_neg
    value = abs(value)
    deg = int(value)
    minutes_f = (value - deg) * 60
    minutes = int(minutes_f)
    seconds = round((minutes_f - minutes) * 60 * 100)
    return ((deg, 1), (minutes, 1), (seconds, 100)), ref


def geotag(path: Path, lat: float, lon: float, alt_m: float | None) -> None:
    if piexif is None:
        return
    lat_d, lat_r = to_deg_exif(lat, "N", "S")
    lon_d, lon_r = to_deg_exif(lon, "E", "W")
    gps = {
        piexif.GPSIFD.GPSLatitudeRef: lat_r,
        piexif.GPSIFD.GPSLatitude: lat_d,
        piexif.GPSIFD.GPSLongitudeRef: lon_r,
        piexif.GPSIFD.GPSLongitude: lon_d,
    }
    if alt_m is not None:
        alt_cm = int(abs(alt_m) * 100)
        gps[piexif.GPSIFD.GPSAltitudeRef] = 0 if alt_m >= 0 else 1
        gps[piexif.GPSIFD.GPSAltitude] = (alt_cm, 100)
    try:
        existing = piexif.load(str(path))
        existing["GPS"] = gps
        piexif.insert(piexif.dump(existing), str(path))
    except Exception:
        piexif.insert(piexif.dump({"GPS": gps}), str(path))


def capture(path: Path) -> None:
    cmd = [
        "rpicam-still", "-n", "-o", str(path),
        "--width", "4056", "--height", "3040", "-t", "400",
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def request_data(m) -> None:
    for stream in (
        mavutil.mavlink.MAV_DATA_STREAM_POSITION,
        mavutil.mavlink.MAV_DATA_STREAM_EXTENDED_STATUS,
        mavutil.mavlink.MAV_DATA_STREAM_EXTRA1,
    ):
        m.mav.request_data_stream_send(m.target_system, m.target_component, stream, 2, 1)


def valid_ll(lat: float, lon: float) -> bool:
    return abs(lat) > 0.01 or abs(lon) > 0.01


def cpu_temp_c() -> float | None:
    """SoC-temp i °C, eller None om avläsning misslyckas."""
    try:
        raw = Path("/sys/class/thermal/thermal_zone0/temp").read_text().strip()
        return int(raw) / 1000.0
    except Exception:
        pass
    try:
        out = subprocess.check_output(["vcgencmd", "measure_temp"], text=True).strip()
        # temp=40.8'C
        return float(out.split("=")[1].split("'")[0])
    except Exception:
        return None


def thermal_ok_for_shot(status: LED) -> bool:
    """False om för varm — blinkar status-LED och pausar."""
    t = cpu_temp_c()
    if t is None:
        return True
    if t >= TEMP_HOT_C:
        print(f"HETT: {t:.1f}°C — pausar 30 s (ingen bild)", flush=True)
        for _ in range(60):
            status.toggle()
            time.sleep(0.5)
        status.on()
        return False
    if t >= TEMP_PAUSE_C:
        print(f"Varm: {t:.1f}°C — skippar bild, väntar 10 s", flush=True)
        for _ in range(40):
            status.toggle()
            time.sleep(0.25)
        status.on()
        return False
    if t >= TEMP_WARN_C:
        print(f"Temp-varning: {t:.1f}°C", flush=True)
    return True


def read_gps(m, timeout=1.0):
    """Return (lat, lon, alt_m, fix_type) or None. Prefer GPS_RAW_INT."""
    deadline = time.time() + timeout
    best = None
    while time.time() < deadline:
        msg = m.recv_match(type=["GPS_RAW_INT", "GLOBAL_POSITION_INT"], blocking=True, timeout=0.3)
        if msg is None:
            continue
        if msg.get_type() == "GPS_RAW_INT":
            lat, lon = msg.lat / 1e7, msg.lon / 1e7
            if msg.fix_type >= MIN_GPS_FIX and valid_ll(lat, lon):
                return lat, lon, msg.alt / 1000.0, int(msg.fix_type)
            best = None
        else:
            lat, lon = msg.lat / 1e7, msg.lon / 1e7
            if valid_ll(lat, lon):
                best = (lat, lon, msg.relative_alt / 1000.0, 3)
    return best


def wait_heartbeat(m, status: LED, timeout=30) -> bool:
    t0 = time.time()
    while time.time() - t0 < timeout:
        status.toggle()
        msg = m.recv_match(type="HEARTBEAT", blocking=False)
        if msg and msg.get_srcSystem() != 0:
            m.target_system = msg.get_srcSystem()
            m.target_component = msg.get_srcComponent()
            return True
        time.sleep(0.15)
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="Ta en bild och avsluta")
    ap.add_argument("--distance", type=float, default=DISTANCE_M)
    ap.add_argument("--allow-no-gps", action="store_true", help="Tillåt bild utan GPS-fix")
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    status = LED(STATUS_GPIO)
    cam_led = LED(CAMERA_GPIO)
    status.off()
    cam_led.off()

    print("Ansluter MAVLink…", flush=True)
    m = mavutil.mavlink_connection(SERIAL, baud=BAUD)
    if not wait_heartbeat(m, status):
        print("FAIL: ingen heartbeat", flush=True)
        status.off()
        return 1
    print(f"Heartbeat OK system={m.target_system}", flush=True)
    request_data(m)

    last = None
    print("Väntar GPS-fix…", flush=True)
    if args.once and args.allow_no_gps:
        deadline = time.time() + 8
        while time.time() < deadline:
            status.toggle()
            gps = read_gps(m, timeout=0.5)
            if gps:
                last = (gps[0], gps[1])
                print(f"GPS OK fix={gps[3]} lat={gps[0]:.6f} lon={gps[1]:.6f}", flush=True)
                break
        if last is None:
            print("Varning: ingen GPS-fix, fortsätter ändå", flush=True)
    else:
        while True:
            status.toggle()
            gps = read_gps(m, timeout=0.5)
            if gps:
                last = (gps[0], gps[1])
                print(f"GPS OK fix={gps[3]} lat={gps[0]:.6f} lon={gps[1]:.6f}", flush=True)
                break
            if args.once:
                print("FAIL: ingen GPS-fix", flush=True)
                status.off()
                return 2
            # normal mode: wait forever

    status.on()
    count = 0

    def shoot(lat, lon, alt):
        nonlocal count
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        path = OUT_DIR / f"insp_{ts}_{count:04d}.jpg"
        cam_led.on()
        try:
            capture(path)
            if lat is not None and lon is not None and valid_ll(lat, lon):
                geotag(path, lat, lon, alt)
            count += 1
            print(f"Bild {count}: {path.name} lat={lat} lon={lon}", flush=True)
        finally:
            time.sleep(0.15)
            cam_led.off()

    t0 = cpu_temp_c()
    if t0 is not None:
        print(f"SoC-temp: {t0:.1f}°C", flush=True)

    if args.once:
        if not thermal_ok_for_shot(status):
            print("FAIL: för varmt för bild", flush=True)
            return 4
        gps = read_gps(m, timeout=2.0)
        if gps:
            shoot(gps[0], gps[1], gps[2])
        elif args.allow_no_gps:
            shoot(None, None, None)
        else:
            print("FAIL: ingen GPS vid --once", flush=True)
            return 3
        return 0

    print(f"Kör: bild var {args.distance} m → {OUT_DIR}", flush=True)
    while True:
        gps = read_gps(m, timeout=1.0)
        if not gps:
            # lose fix: blink
            status.blink(on_time=0.25, off_time=0.25, background=True)
            continue
        try:
            status.on()
        except Exception:
            pass
        lat, lon, alt, _fix = gps
        if last is None:
            last = (lat, lon)
            continue
        if haversine_m(last[0], last[1], lat, lon) >= args.distance:
            if not thermal_ok_for_shot(status):
                # behåll last så nästa bild tas när det svalnat + flyttats
                continue
            shoot(lat, lon, alt)
            last = (lat, lon)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Stoppad", flush=True)
        raise SystemExit(0)
