#!/usr/bin/env python3
"""SO1V6 inspection camera: MAVLink geotagged stills every N meters."""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import os
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    from gpiozero import LED
except ImportError:  # saknas på boxen; på Pi:n finns paketet
    LED = None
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
    # --immediate: ingen preview-/AF-väntan; manual AF = ingen fokussökning
    cmd = [
        "rpicam-still",
        "-n",
        "--immediate",
        "--autofocus-mode", "manual",
        "--autofocus-on-capture", "0",
        "--width", "4056",
        "--height", "3040",
        "-o", str(path),
        "-t", "1",
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def camera_led_blink(cam_led: LED, flashes: int = 3, on_s: float = 0.06, off_s: float = 0.06) -> None:
    """Snabb blink på röd kamera-LED (GPIO27)."""
    for i in range(flashes):
        cam_led.on()
        time.sleep(on_s)
        cam_led.off()
        if i + 1 < flashes:
            time.sleep(off_s)


def request_data(m) -> None:
    for stream in (
        mavutil.mavlink.MAV_DATA_STREAM_POSITION,
        mavutil.mavlink.MAV_DATA_STREAM_EXTENDED_STATUS,
        mavutil.mavlink.MAV_DATA_STREAM_EXTRA1,
    ):
        m.mav.request_data_stream_send(m.target_system, m.target_component, stream, 2, 1)


def valid_ll(lat: float, lon: float) -> bool:
    return abs(lat) > 0.01 or abs(lon) > 0.01


NAV_MSG_TYPES = [
    "GPS_RAW_INT",
    "STATUSTEXT",
    "ATTITUDE",
    "GLOBAL_POSITION_INT",
    "VFR_HUD",
]
SIDECAR_VERSION = 1
NAV_MAX_AGE_S = 3.0


def deg360(value: float) -> float:
    return value % 360.0


def yaw_rad_to_deg(yaw: float) -> float:
    return deg360(math.degrees(yaw))


def kurs_from_messages(gpi=None, vfr=None, attitude=None) -> float | None:
    """Farkostens kurs i grader, 0 = norr, medurs.

    Prioritet: GLOBAL_POSITION_INT.hdg, sedan VFR_HUD.heading, sedan ATTITUDE.yaw.
    Kameran sitter cirka 30° åt sidan, så det här är inte blickriktningen.
    """
    if gpi is not None:
        hdg = int(getattr(gpi, "hdg", 65535) or 65535)
        if hdg != 65535:
            return deg360(hdg / 100.0)
    if vfr is not None:
        heading = getattr(vfr, "heading", None)
        if heading is not None:
            return deg360(float(heading))
    if attitude is not None:
        yaw = getattr(attitude, "yaw", None)
        if yaw is not None:
            return yaw_rad_to_deg(float(yaw))
    return None


def attitude_deg(attitude) -> tuple[float | None, float | None, float | None]:
    if attitude is None:
        return None, None, None
    roll = getattr(attitude, "roll", None)
    pitch = getattr(attitude, "pitch", None)
    yaw = getattr(attitude, "yaw", None)
    return (
        math.degrees(float(roll)) if roll is not None else None,
        math.degrees(float(pitch)) if pitch is not None else None,
        yaw_rad_to_deg(float(yaw)) if yaw is not None else None,
    )


def parse_gps_raw(msg) -> dict:
    lat, lon = msg.lat / 1e7, msg.lon / 1e7
    fix = int(msg.fix_type)
    sats = int(getattr(msg, "satellites_visible", 0) or 0)
    eph = int(getattr(msg, "eph", 9999) or 9999)
    alt_m = msg.alt / 1000.0
    good = fix >= MIN_GPS_FIX and valid_ll(lat, lon) and sats >= 4 and eph < 9000
    return {
        "lat": lat,
        "lon": lon,
        "alt_m": alt_m,
        "fix": fix,
        "sats": sats,
        "eph": eph,
        "good": good,
    }


class NavState:
    """Senaste GPS- och attitydmeddelanden, för sidecar vid bild."""

    def __init__(self, now=None):
        self._now = now or time.time
        self._gps = None
        self._gps_t = None
        self._att = None
        self._att_t = None
        self._gpi = None
        self._gpi_t = None
        self._vfr = None
        self._vfr_t = None

    def _fresh(self, ts, max_age_s: float = NAV_MAX_AGE_S) -> bool:
        return ts is not None and (self._now() - ts) <= max_age_s

    def update(self, msg) -> str:
        typ = msg.get_type()
        t = self._now()
        if typ == "GPS_RAW_INT":
            self._gps = parse_gps_raw(msg)
            self._gps_t = t
        elif typ == "ATTITUDE":
            self._att = msg
            self._att_t = t
        elif typ == "GLOBAL_POSITION_INT":
            self._gpi = msg
            self._gpi_t = t
        elif typ == "VFR_HUD":
            self._vfr = msg
            self._vfr_t = t
        return typ

    def snapshot(self, max_age_s: float = NAV_MAX_AGE_S) -> dict:
        gps = self._gps if self._fresh(self._gps_t, max_age_s) else None
        att = self._att if self._fresh(self._att_t, max_age_s) else None
        gpi = self._gpi if self._fresh(self._gpi_t, max_age_s) else None
        vfr = self._vfr if self._fresh(self._vfr_t, max_age_s) else None
        roll, pitch, yaw = attitude_deg(att)
        snap = {
            "lat": None,
            "lon": None,
            "alt_m": None,
            "fix": None,
            "sats": None,
            "eph": None,
            "good": False,
            "kurs_deg": kurs_from_messages(gpi=gpi, vfr=vfr, attitude=att),
            "roll_deg": roll,
            "pitch_deg": pitch,
            "yaw_deg": yaw,
        }
        if gps:
            snap.update(gps)
        return snap


def sidecar_path(jpg: Path) -> Path:
    return jpg.with_suffix(".json")


def _round(value, nd: int):
    if value is None:
        return None
    if isinstance(value, float):
        return round(value, nd)
    return value


def build_sidecar(
    *,
    fil: str,
    utc,
    lat,
    lon,
    alt_m,
    fix=None,
    sats=None,
    eph=None,
    kurs_deg=None,
    roll_deg=None,
    pitch_deg=None,
    yaw_deg=None,
    soc_temp_c=None,
) -> dict:
    if hasattr(utc, "isoformat"):
        utc_s = utc.isoformat()
    else:
        utc_s = str(utc)
    return {
        "version": SIDECAR_VERSION,
        "fil": fil,
        "utc": utc_s,
        "lat": _round(lat, 7),
        "lon": _round(lon, 7),
        "alt_m": _round(alt_m, 2),
        "fix": fix,
        "sats": sats,
        "eph": eph,
        "kurs_deg": _round(kurs_deg, 1),
        "roll_deg": _round(roll_deg, 2),
        "pitch_deg": _round(pitch_deg, 2),
        "yaw_deg": _round(yaw_deg, 1),
        "soc_temp_c": _round(soc_temp_c, 1),
        "anmarkning": (
            "kurs_deg är farkostens kurs (0=norr, medurs), "
            "inte kamerans sidoriktning (cirka 30° åt sidan)."
        ),
    }


def write_sidecar(jpg_path: Path, payload: dict) -> Path:
    """Skriv <samma stam>.json atomärt bredvid JPEG-filen."""
    dest = sidecar_path(jpg_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, dest)
    return dest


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



def format_gps_line(msg) -> str:
    lat, lon = msg.lat / 1e7, msg.lon / 1e7
    fix = int(msg.fix_type)
    sats = int(getattr(msg, "satellites_visible", 0) or 0)
    eph = int(getattr(msg, "eph", 9999) or 9999)
    alt = msg.alt / 1000.0
    return (
        f"POS fix={fix} sats={sats} lat={lat:.7f} lon={lon:.7f} "
        f"alt={alt:.1f}m eph={eph}"
    )


def read_gps(m, timeout=1.0):
    """Return (lat, lon, alt_m, fix_type) or None. Endast GPS_RAW_INT med riktig fix."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        msg = m.recv_match(type="GPS_RAW_INT", blocking=True, timeout=0.3)
        if msg is None:
            continue
        lat, lon = msg.lat / 1e7, msg.lon / 1e7
        fix = int(msg.fix_type)
        sats = int(getattr(msg, "satellites_visible", 0) or 0)
        eph = int(getattr(msg, "eph", 9999) or 9999)
        # Kräv 2D/3D, rimliga koordinater, minst 4 satelliter, ej ogiltig HDOP
        if fix < MIN_GPS_FIX or not valid_ll(lat, lon):
            continue
        if sats < 4:
            continue
        if eph >= 9000:  # 9999 = okänd/ogiltig i många stacks
            continue
        return lat, lon, msg.alt / 1000.0, fix
    return None


class NullLED:
    """Grön status-LED ägs av status_led.py; här är den en no-op."""
    def on(self): pass
    def off(self): pass
    def toggle(self): pass
    def blink(self, *a, **k): pass


GPS_STATE_FILE = "/dev/shm/so1v6_gps"


def write_gps_state(msg) -> None:
    """Skriv GPS-läge till status_led.py: '<fix> <sats> <eph>' (fix 0 om dålig kvalitet)."""
    try:
        lat, lon = msg.lat / 1e7, msg.lon / 1e7
        fix = int(msg.fix_type)
        sats = int(getattr(msg, "satellites_visible", 0) or 0)
        eph = int(getattr(msg, "eph", 9999) or 9999)
        if not (valid_ll(lat, lon) and sats >= 4 and eph < 9000):
            fix = 0
        tmp = GPS_STATE_FILE + ".tmp"
        with open(tmp, "w") as f:
            f.write(f"{fix} {sats} {eph}\n")
        os.replace(tmp, GPS_STATE_FILE)
    except Exception:
        pass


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
    ap.add_argument(
        "--auto-photo",
        action="store_true",
        help="Ta geotaggad bild var --distance meter (av som standard)",
    )
    args = ap.parse_args()

    if LED is None:
        print("FAIL: gpiozero saknas", flush=True)
        return 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    status = NullLED()  # GPIO17 styrs av status_led.py
    cam_led = LED(CAMERA_GPIO)
    status.off()
    cam_led.off()
    nav = NavState()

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
        wait_start = time.time()
        while True:
            status.toggle()
            if args.once and time.time() - wait_start > 15:
                print("FAIL: ingen GPS-fix", flush=True)
                status.off()
                return 2
            msg = m.recv_match(type=NAV_MSG_TYPES, blocking=True, timeout=0.5)
            if msg is None:
                if args.once:
                    # keep trying briefly via read_gps path below
                    pass
                continue
            typ = nav.update(msg)
            if typ == "STATUSTEXT" or msg.get_type() == "STATUSTEXT":
                sev = int(getattr(msg, "severity", 0))
                text_s = msg.text if isinstance(msg.text, str) else bytes(msg.text).decode("utf-8", "replace")
                text_s = text_s.rstrip("\x00").strip()
                if sev <= 4:
                    print(f"FC sev={sev}: {text_s}", flush=True)
                continue
            if typ != "GPS_RAW_INT":
                continue
            write_gps_state(msg)
            print(format_gps_line(msg), flush=True)
            lat, lon = msg.lat / 1e7, msg.lon / 1e7
            fix = int(msg.fix_type)
            sats = int(getattr(msg, "satellites_visible", 0) or 0)
            eph = int(getattr(msg, "eph", 9999) or 9999)
            if fix >= MIN_GPS_FIX and valid_ll(lat, lon) and sats >= 4 and eph < 9000:
                last = (lat, lon)
                print(f"GPS OK fix={fix} lat={lat:.6f} lon={lon:.6f}", flush=True)
                break

    status.on()
    count = 0

    def shoot(snap: dict):
        nonlocal count
        taken = datetime.now(timezone.utc)
        ts = taken.strftime("%Y%m%d_%H%M%S")
        path = OUT_DIR / f"insp_{ts}_{count:04d}.jpg"
        lat, lon, alt = snap.get("lat"), snap.get("lon"), snap.get("alt_m")
        # Snabb blink bara, lyser inte under hela rpicam-still
        camera_led_blink(cam_led, flashes=1, on_s=0.12, off_s=0.0)
        try:
            capture(path)
            if lat is not None and lon is not None and valid_ll(lat, lon):
                geotag(path, lat, lon, alt)
            write_sidecar(
                path,
                build_sidecar(
                    fil=path.name,
                    utc=taken,
                    lat=lat,
                    lon=lon,
                    alt_m=alt,
                    fix=snap.get("fix"),
                    sats=snap.get("sats"),
                    eph=snap.get("eph"),
                    kurs_deg=snap.get("kurs_deg"),
                    roll_deg=snap.get("roll_deg"),
                    pitch_deg=snap.get("pitch_deg"),
                    yaw_deg=snap.get("yaw_deg"),
                    soc_temp_c=cpu_temp_c(),
                ),
            )
            count += 1
            print(f"Bild {count}: {path.name} lat={lat} lon={lon}", flush=True)
        finally:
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
            snap = nav.snapshot()
            snap.update({"lat": gps[0], "lon": gps[1], "alt_m": gps[2], "fix": gps[3], "good": True})
            shoot(snap)
        elif args.allow_no_gps:
            shoot(nav.snapshot())
        else:
            print("FAIL: ingen GPS vid --once", flush=True)
            return 3
        return 0

    def poll_and_print(timeout=1.0):
        """Return good gps tuple or None; always try to print raw POS ~1 Hz."""
        deadline = time.time() + timeout
        printed = False
        good = None
        while time.time() < deadline:
            msg = m.recv_match(type=NAV_MSG_TYPES, blocking=True, timeout=0.3)
            if msg is None:
                continue
            typ = nav.update(msg)
            if typ == "STATUSTEXT" or msg.get_type() == "STATUSTEXT":
                sev = int(getattr(msg, "severity", 0))
                text_s = msg.text if isinstance(msg.text, str) else bytes(msg.text).decode("utf-8", "replace")
                text_s = text_s.rstrip("\x00").strip()
                if sev <= 4:  # notice and worse
                    print(f"FC sev={sev}: {text_s}", flush=True)
                continue
            if typ != "GPS_RAW_INT":
                continue
            write_gps_state(msg)
            if not printed:
                print(format_gps_line(msg), flush=True)
                printed = True
            parsed = parse_gps_raw(msg)
            if parsed["good"]:
                good = (parsed["lat"], parsed["lon"], parsed["alt_m"], parsed["fix"])
        return good

    if not args.auto_photo:
        print("Standby: heartbeat/GPS-LED aktiv, auto-foto AV (starta med --auto-photo senare)", flush=True)
        print("Live POS/FC-text → stdout (tail loggen från Mac)", flush=True)
        while True:
            gps = poll_and_print(1.0)
            if not gps:
                status.blink(on_time=0.4, off_time=0.4, background=True)
                continue
            try:
                status.on()
            except Exception:
                pass
        return 0

    print(f"Kör: bild var {args.distance} m → {OUT_DIR}", flush=True)
    print("Live POS/FC-text → stdout (tail loggen från Mac)", flush=True)
    while True:
        gps = poll_and_print(1.0)
        if not gps:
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
                continue
            snap = nav.snapshot()
            snap.update({"lat": lat, "lon": lon, "alt_m": alt, "good": True})
            shoot(snap)
            last = (lat, lon)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Stoppad", flush=True)
        raise SystemExit(0)
