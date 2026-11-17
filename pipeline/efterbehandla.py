#!/usr/bin/env python3
"""Efterbehandla en flygning: geotagga, skärpa, dubbletter, karta och tabell.

Geotagg läses i denna ordning:
1. Sidecar-JSON bredvid bilden (insp_....json), med kurs och GPS-kvalitet
2. GPS-EXIF (det drone_cam.py skriver med piexif)
3. Raden 'Bild N: filnamn lat=... lon=...' i drone_cam.log
4. Valfri FC-logg (.tlog / .BIN) om en sådan har lagts i loggar/
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import cv2
import numpy as np

if __name__ == "__main__" and __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.exifgps import read_gps
from pipeline.paths import flight_data_dir, flight_repo_dir
from pipeline.flygmapp import find_flight_json, iter_jpegs

TZ = ZoneInfo("Europe/Stockholm")
INSP_RE = re.compile(r"^insp_(\d{8})_(\d{6})_(\d{4})\.jpe?g$", re.IGNORECASE)
BILD_RE = re.compile(
    r"Bild\s+(\d+):\s+(insp_\d{8}_\d{6}_\d{4}\.jpe?g)\s+lat=(None|[+-]?\d+(?:\.\d+)?)\s+lon=(None|[+-]?\d+(?:\.\d+)?)",
    re.IGNORECASE,
)
POS_RE = re.compile(
    r"POS fix=(?P<fix>\d+)\s+sats=(?P<sats>\d+)\s+lat=(?P<lat>[+-]?\d+\.\d+)\s+"
    r"lon=(?P<lon>[+-]?\d+\.\d+)\s+alt=(?P<alt>[+-]?\d+(?:\.\d+)?)m\s+eph=(?P<eph>\d+)"
)

# Standardgräns för Laplacian-varians. Måste kalibreras mot riktiga IMX477-bilder.
DEFAULT_BLUR_MIN = 40.0
# Hamming-avstånd för dHash och max avstånd i meter för att räkna som dubblett.
DEFAULT_DUP_HASH = 6
DEFAULT_DUP_M = 2.0


def parse_insp_utc(name: str) -> datetime | None:
    m = INSP_RE.match(name)
    if not m:
        return None
    return datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)


def haversine_m(lat1, lon1, lat2, lon2) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def blur_score(bgr: np.ndarray) -> float:
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def dhash64(bgr: np.ndarray, size: int = 8) -> int:
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    small = cv2.resize(gray, (size + 1, size), interpolation=cv2.INTER_AREA)
    diff = small[:, 1:] > small[:, :-1]
    bits = 0
    for i, v in enumerate(diff.flatten()):
        if v:
            bits |= 1 << i
    return bits


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def parse_drone_cam_log(path: Path) -> tuple[dict[str, tuple[float, float, float | None]], list[tuple]]:
    """Returnera (bildnamn -> lat,lon,alt), lista av (ingen exakt tid, pos-tuple)."""
    by_name: dict[str, tuple[float, float, float | None]] = {}
    pos_lines: list[tuple[float, float, float]] = []
    if not path.is_file():
        return by_name, pos_lines
    text = path.read_text(encoding="utf-8", errors="replace")
    last_alt: float | None = None
    for line in text.splitlines():
        m = POS_RE.search(line)
        if m:
            last_alt = float(m["alt"])
            pos_lines.append((float(m["lat"]), float(m["lon"]), last_alt))
            continue
        m = BILD_RE.search(line)
        if m:
            name = m.group(2)
            lat_s, lon_s = m.group(3), m.group(4)
            if lat_s != "None" and lon_s != "None":
                by_name[name] = (float(lat_s), float(lon_s), last_alt)
    return by_name, pos_lines


def load_fc_track(log_dir: Path) -> list[tuple[datetime, float, float, float | None, float | None]]:
    """Läs GPS-spår från tlog eller BIN. Tom lista om inget finns eller läsning misslyckas.

    Inte testat mot en riktig FC-logg från SO1V6 ännu.
    """
    track: list[tuple[datetime, float, float, float | None, float | None]] = []
    candidates = []
    for pat in ("*.tlog", "*.BIN", "*.bin"):
        candidates.extend(sorted(log_dir.glob(pat)))
    if not candidates:
        return track
    try:
        from pymavlink import mavutil
    except ImportError:
        print("pymavlink saknas, hoppar över FC-logg.", flush=True)
        return track
    path = candidates[0]
    print(f"Läser FC-spår från {path.name} (ej verifierat mot riktig logg ännu)", flush=True)
    try:
        conn = mavutil.mavlink_connection(str(path), robust_parsing=True)
        while True:
            msg = conn.recv_match(type=["GPS_RAW_INT", "GLOBAL_POSITION_INT"], blocking=True)
            if msg is None:
                break
            ts = getattr(msg, "_timestamp", None)
            if ts is None:
                continue
            dt = datetime.fromtimestamp(float(ts), tz=timezone.utc)
            typ = msg.get_type()
            yaw = None
            if typ == "GPS_RAW_INT":
                if int(getattr(msg, "fix_type", 0) or 0) < 2:
                    continue
                lat, lon = msg.lat / 1e7, msg.lon / 1e7
                alt = msg.alt / 1000.0
            else:
                lat, lon = msg.lat / 1e7, msg.lon / 1e7
                alt = msg.alt / 1000.0
                hdg = int(getattr(msg, "hdg", 65535) or 65535)
                if hdg != 65535:
                    yaw = hdg / 100.0
            if abs(lat) < 0.01 and abs(lon) < 0.01:
                continue
            track.append((dt, lat, lon, alt, yaw))
    except Exception as exc:
        print(f"Varning: kunde inte läsa {path.name}: {exc}", flush=True)
    track.sort(key=lambda r: r[0])
    return track


def nearest_track(track, when: datetime, max_s: float = 2.0):
    if not track or when is None:
        return None
    best = None
    best_dt = None
    for row in track:
        d = abs((row[0] - when).total_seconds())
        if best_dt is None or d < best_dt:
            best, best_dt = row, d
    if best is None or best_dt > max_s:
        return None
    return best


def find_log_file(log_dir: Path) -> Path | None:
    p = log_dir / "drone_cam.log"
    if p.is_file():
        return p
    logs = sorted(log_dir.glob("*.log"))
    return logs[0] if logs else None


def las_sidecar(path: Path) -> dict | None:
    side = path.with_suffix(".json")
    if not side.is_file():
        return None
    try:
        data = json.loads(side.read_text(encoding="utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def geotag_for(name: str, path: Path, by_log: dict, track, pos_lines):
    """Returnera (lat, lon, alt, kurs, kalla, extra)."""
    extra: dict = {}
    sc = las_sidecar(path)
    if sc and sc.get("lat") is not None and sc.get("lon") is not None:
        extra = {
            "fix": sc.get("fix"),
            "sats": sc.get("sats"),
            "eph": sc.get("eph"),
            "roll_deg": sc.get("roll_deg"),
            "pitch_deg": sc.get("pitch_deg"),
            "yaw_deg": sc.get("yaw_deg"),
            "armed": sc.get("armed"),
            "flight_mode": sc.get("flight_mode"),
            "alt_rel_m": sc.get("alt_rel_m"),
            "groundspeed_m_s": sc.get("groundspeed_m_s"),
        }
        lat, lon = sc.get("lat"), sc.get("lon")
        fix = sc.get("fix")
        # 0,0 eller fix < 3 betyder ingen giltig position (t.ex. bänktest inomhus)
        if (fix is not None and int(fix) < 3) or (abs(float(lat)) < 1e-6 and abs(float(lon)) < 1e-6):
            return None, None, None, sc.get("kurs_deg"), "ingen-fix", extra
        return lat, lon, sc.get("alt_m"), sc.get("kurs_deg"), "sidecar", extra
    exif = read_gps(path)
    if exif is not None:
        return exif[0], exif[1], exif[2], None, "exif", extra
    if name in by_log:
        lat, lon, alt = by_log[name]
        return lat, lon, alt, None, "drone_cam.log", extra
    utc = parse_insp_utc(name)
    hit = nearest_track(track, utc) if utc else None
    if hit is not None:
        return hit[1], hit[2], hit[3], hit[4], "fc-logg", extra
    # Sista utväg: ingen tidsstämpel på POS-rader i drone_cam.log, så vi kan inte
    # matcha säkert. Lämna tomt.
    return None, None, None, None, "saknas", extra


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in fieldnames})


def write_geojson(path: Path, rows: list[dict]) -> None:
    features = []
    for row in rows:
        if row["lat"] == "" or row["lon"] == "":
            continue
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(row["lon"]), float(row["lat"])],
                },
                "properties": {
                    k: row[k]
                    for k in row
                    if k not in {"lat", "lon"}
                } | {"lat": float(row["lat"]), "lon": float(row["lon"])},
            }
        )
    path.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def write_map_png(path: Path, rows: list[dict], title: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    xs, ys, colors, kept_x, kept_y = [], [], [], [], []
    for row in rows:
        if row["lat"] == "" or row["lon"] == "":
            continue
        lon, lat = float(row["lon"]), float(row["lat"])
        xs.append(lon)
        ys.append(lat)
        if row["behall"] == "nej":
            colors.append("#c0392b")
        elif row["suddig"] == "ja":
            colors.append("#d68910")
        else:
            colors.append("#1e8449")
            kept_x.append(lon)
            kept_y.append(lat)
    fig, ax = plt.subplots(figsize=(8, 6))
    if xs:
        ax.scatter(xs, ys, c=colors, s=36, zorder=3)
        if len(kept_x) >= 2:
            ax.plot(kept_x, kept_y, color="#1e8449", linewidth=1, alpha=0.6, zorder=2)
        pad_x = max((max(xs) - min(xs)) * 0.2, 0.0002)
        pad_y = max((max(ys) - min(ys)) * 0.2, 0.0002)
        ax.set_xlim(min(xs) - pad_x, max(xs) + pad_x)
        ax.set_ylim(min(ys) - pad_y, max(ys) + pad_y)
    ax.set_xlabel("Longitud")
    ax.set_ylabel("Latitud")
    ax.set_title(title)
    ax.grid(True, alpha=0.3)
    ax.set_aspect("equal", adjustable="box")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def write_map_html(path: Path, rows: list[dict], title: str) -> None:
    points = [r for r in rows if r["lat"] != "" and r["lon"] != ""]
    if points:
        center_lat = sum(float(r["lat"]) for r in points) / len(points)
        center_lon = sum(float(r["lon"]) for r in points) / len(points)
    else:
        center_lat, center_lon = 64.77478, 20.77611
    markers = []
    for r in points:
        color = "#1e8449"
        if r["behall"] == "nej":
            color = "#c0392b"
        elif r["suddig"] == "ja":
            color = "#d68910"
        popup = (
            f"{r['filnamn']}<br>tid: {r['lokal_tid']}<br>"
            f"skärpa: {r['skärpa']}<br>källa: {r['geotag_kalla']}"
        )
        markers.append(
            {
                "lat": float(r["lat"]),
                "lon": float(r["lon"]),
                "color": color,
                "popup": popup,
            }
        )
    html = f"""<!DOCTYPE html>
<html lang="sv">
<head>
<meta charset="utf-8">
<title>{title}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>
  body {{ margin: 0; font-family: sans-serif; }}
  #map {{ height: 100vh; width: 100%; }}
  .legend {{ position: absolute; right: 12px; bottom: 24px; z-index: 1000;
            background: white; padding: 8px 10px; border-radius: 4px;
            font-size: 13px; box-shadow: 0 1px 4px rgba(0,0,0,.3); }}
  .sw {{ display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:6px; }}
</style>
</head>
<body>
<div id="map"></div>
<div class="legend">
  <div><span class="sw" style="background:#1e8449"></span>behålls</div>
  <div><span class="sw" style="background:#d68910"></span>suddig</div>
  <div><span class="sw" style="background:#c0392b"></span>dubblett/utesluten</div>
</div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const pts = {json.dumps(markers, ensure_ascii=False)};
const map = L.map('map').setView([{center_lat}, {center_lon}], 16);
L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
  attribution: '&copy; OpenStreetMap'
}}).addTo(map);
const group = L.featureGroup();
for (const p of pts) {{
  const m = L.circleMarker([p.lat, p.lon], {{
    radius: 7, color: p.color, fillColor: p.color, fillOpacity: 0.9, weight: 1
  }}).bindPopup(p.popup);
  group.addLayer(m);
}}
if (pts.length) {{ group.addTo(map); map.fitBounds(group.getBounds().pad(0.2)); }}
</script>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


FIELDS = [
    "filnamn",
    "utc",
    "lokal_tid",
    "lat",
    "lon",
    "alt_m",
    "kurs_deg",
    "fix",
    "sats",
    "eph",
    "armed",
    "flight_mode",
    "alt_rel_m",
    "groundspeed_m_s",
    "geotag_kalla",
    "skärpa",
    "suddig",
    "dubblett",
    "behall",
    "bredd",
    "hojd",
]


def fmt(v, nd=7):
    if v is None or v == "":
        return ""
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return v


def main() -> int:
    ap = argparse.ArgumentParser(description="Efterbehandla bilder från en flygning.")
    ap.add_argument("flight_id")
    ap.add_argument("--data-dir", type=Path, help="Överstyr sökväg till flygningsmappen")
    ap.add_argument("--blur-min", type=float, default=DEFAULT_BLUR_MIN)
    ap.add_argument("--dup-hash", type=int, default=DEFAULT_DUP_HASH)
    ap.add_argument("--dup-m", type=float, default=DEFAULT_DUP_M)
    ap.add_argument("--publicera", action="store_true", help="Kopiera resultat (utan bilder) till git-mappen")
    args = ap.parse_args()

    data_dir = args.data_dir or flight_data_dir(args.flight_id)
    bilder = data_dir / "bilder"
    loggar = data_dir / "loggar"
    out = data_dir / "efterbehandling"
    out.mkdir(parents=True, exist_ok=True)

    photos = iter_jpegs(bilder)
    if not photos:
        print(f"Inga JPEG i {bilder}", file=sys.stderr)
        return 2

    flight_meta = find_flight_json(data_dir)
    if flight_meta:
        print(
            f"flight.json: start={flight_meta.get('start')} end={flight_meta.get('end')} "
            f"count={flight_meta.get('count')} mode={flight_meta.get('mode')}",
            flush=True,
        )

    log_file = find_log_file(loggar) if loggar.is_dir() else None
    by_log, pos_lines = parse_drone_cam_log(log_file) if log_file else ({}, [])
    track = load_fc_track(loggar) if loggar.is_dir() else []

    records = []
    for path in photos:
        bgr = cv2.imread(str(path))
        if bgr is None:
            print(f"Varning: kunde inte läsa {path.name}", flush=True)
            continue
        h, w = bgr.shape[:2]
        score = blur_score(bgr)
        digest = dhash64(bgr)
        utc = parse_insp_utc(path.name)
        lokal = utc.astimezone(TZ) if utc else None
        lat, lon, alt, yaw, kalla, extra = geotag_for(path.name, path, by_log, track, pos_lines)
        records.append(
            {
                "filnamn": path.name,
                "path": path,
                "utc": utc.isoformat() if utc else "",
                "lokal_tid": lokal.strftime("%Y-%m-%d %H:%M:%S %Z") if lokal else "",
                "lat": lat,
                "lon": lon,
                "alt_m": alt,
                "kurs_deg": yaw,
                "fix": extra.get("fix"),
                "sats": extra.get("sats"),
                "eph": extra.get("eph"),
                "armed": extra.get("armed"),
                "flight_mode": extra.get("flight_mode"),
                "alt_rel_m": extra.get("alt_rel_m"),
                "groundspeed_m_s": extra.get("groundspeed_m_s"),
                "geotag_kalla": kalla,
                "skärpa": score,
                "suddig": "ja" if score < args.blur_min else "nej",
                "dubblett": "nej",
                "behall": "ja",
                "bredd": w,
                "hojd": h,
                "digest": digest,
            }
        )

    # Dubbletter: senare bild som är nästan identisk och nära i position (eller utan GPS).
    for i, rec in enumerate(records):
        for prev in records[:i]:
            if hamming(rec["digest"], prev["digest"]) > args.dup_hash:
                continue
            close = True
            if rec["lat"] is not None and prev["lat"] is not None:
                close = haversine_m(rec["lat"], rec["lon"], prev["lat"], prev["lon"]) <= args.dup_m
            if close:
                rec["dubblett"] = f"ja ({prev['filnamn']})"
                break

    for rec in records:
        if rec["dubblett"].startswith("ja") or rec["suddig"] == "ja":
            rec["behall"] = "nej"

    rows = []
    for rec in records:
        rows.append(
            {
                "filnamn": rec["filnamn"],
                "utc": rec["utc"],
                "lokal_tid": rec["lokal_tid"],
                "lat": fmt(rec["lat"], 7),
                "lon": fmt(rec["lon"], 7),
                "alt_m": fmt(rec["alt_m"], 2),
                "kurs_deg": fmt(rec["kurs_deg"], 1),
                "fix": rec.get("fix") if rec.get("fix") is not None else "",
                "sats": rec.get("sats") if rec.get("sats") is not None else "",
                "eph": rec.get("eph") if rec.get("eph") is not None else "",
                "armed": "" if rec.get("armed") is None else ("ja" if rec.get("armed") else "nej"),
                "flight_mode": rec.get("flight_mode") or "",
                "alt_rel_m": fmt(rec.get("alt_rel_m"), 2),
                "groundspeed_m_s": fmt(rec.get("groundspeed_m_s"), 2),
                "geotag_kalla": rec["geotag_kalla"],
                "skärpa": f"{rec['skärpa']:.1f}",
                "suddig": rec["suddig"],
                "dubblett": rec["dubblett"],
                "behall": rec["behall"],
                "bredd": rec["bredd"],
                "hojd": rec["hojd"],
            }
        )

    csv_path = out / "images.csv"
    gj_path = out / "images.geojson"
    png_path = out / "karta.png"
    html_path = out / "karta.html"
    write_csv(csv_path, rows, FIELDS)
    write_geojson(gj_path, rows)
    write_map_png(png_path, rows, f"Efterbehandling {args.flight_id}")
    write_map_html(html_path, rows, f"Efterbehandling {args.flight_id}")

    # Spegla även i flygningsroten så att publicera och rapport hittar dem enkelt.
    for src in (csv_path, gj_path, png_path, html_path):
        dest = data_dir / src.name
        dest.write_bytes(src.read_bytes())

    n_keep = sum(1 for r in rows if r["behall"] == "ja")
    n_blur = sum(1 for r in rows if r["suddig"] == "ja")
    n_dup = sum(1 for r in rows if str(r["dubblett"]).startswith("ja"))
    n_gps = sum(1 for r in rows if r["lat"] != "")
    print(
        f"{args.flight_id}: {len(rows)} bilder, {n_keep} behålls, "
        f"{n_blur} suddiga, {n_dup} dubbletter, {n_gps} med position.",
        flush=True,
    )
    print(f"Skrev {csv_path}, {gj_path}, {html_path}, {png_path}", flush=True)

    if args.publicera:
        from pipeline.publicera import publicera_flygning

        publicera_flygning(args.flight_id, data_dir)

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
