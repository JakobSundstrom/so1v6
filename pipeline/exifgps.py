"""Läs och skriv GPS-EXIF i JPEG, i samma form som pi/drone_cam.py."""
from __future__ import annotations

import struct
from pathlib import Path

from PIL import Image
from PIL.ExifTags import IFD


def _rat_to_float(value) -> float:
    if hasattr(value, "numerator"):
        return float(value.numerator) / float(value.denominator or 1)
    if isinstance(value, (tuple, list)) and len(value) == 2 and not isinstance(value[0], (tuple, list)):
        return float(value[0]) / float(value[1] or 1)
    return float(value)


def _ref_str(value) -> str:
    if isinstance(value, bytes):
        return value.decode("ascii", "replace").strip("\x00").strip()
    return str(value).strip()


def dms_to_deg(values, ref: str) -> float:
    deg = _rat_to_float(values[0])
    minutes = _rat_to_float(values[1])
    seconds = _rat_to_float(values[2])
    sign = -1.0 if ref.upper().startswith(("S", "W")) else 1.0
    return sign * (deg + minutes / 60.0 + seconds / 3600.0)


def deg_to_dms(value: float) -> tuple[tuple[int, int], tuple[int, int], tuple[int, int]]:
    """Samma avrundning som drone_cam.py ( tusendelars sekund * 100, alltså 0,01 s )."""
    value = abs(float(value))
    deg = int(value)
    min_f = (value - deg) * 60
    minutes = int(min_f)
    seconds = round((min_f - minutes) * 60 * 100)
    return (deg, 1), (minutes, 1), (seconds, 100)


def read_gps(path: Path) -> tuple[float, float, float | None] | None:
    """Returnera (lat, lon, alt_m) eller None om GPS-EXIF saknas."""
    try:
        img = Image.open(path)
        exif = img.getexif()
        if not exif:
            return None
        gps = exif.get_ifd(IFD.GPSInfo)
    except Exception:
        return None
    if not gps or 2 not in gps or 4 not in gps:
        return None
    try:
        lat = dms_to_deg(gps[2], _ref_str(gps.get(1, "N")))
        lon = dms_to_deg(gps[4], _ref_str(gps.get(3, "E")))
    except Exception:
        return None
    alt = None
    if 6 in gps:
        try:
            alt = _rat_to_float(gps[6])
            ref = gps.get(5, 0)
            if isinstance(ref, (bytes, bytearray)):
                ref = ref[0] if ref else 0
            if int(ref) == 1:
                alt = -alt
        except Exception:
            alt = None
    return lat, lon, alt


def _u16(n: int) -> bytes:
    return struct.pack("<H", n)


def _u32(n: int) -> bytes:
    return struct.pack("<I", n)


def build_exif_bytes(lat: float, lon: float, alt_m: float | None = None) -> bytes:
    """Bygg en EXIF-blob med GPS-fält, kompatibel med det drone_cam.py skriver via piexif."""
    entries: list[tuple[int, int, int, bytes]] = []

    def add(tag: int, typ: int, count: int, payload: bytes) -> None:
        entries.append((tag, typ, count, payload))

    add(1, 2, 2, b"N\x00" if lat >= 0 else b"S\x00")
    packed_lat = b"".join(struct.pack("<II", n, d) for n, d in deg_to_dms(lat))
    add(2, 5, 3, packed_lat)
    add(3, 2, 2, b"E\x00" if lon >= 0 else b"W\x00")
    packed_lon = b"".join(struct.pack("<II", n, d) for n, d in deg_to_dms(lon))
    add(4, 5, 3, packed_lon)
    if alt_m is not None:
        add(5, 1, 1, bytes([0 if alt_m >= 0 else 1]))
        alt_cm = int(abs(alt_m) * 100)
        add(6, 5, 1, struct.pack("<II", alt_cm, 100))

    def build_ifd(items: list[tuple[int, int, int, bytes]], start: int) -> bytes:
        n = len(items)
        dir_size = 2 + 12 * n + 4
        data_cur = start + dir_size
        data = b""
        recs = b""
        for tag, typ, count, val in items:
            if len(val) <= 4:
                recs += struct.pack("<HHI", tag, typ, count) + val + b"\x00" * (4 - len(val))
            else:
                recs += struct.pack("<HHII", tag, typ, count, data_cur)
                data += val
                data_cur += len(val)
        return _u16(n) + recs + _u32(0) + data

    ifd0_size = 2 + 12 + 4
    gps_offset = 8 + ifd0_size
    ifd0 = _u16(1) + struct.pack("<HHII", 0x8825, 4, 1, gps_offset) + _u32(0)
    tiff = b"II" + _u16(42) + _u32(8) + ifd0 + build_ifd(entries, gps_offset)
    return b"Exif\x00\x00" + tiff


def write_gps_jpeg(path: Path, lat: float, lon: float, alt_m: float | None, image: Image.Image) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, "JPEG", quality=92, exif=build_exif_bytes(lat, lon, alt_m))
