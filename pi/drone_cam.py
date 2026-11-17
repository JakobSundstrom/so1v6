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
    "HEARTBEAT",
    "GPS_RAW_INT",
    "STATUSTEXT",
    "ATTITUDE",
    "GLOBAL_POSITION_INT",
    "VFR_HUD",
]
SIDECAR_VERSION = 2
NAV_MAX_AGE_S = 3.0
PHOTO_MIN_FIX = 3
ENV_DISTANCE = "SO1V6_PHOTO_DISTANCE_M"
ENV_BENCH = "SO1V6_BENCH"
ENV_INTERVAL = "SO1V6_PHOTO_INTERVAL_S"
ENV_ALLOW_NO_GPS = "SO1V6_ALLOW_NO_GPS"
FLIGHT_DIR_FMT = "%Y-%m-%d_%H%M%S"

# ArduCopter custom_mode (MAV_AUTOPILOT_ARDUPILOTMEGA).
COPTER_MODES = {
    0: "STABILIZE",
    1: "ACRO",
    2: "ALT_HOLD",
    3: "AUTO",
    4: "GUIDED",
    5: "LOITER",
    6: "RTL",
    7: "CIRCLE",
    9: "LAND",
    11: "DRIFT",
    13: "SPORT",
    14: "FLIP",
    15: "AUTOTUNE",
    16: "POSHOLD",
    17: "BRAKE",
    18: "THROW",
    19: "AVOID_ADSB",
    20: "GUIDED_NOGPS",
    21: "SMART_RTL",
    22: "FLOWHOLD",
    23: "FOLLOW",
    24: "ZIGZAG",
    25: "SYSTEMID",
    26: "AUTOROTATE",
    27: "AUTO_RTL",
}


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
    quality = valid_ll(lat, lon) and sats >= 4 and eph < 9000
    good = fix >= MIN_GPS_FIX and quality
    photo_ok = fix >= PHOTO_MIN_FIX and quality
    return {
        "lat": lat,
        "lon": lon,
        "alt_m": alt_m,
        "fix": fix,
        "sats": sats,
        "eph": eph,
        "good": good,
        "photo_ok": photo_ok,
    }



def copter_mode_name(custom_mode) -> str | None:
    if custom_mode is None:
        return None
    try:
        mode = int(custom_mode)
    except (TypeError, ValueError):
        return None
    return COPTER_MODES.get(mode, f"mode_{mode}")


def is_armed(heartbeat) -> bool | None:
    if heartbeat is None:
        return None
    base = int(getattr(heartbeat, "base_mode", 0) or 0)
    flag = int(getattr(mavutil.mavlink, "MAV_MODE_FLAG_SAFETY_ARMED", 128))
    return bool(base & flag)


def accept_fc_heartbeat(msg, target_system=None) -> bool:
    """Hoppa över heartbeat från GCS eller andra system."""
    if msg.get_type() != "HEARTBEAT":
        return True
    typ = int(getattr(msg, "type", 0) or 0)
    if typ == int(getattr(mavutil.mavlink, "MAV_TYPE_GCS", 6)):
        return False
    if hasattr(msg, "get_srcSystem"):
        src = msg.get_srcSystem()
        if src and target_system is not None and src != target_system:
            return False
    return True


def alt_rel_m_from_gpi(gpi) -> float | None:
    if gpi is None:
        return None
    rel = getattr(gpi, "relative_alt", None)
    if rel is None:
        return None
    return float(rel) / 1000.0


def groundspeed_m_s(vfr=None, gpi=None) -> float | None:
    if vfr is not None:
        gs = getattr(vfr, "groundspeed", None)
        if gs is not None:
            return float(gs)
    if gpi is not None:
        vx = getattr(gpi, "vx", None)
        vy = getattr(gpi, "vy", None)
        if vx is not None and vy is not None:
            return math.hypot(float(vx), float(vy)) / 100.0
    return None


def _env_flag(name: str, env=None) -> bool:
    raw = str((env or os.environ).get(name, "")).strip().lower()
    return raw in {"1", "true", "yes", "ja", "on"}


def resolve_distance_m(cli_value=None, env=None) -> float:
    if cli_value is not None:
        return float(cli_value)
    env = env or os.environ
    raw = env.get(ENV_DISTANCE)
    if raw:
        return float(raw)
    return float(DISTANCE_M)


def resolve_interval_s(cli_value=None, env=None) -> float:
    if cli_value is not None:
        return float(cli_value)
    env = env or os.environ
    raw = env.get(ENV_INTERVAL)
    if raw:
        return float(raw)
    return 5.0


def resolve_bench(cli_bench: bool = False, env=None) -> bool:
    return bool(cli_bench) or _env_flag(ENV_BENCH, env)


def resolve_allow_no_gps(cli_flag: bool = False, env=None) -> bool:
    return bool(cli_flag) or _env_flag(ENV_ALLOW_NO_GPS, env)


def may_auto_photo(*, armed: bool | None, fix: int | None, bench: bool, allow_no_gps: bool = False) -> bool:
    """Auto-foto kräver arm och 3D-fix, utom i bänk (--bench / SO1V6_BENCH)."""
    if not (bench or armed):
        return False
    if fix is not None and int(fix) >= PHOTO_MIN_FIX:
        return True
    return bool(bench and allow_no_gps)


class ArmWatch:
    """Första armed=True räknas som arm (tjänsten startade redan armed)."""

    def __init__(self):
        self.prev = None

    def step(self, armed: bool | None) -> str | None:
        if armed is None:
            return None
        ev = None
        if armed and self.prev is not True:
            ev = "arm"
        elif (not armed) and self.prev is True:
            ev = "disarm"
        self.prev = bool(armed)
        return ev


class FlightSession:
    """En mapp ~/bilder/<YYYY-MM-DD_HHMMSS>/ med flight.json. Rör inte gamla platta filer."""

    def __init__(self, out_dir: Path, clock=None):
        self.out_dir = Path(out_dir)
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self.path: Path | None = None
        self.meta: dict | None = None
        self.count = 0

    @property
    def is_open(self) -> bool:
        return bool(self.path is not None and self.meta and self.meta.get("open"))

    def open(self, mode: str | None = None, *, bench: bool = False) -> Path:
        if self.is_open:
            return self.path
        self.out_dir.mkdir(parents=True, exist_ok=True)
        stamp = self._clock().strftime(FLIGHT_DIR_FMT)
        path = self.out_dir / stamp
        n = 2
        while path.exists():
            path = self.out_dir / f"{stamp}_{n}"
            n += 1
        path.mkdir(parents=True, exist_ok=False)
        now = self._clock()
        self.path = path
        self.count = 0
        self.meta = {
            "version": 1,
            "start": now.isoformat(),
            "end": None,
            "count": 0,
            "mode": mode,
            "open": True,
            "bench": bench,
        }
        self._write()
        return path

    def set_mode(self, mode: str | None) -> None:
        if not self.is_open or mode is None:
            return
        if self.meta.get("mode") != mode:
            self.meta["mode"] = mode
            self._write()

    def add_photo(self) -> int:
        if not self.is_open:
            raise RuntimeError("ingen öppen flygning")
        self.count += 1
        self.meta["count"] = self.count
        self._write()
        return self.count

    def close(self, mode: str | None = None) -> dict | None:
        if not self.is_open:
            return self.meta
        if mode is not None:
            self.meta["mode"] = mode
        self.meta["end"] = self._clock().isoformat()
        self.meta["count"] = self.count
        self.meta["open"] = False
        self._write()
        self.path = None
        return self.meta

    def _write(self) -> None:
        dest = self.path / "flight.json"
        tmp = dest.with_name("flight.json.tmp")
        tmp.write_text(json.dumps(self.meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, dest)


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
        self._hb = None
        self._hb_t = None
        self.armed = None
        self.flight_mode = None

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
        elif typ == "HEARTBEAT":
            self._hb = msg
            self._hb_t = t
            self.armed = is_armed(msg)
            self.flight_mode = copter_mode_name(getattr(msg, "custom_mode", None))
        return typ

    def snapshot(self, max_age_s: float = NAV_MAX_AGE_S) -> dict:
        gps = self._gps if self._fresh(self._gps_t, max_age_s) else None
        att = self._att if self._fresh(self._att_t, max_age_s) else None
        gpi = self._gpi if self._fresh(self._gpi_t, max_age_s) else None
        vfr = self._vfr if self._fresh(self._vfr_t, max_age_s) else None
        roll, pitch, yaw = attitude_deg(att)
        hb = self._hb if self._fresh(self._hb_t, max_age_s) else None
        snap = {
            "lat": None,
            "lon": None,
            "alt_m": None,
            "fix": None,
            "sats": None,
            "eph": None,
            "good": False,
            "photo_ok": False,
            "kurs_deg": kurs_from_messages(gpi=gpi, vfr=vfr, attitude=att),
            "roll_deg": roll,
            "pitch_deg": pitch,
            "yaw_deg": yaw,
            "armed": is_armed(hb) if hb is not None else self.armed,
            "flight_mode": copter_mode_name(getattr(hb, "custom_mode", None)) if hb is not None else self.flight_mode,
            "alt_rel_m": alt_rel_m_from_gpi(gpi),
            "groundspeed_m_s": groundspeed_m_s(vfr=vfr, gpi=gpi),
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
    armed=None,
    flight_mode=None,
    alt_rel_m=None,
    groundspeed_m_s=None,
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
        "armed": None if armed is None else bool(armed),
        "flight_mode": flight_mode,
        "alt_rel_m": _round(alt_rel_m, 2),
        "groundspeed_m_s": _round(groundspeed_m_s, 2),
        "anmarkning": (
            "kurs_deg är farkostens kurs (0=norr, medurs), "
            "inte kamerans sidoriktning (cirka 30° åt sidan). "
            "alt_rel_m är relativ höjd, groundspeed_m_s markhastighet."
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


def read_gps(m, timeout=1.0, min_fix: int = MIN_GPS_FIX):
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
        # Kräv min_fix (auto-foto: 3), rimliga koordinater, minst 4 satelliter, ej ogiltig HDOP
        if fix < min_fix or not valid_ll(lat, lon):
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
    ap.add_argument(
        "--distance",
        type=float,
        default=None,
        help="Avstånd mellan auto-foton i meter (standard 5, eller SO1V6_PHOTO_DISTANCE_M)",
    )
    ap.add_argument(
        "--interval",
        type=float,
        default=None,
        help="Sekunder mellan bänkfoton utan GPS (standard 5, eller SO1V6_PHOTO_INTERVAL_S)",
    )
    ap.add_argument("--allow-no-gps", action="store_true", help="Tillåt bild utan GPS-fix")
    ap.add_argument(
        "--bench",
        action="store_true",
        help="Bänk: auto-foto även olarmad (också SO1V6_BENCH=1). Kräver fortfarande 3D-fix om inte --allow-no-gps.",
    )
    ap.add_argument(
        "--auto-photo",
        action="store_true",
        help="Ta geotaggad bild var --distance meter när farkosten är armed och fix>=3",
    )
    args = ap.parse_args()
    bench = resolve_bench(args.bench)
    allow_no_gps = resolve_allow_no_gps(args.allow_no_gps)
    distance = resolve_distance_m(args.distance)
    interval = resolve_interval_s(args.interval)

    if LED is None:
        print("FAIL: gpiozero saknas", flush=True)
        return 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    status = NullLED()  # GPIO17 styrs av status_led.py
    cam_led = LED(CAMERA_GPIO)
    status.off()
    cam_led.off()
    nav = NavState()
    session = FlightSession(OUT_DIR)
    watch = ArmWatch()

    print("Ansluter MAVLink…", flush=True)
    m = mavutil.mavlink_connection(SERIAL, baud=BAUD)
    if not wait_heartbeat(m, status):
        print("FAIL: ingen heartbeat", flush=True)
        status.off()
        return 1
    print(f"Heartbeat OK system={m.target_system}", flush=True)
    request_data(m)

    def on_message(msg) -> str:
        typ = msg.get_type()
        if typ == "HEARTBEAT" and not accept_fc_heartbeat(msg, m.target_system):
            return typ
        return nav.update(msg)

    last = None
    print("Väntar GPS-fix…", flush=True)
    if allow_no_gps:
        # Inomhus/bänk: vänta max 8 s på fix, fortsätt sedan ändå (även utan --once)
        deadline = time.time() + 8
        while time.time() < deadline:
            status.toggle()
            gps = read_gps(m, timeout=0.5, min_fix=PHOTO_MIN_FIX)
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
                continue
            typ = on_message(msg)
            if typ == "STATUSTEXT":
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
            parsed = parse_gps_raw(msg)
            if parsed["photo_ok"]:
                last = (parsed["lat"], parsed["lon"])
                print(f"GPS OK fix={parsed['fix']} lat={parsed['lat']:.6f} lon={parsed['lon']:.6f}", flush=True)
                break

    status.on()

    def shoot(snap: dict) -> bool:
        if not session.is_open:
            print("Hoppar bild: ingen öppen flygning", flush=True)
            return False
        taken = datetime.now(timezone.utc)
        ts = taken.strftime("%Y%m%d_%H%M%S")
        path = session.path / f"insp_{ts}_{session.count:04d}.jpg"
        lat, lon, alt = snap.get("lat"), snap.get("lon"), snap.get("alt_m")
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
                    armed=snap.get("armed"),
                    flight_mode=snap.get("flight_mode"),
                    alt_rel_m=snap.get("alt_rel_m"),
                    groundspeed_m_s=snap.get("groundspeed_m_s"),
                ),
            )
            n = session.add_photo()
            print(f"Bild {n}: {path} lat={lat} lon={lon}", flush=True)
            return True
        finally:
            cam_led.off()

    def apply_arm_events() -> None:
        ev = watch.step(nav.armed)
        if ev == "arm" and not bench:
            session.open(nav.flight_mode, bench=False)
            nonlocal_reset()
            print(f"Arm: ny flygning {session.path} läge={nav.flight_mode}", flush=True)
        elif ev == "disarm" and not bench:
            print(f"Disarm: stänger {session.path} antal={session.count}", flush=True)
            session.close(nav.flight_mode)
            nonlocal_reset()
        if session.is_open:
            session.set_mode(nav.flight_mode)

    last_holder = {"last": last, "shot_t": 0.0}

    def nonlocal_reset() -> None:
        last_holder["last"] = None

    t0 = cpu_temp_c()
    if t0 is not None:
        print(f"SoC-temp: {t0:.1f}°C", flush=True)

    try:
        if args.once:
            if not thermal_ok_for_shot(status):
                print("FAIL: för varmt för bild", flush=True)
                return 4
            session.open(nav.flight_mode, bench=bench or not nav.armed)
            gps = read_gps(m, timeout=2.0, min_fix=PHOTO_MIN_FIX)
            if gps:
                snap = nav.snapshot()
                snap.update({"lat": gps[0], "lon": gps[1], "alt_m": gps[2], "fix": gps[3], "good": True, "photo_ok": gps[3] >= PHOTO_MIN_FIX})
                shoot(snap)
            elif allow_no_gps:
                shoot(nav.snapshot())
            else:
                print("FAIL: ingen GPS vid --once", flush=True)
                return 3
            session.close(nav.flight_mode)
            return 0

        def poll_and_print(timeout=1.0):
            """Return 3D-fix-tuple or None; skriv POS ~1 Hz. Uppdaterar nav inklusive arm."""
            deadline = time.time() + timeout
            printed = False
            photo = None
            while time.time() < deadline:
                msg = m.recv_match(type=NAV_MSG_TYPES, blocking=True, timeout=0.3)
                if msg is None:
                    continue
                typ = on_message(msg)
                if typ == "STATUSTEXT":
                    sev = int(getattr(msg, "severity", 0))
                    text_s = msg.text if isinstance(msg.text, str) else bytes(msg.text).decode("utf-8", "replace")
                    text_s = text_s.rstrip("\x00").strip()
                    if sev <= 4:
                        print(f"FC sev={sev}: {text_s}", flush=True)
                    continue
                if typ != "GPS_RAW_INT":
                    continue
                write_gps_state(msg)
                if not printed:
                    print(format_gps_line(msg), flush=True)
                    printed = True
                parsed = parse_gps_raw(msg)
                if parsed["photo_ok"]:
                    photo = (parsed["lat"], parsed["lon"], parsed["alt_m"], parsed["fix"])
            return photo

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

        if bench:
            session.open(nav.flight_mode or "bench", bench=True)
            print(
                f"Bänk: auto-foto utan arm-krav, mapp {session.path}. "
                f"Avsluta med Ctrl-C och starta tjänsten utan --bench efteråt.",
                flush=True,
            )
        print(
            f"Kör: bild var {distance} m när armed och fix>={PHOTO_MIN_FIX}"
            f"{' (bänk: arm krävs inte)' if bench else ''} → underkataloger i {OUT_DIR}",
            flush=True,
        )
        print("Live POS/FC-text → stdout (tail loggen från Mac)", flush=True)
        while True:
            gps = poll_and_print(1.0)
            apply_arm_events()
            if gps:
                try:
                    status.on()
                except Exception:
                    pass
            else:
                status.blink(on_time=0.25, off_time=0.25, background=True)

            if not session.is_open:
                continue
            snap = nav.snapshot()
            fix = snap.get("fix") if snap.get("photo_ok") else (gps[3] if gps else None)
            if gps:
                fix = gps[3]
            if not may_auto_photo(armed=nav.armed, fix=fix, bench=bench, allow_no_gps=allow_no_gps):
                continue
            if gps:
                lat, lon, alt, _fix = gps
                last = last_holder["last"]
                if last is None:
                    last_holder["last"] = (lat, lon)
                    continue
                if haversine_m(last[0], last[1], lat, lon) >= distance:
                    if not thermal_ok_for_shot(status):
                        continue
                    snap.update({"lat": lat, "lon": lon, "alt_m": alt, "fix": _fix, "good": True, "photo_ok": True})
                    if shoot(snap):
                        last_holder["last"] = (lat, lon)
            elif bench and allow_no_gps:
                now = time.time()
                if now - last_holder["shot_t"] >= interval:
                    if not thermal_ok_for_shot(status):
                        continue
                    if shoot(nav.snapshot()):
                        last_holder["shot_t"] = now
    finally:
        if session.is_open:
            session.close(nav.flight_mode)
            print(f"Stängde flygning vid avslut, antal={session.count}", flush=True)



if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Stoppad", flush=True)
        raise SystemExit(0)
