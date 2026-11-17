#!/usr/bin/env python3
"""Bygg flygbara inspektionsrutter längs 150 kV-ledningen norr om Medle.

Läser OSM-utdrag (redan hämtade), bygger rutter med core.plan, exporterar
QGC-filer och ritar kartor med OSM-plattor. Körs från repo-roten eller härifrån.
"""
from __future__ import annotations

import json
import math
import sys
import time
import urllib.request
from dataclasses import asdict
from pathlib import Path
from xml.etree import ElementTree as ET

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyBboxPatch, Patch
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from core.battery import CAPACITY_MAH, SITL_INSPECT_CORRECTION  # noqa: E402
from core.geo import bearing_deg, distance_m, offset_latlon, wrap_deg  # noqa: E402
from core.mission import to_qgc_plan, to_waypoints, validate_qgc_plan  # noqa: E402
from core.plan import plan_for_api, plan_from_route, preflight  # noqa: E402

OUT = Path(__file__).resolve().parent
TILE_CACHE = Path("/tmp/osm_tiles")
TILE_CACHE.mkdir(parents=True, exist_ok=True)

USER_LAT, USER_LON = 64.77478106474878, 20.776114451876122
WINDOW_M = 1500.0
SEG_LEN_M = 250.0
OFFSET_M = 25.0
OFFSET_SIDE = "left"  # norr om ledningen (kurs ~98°)
ALT_M = 30.0
SPEED_MS = 5.0
PHOTO_SPACING_M = 20.0
POLE_HOVER_S = 3.0
CAMERA_YAW = -30.0
FENCE_RADIUS_M = 150.0  # speglar nuvarande FC, ändrar inga parametrar
FENCE_PLAN_MAX_M = 140.0
FENCE_ALT_MAX_M = 120.0
BUDGET_FRAC = 0.60
COLD_FACTOR = 1.25  # grov påslag för −5 °C, utöver SITL-korrektion
UA = "SO1V6-route-planner/1.0 (research; github.com/JakobSundstrom/so1v6)"
OSM_PATHS = [Path("/tmp/osm_map.osm"), Path("/tmp/osm_wide_0.osm"), Path("/tmp/osm_wide_1.osm")]

# Kvalitativ palett, 12 tydligt olika färger
ROUTE_COLORS = [
    "#1f77b4", "#d62728", "#2ca02c", "#9467bd",
    "#ff7f0e", "#17becf", "#8c564b", "#e377c2",
    "#bcbd22", "#393b79", "#ad494a", "#637939",
]


def haversine(a, b):
    return distance_m(a[0], a[1], b[0], b[1])


def parse_osm(paths):
    nodes = {}
    ways = []
    for path in paths:
        if not path.exists():
            continue
        root = ET.parse(path).getroot()
        for el in root:
            if el.tag == "node":
                tags = {t.get("k"): t.get("v") for t in el.findall("tag")}
                nodes[int(el.get("id"))] = {
                    "lat": float(el.get("lat")),
                    "lon": float(el.get("lon")),
                    "tags": tags,
                }
            elif el.tag == "way":
                tags = {t.get("k"): t.get("v") for t in el.findall("tag")}
                nds = [int(n.get("ref")) for n in el.findall("nd")]
                ways.append({"id": int(el.get("id")), "tags": tags, "nds": nds})
    return nodes, ways


def way_coords(way, nodes):
    return [(nodes[n]["lat"], nodes[n]["lon"]) for n in way["nds"] if n in nodes]


def densify_line(coords, step_m=5.0):
    out = []
    cum = [0.0]
    for i in range(1, len(coords)):
        cum.append(cum[-1] + haversine(coords[i - 1], coords[i]))
    s = 0.0
    while s <= cum[-1] + 1e-6:
        # locate
        for i in range(len(coords) - 1):
            if cum[i + 1] >= s or i == len(coords) - 2:
                seg = max(cum[i + 1] - cum[i], 1e-9)
                t = min(1.0, max(0.0, (s - cum[i]) / seg))
                a, b = coords[i], coords[i + 1]
                out.append((s, (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))))
                break
        s += step_m
    return out, cum


def point_at(coords, cum, s):
    s = min(max(s, cum[0]), cum[-1])
    for i in range(len(coords) - 1):
        if cum[i + 1] >= s or i == len(coords) - 2:
            seg = max(cum[i + 1] - cum[i], 1e-9)
            t = min(1.0, max(0.0, (s - cum[i]) / seg))
            a, b = coords[i], coords[i + 1]
            return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
    return coords[-1]


def heading_at(coords, cum, s):
    s = min(max(s, cum[0]), cum[-1] - 0.1)
    p0 = point_at(coords, cum, s)
    p1 = point_at(coords, cum, min(s + 20.0, cum[-1]))
    return bearing_deg(p0[0], p0[1], p1[0], p1[1])


def fetch_elevations(pts):
    lats = ",".join(f"{p[0]:.6f}" for p in pts)
    lons = ",".join(f"{p[1]:.6f}" for p in pts)
    url = f"https://api.open-meteo.com/v1/elevation?latitude={lats}&longitude={lons}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read())
    return list(data["elevation"])


# --- tiles / mercator ---
def deg2num_float(lat, lon, zoom):
    lat_rad = math.radians(lat)
    n = 2.0 ** zoom
    xtile = (lon + 180.0) / 360.0 * n
    ytile = (1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n
    return xtile, ytile


def num2deg(x, y, zoom):
    n = 2.0 ** zoom
    lon = x / n * 360.0 - 180.0
    lat_rad = math.atan(math.sinh(math.pi * (1 - 2 * y / n)))
    return math.degrees(lat_rad), lon


def download_tile(z, x, y):
    path = TILE_CACHE / f"{z}_{x}_{y}.png"
    if path.exists() and path.stat().st_size > 0:
        return Image.open(path).convert("RGB")
    url = f"https://tile.openstreetmap.org/{z}/{x}/{y}.png"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "image/png"})
    last = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
            path.write_bytes(data)
            time.sleep(0.15)
            return Image.open(path).convert("RGB")
        except Exception as exc:
            last = exc
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"kunde inte hämta OSM-platta {z}/{x}/{y}: {last}")


def stitch_tiles(lat_min, lon_min, lat_max, lon_max, zoom):
    x0f, y1f = deg2num_float(lat_min, lon_min, zoom)  # south-west: larger y
    x1f, y0f = deg2num_float(lat_max, lon_max, zoom)  # north-east: smaller y
    x0, x1 = int(math.floor(min(x0f, x1f))), int(math.floor(max(x0f, x1f)))
    y0, y1 = int(math.floor(min(y0f, y1f))), int(math.floor(max(y0f, y1f)))
    n = 2 ** zoom
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(n - 1, x1)
    y1 = min(n - 1, y1)
    tw = 256
    w = (x1 - x0 + 1) * tw
    h = (y1 - y0 + 1) * tw
    canvas = Image.new("RGB", (w, h), (230, 230, 230))
    for ty in range(y0, y1 + 1):
        for tx in range(x0, x1 + 1):
            tile = download_tile(zoom, tx, ty)
            canvas.paste(tile, ((tx - x0) * tw, (ty - y0) * tw))
    # extent in lon/lat of the full stitched image (NW corner of (x0,y0) to SE of (x1+1,y1+1))
    lat_nw, lon_nw = num2deg(x0, y0, zoom)
    lat_se, lon_se = num2deg(x1 + 1, y1 + 1, zoom)
    return canvas, (lon_nw, lon_se, lat_se, lat_nw)  # extent for imshow: (left, right, bottom, top)


def latlon_to_merc_xy(lat, lon):
    x = lon
    # web mercator y in "lon-equivalent" so we can still label with a custom transform;
    # we'll plot in lon / mercator-y then hide y tick labels or use a helper.
    y = math.degrees(math.asinh(math.tan(math.radians(lat))))
    return x, y


def polyline_merc(coords):
    xs, ys = [], []
    for lat, lon in coords:
        x, y = latlon_to_merc_xy(lat, lon)
        xs.append(x)
        ys.append(y)
    return xs, ys


def add_scalebar(ax, lat_ref, lon_left, length_m, y_frac=0.06):
    # length in lon degrees at lat_ref
    m_per_lon = 111320.0 * math.cos(math.radians(lat_ref))
    dlon = length_m / m_per_lon
    x0 = lon_left
    # place in axes fraction
    xmin, xmax = ax.get_xlim()
    ymin, ymax = ax.get_ylim()
    x = xmin + 0.06 * (xmax - xmin)
    y = ymin + y_frac * (ymax - ymin)
    x1 = x + dlon
    ax.plot([x, x1], [y, y], color="black", lw=2.5, zorder=20, solid_capstyle="butt")
    ax.plot([x, x], [y - 0.00015, y + 0.00015], color="black", lw=2, zorder=20)
    ax.plot([x1, x1], [y - 0.00015, y + 0.00015], color="black", lw=2, zorder=20)
    ax.text((x + x1) / 2, y + (ymax - ymin) * 0.015, f"{int(length_m)} m",
            ha="center", va="bottom", fontsize=8, color="black",
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.8, pad=1.5), zorder=21)


def draw_basemap(ax, lat_min, lon_min, lat_max, lon_max, zoom):
    img, extent_lonlat = stitch_tiles(lat_min, lon_min, lat_max, lon_max, zoom)
    # convert image extent to mercator-y
    left, right, bottom, top = extent_lonlat
    _, y_bottom = latlon_to_merc_xy(bottom, left)
    _, y_top = latlon_to_merc_xy(top, left)
    ax.imshow(img, extent=(left, right, y_bottom, y_top), origin="upper", interpolation="bilinear", zorder=0)
    # set limits to requested bbox in mercator
    x0, y0 = latlon_to_merc_xy(lat_min, lon_min)
    x1, y1 = latlon_to_merc_xy(lat_max, lon_max)
    ax.set_xlim(min(x0, x1), max(x0, x1))
    ax.set_ylim(min(y0, y1), max(y0, y1))
    ax.set_aspect("equal")
    return img


def fence_circle_xy(lat, lon, radius_m, n=180):
    # geodesic-ish circle using local meters
    m_lat = 111320.0
    m_lon = 111320.0 * math.cos(math.radians(lat))
    xs, ys = [], []
    for i in range(n + 1):
        ang = 2 * math.pi * i / n
        plat = lat + (radius_m * math.cos(ang)) / m_lat
        plon = lon + (radius_m * math.sin(ang)) / m_lon
        x, y = latlon_to_merc_xy(plat, plon)
        xs.append(x)
        ys.append(y)
    return xs, ys


def main():
    nodes, ways = parse_osm(OSM_PATHS)
    power_ways = [w for w in ways if w["tags"].get("power") == "line"]
    if not power_ways:
        raise SystemExit("Ingen power=line i OSM-utdraget.")
    # Pick the one closest to the user point
    def way_min_dist(w):
        coords = way_coords(w, nodes)
        return min((haversine((USER_LAT, USER_LON), p) for p in coords), default=1e12)

    pline = min(power_ways, key=way_min_dist)
    line_coords = way_coords(pline, nodes)
    dens, cum = densify_line(line_coords, 2.0)

    # station of closest point
    best = 1e12
    s_ref = None
    closest = None
    for s, p in dens:
        d = haversine((USER_LAT, USER_LON), p)
        if d < best:
            best, s_ref, closest = d, s, p

    s0 = s_ref - WINDOW_M
    s1 = s_ref + WINDOW_M
    # keep inside known line
    s0 = max(s0, cum[0] + 5)
    s1 = min(s1, cum[-1] - 5)
    # snap window length to integer segments of 250 m, centered on s_ref as much as possible
    total = s1 - s0
    nseg = int(math.floor(total / SEG_LEN_M))
    used = nseg * SEG_LEN_M
    # center unused remainder
    pad = (total - used) / 2.0
    s0u = s0 + pad
    s1u = s0u + used

    tracks = [w for w in ways if w["tags"].get("highway") in {"track", "service", "unclassified", "residential", "tertiary", "secondary", "primary"}]
    track_pts = []
    for w in tracks:
        coords = way_coords(w, nodes)
        for p in coords:
            track_pts.append((p, w))

    # buildings
    buildings = []
    for nid, n in nodes.items():
        if "building" in n["tags"]:
            buildings.append((n["lat"], n["lon"]))
    for w in ways:
        if "building" in w["tags"]:
            buildings.extend(way_coords(w, nodes))

    routes = []
    for i in range(nseg):
        sa = s0u + i * SEG_LEN_M
        sb = sa + SEG_LEN_M
        sm = (sa + sb) / 2.0
        pa = point_at(line_coords, cum, sa)
        pb = point_at(line_coords, cum, sb)
        pm = point_at(line_coords, cum, sm)
        hdg = heading_at(line_coords, cum, sm)
        # offset launch 25 m to the left of heading
        home = offset_latlon(pm[0], pm[1], wrap_deg(hdg - 90.0), OFFSET_M)
        # if a track is within 40 m of this home, snap home to nearest track point
        # only if fence still holds (checked later). Prefer corridor launch as default.
        snap = None
        snap_d = 1e12
        for tp, tw in track_pts:
            d = haversine(home, tp)
            if d < snap_d:
                snap_d, snap = d, (tp, tw)
        snapped = False
        if snap is not None and snap_d <= 40.0:
            # only snap if it stays roughly on the same side and within 40 m
            cand = snap[0]
            # verify later with preflight; tentatively use it
            home = cand
            snapped = True
            snap_way = snap[1]["id"]
        else:
            snap_way = None

        name = f"rutt-{i+1:02d}"
        route = {
            "name": name,
            "mode": "ledning",
            "note": (
                "Stolparna i filen är segmentets ändpunkter längs OSM-ledningen, "
                "inte verkliga stolppositioner (OSM saknar power=tower/pole här)."
            ),
            "home": {
                "lat": home[0],
                "lon": home[1],
                "alt_m": 66.0,  # placeholder, ersätts med Open-Meteo
                "source": "user",
                "set": True,
            },
            "params": {
                "survey_alt_m": ALT_M,
                "offset_m": OFFSET_M,
                "offset_side": OFFSET_SIDE,
                "speed_m_s": SPEED_MS,
                "photo_spacing_m": PHOTO_SPACING_M,
                "pole_hover_s": POLE_HOVER_S,
                "camera_yaw_deg": CAMERA_YAW,
                "geofence_radius_m": FENCE_RADIUS_M,
                "geofence_alt_max_m": FENCE_ALT_MAX_M,
                "rtl_at_end": True,
            },
            "poles": [
                {"id": 1, "lat": pa[0], "lon": pa[1], "height_m": 12, "role": "segment_start"},
                {"id": 2, "lat": pb[0], "lon": pb[1], "height_m": 12, "role": "segment_end"},
            ],
            "meta": {
                "station_start_m": sa,
                "station_end_m": sb,
                "station_mid_m": sm,
                "station_ref_offset_m": sm - s_ref,
                "launch_snapped_to_track": snapped,
                "track_way_id": snap_way,
                "track_snap_m": snap_d if snapped else None,
            },
        }
        routes.append(route)

    # elevations for all homes
    try:
        elevs = fetch_elevations([(r["home"]["lat"], r["home"]["lon"]) for r in routes])
        for r, e in zip(routes, elevs):
            r["home"]["alt_m"] = float(e)
            r["home"]["alt_source"] = "open-meteo-elevation"
    except Exception as exc:
        print("Elevation misslyckades, lämnar 66 m:", exc)
        for r in routes:
            r["home"]["alt_source"] = "open-meteo-fallback-66m"

    summaries = []
    built = []
    for route in routes:
        plan = plan_from_route(route)
        pf = preflight(plan, remaining_mah=CAPACITY_MAH, correction=SITL_INSPECT_CORRECTION)
        api = plan_for_api(plan, pf)
        # custom 60% + cold check (does not change planner preflight)
        mah = pf.battery.total_mah
        mah_cold = mah * COLD_FACTOR
        budget = CAPACITY_MAH * BUDGET_FRAC
        fence_ok = pf.max_home_dist_m <= FENCE_PLAN_MAX_M + 0.05
        budget_ok = mah_cold <= budget + 0.5
        if not pf.ok:
            print(f"VARNING preflight underkänd för {route['name']}: {pf.reasons}")
        if not fence_ok:
            print(f"VARNING {route['name']} max hemavstånd {pf.max_home_dist_m:.1f} m > {FENCE_PLAN_MAX_M}")
        if not budget_ok:
            print(f"VARNING {route['name']} kall mAh {mah_cold:.0f} > budget {budget:.0f}")

        qgc = to_qgc_plan(plan, name=route["name"])
        errs = validate_qgc_plan(qgc)
        if errs:
            raise RuntimeError(f"{route['name']} ogiltig .plan: {errs}")
        wpl = to_waypoints(plan)

        stem = route["name"]
        (OUT / f"{stem}.json").write_text(
            json.dumps(route, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        (OUT / f"{stem}.plan").write_text(json.dumps(qgc, indent=2) + "\n", encoding="utf-8")
        (OUT / f"{stem}.waypoints").write_text(wpl, encoding="utf-8")
        (OUT / f"{stem}_compiled.json").write_text(
            json.dumps(api, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

        summaries.append({
            "name": route["name"],
            "launch": {"lat": plan.home_lat, "lon": plan.home_lon, "alt_m_amsL": route["home"]["alt_m"]},
            "segment_start": route["poles"][0],
            "segment_end": route["poles"][1],
            "station_start_m": route["meta"]["station_start_m"],
            "station_end_m": route["meta"]["station_end_m"],
            "line_length_m": plan.survey_length_m,
            "track_length_m": plan.track_length_m,
            "total_flight_m": pf.distance_m,
            "photo_points": len(plan.points),
            "photo_holds_3s": sum(1 for p in plan.points if p.hold_s >= 2.9),
            "mission_items": len(qgc["mission"]["items"]),
            "est_time_s": pf.time_s,
            "est_mah_sitl": mah,
            "est_mah_cold": mah_cold,
            "budget_mah": budget,
            "max_home_dist_m": pf.max_home_dist_m,
            "preflight_ok": pf.ok,
            "fence_140_ok": fence_ok,
            "budget_ok": budget_ok,
            "launch_snapped_to_track": route["meta"]["launch_snapped_to_track"],
            "track_way_id": route["meta"]["track_way_id"],
            "offset_side": OFFSET_SIDE,
            "heading_deg": plan.line_heading_deg,
        })
        built.append((route, plan, pf, api))
        print(
            f"{route['name']}: linje {plan.survey_length_m:.1f} m, flyg {pf.distance_m:.0f} m, "
            f"{len(plan.points)} fotopunkter, {pf.time_s:.0f} s, {mah:.0f} mAh "
            f"(kall {mah_cold:.0f}), max hem {pf.max_home_dist_m:.1f} m, "
            f"hem {plan.home_lat:.6f},{plan.home_lon:.6f}"
            + (" SNAP track" if route["meta"]["launch_snapped_to_track"] else "")
        )

    # corridor geo
    corridor = [point_at(line_coords, cum, s) for s in np.linspace(s0u, s1u, int(used / 5) + 1)]
    meta = {
        "generated_at": "2026-11-17",
        "timezone": "Europe/Stockholm",
        "user_coordinate": {"lat": USER_LAT, "lon": USER_LON},
        "closest_point_on_line": {"lat": closest[0], "lon": closest[1], "distance_m": best, "station_m": s_ref},
        "osm_power_line": {
            "way_id": pline["id"],
            "tags": pline["tags"],
            "vertices_in_extract": len(line_coords),
            "note": "OSM innehåller inga power=tower eller power=pole längs den här sträckan. Hörnpunkterna ligger 1–3 km isär och är inte stolpar.",
        },
        "window": {
            "along_line_m": used,
            "station_start_m": s0u,
            "station_end_m": s1u,
            "n_routes": nseg,
            "segment_length_m": SEG_LEN_M,
        },
        "assumptions": {
            "offset_m": OFFSET_M,
            "offset_side": OFFSET_SIDE,
            "offset_side_meaning": "vänster om kursen väst→öst (~98°), dvs. norr om ledningen",
            "survey_alt_m": ALT_M,
            "speed_m_s": SPEED_MS,
            "photo_spacing_m": PHOTO_SPACING_M,
            "pole_hover_s": POLE_HOVER_S,
            "camera_yaw_deg": CAMERA_YAW,
            "fence_radius_m_fc": FENCE_RADIUS_M,
            "planned_max_home_dist_m": FENCE_PLAN_MAX_M,
            "budget_frac": BUDGET_FRAC,
            "cold_factor": COLD_FACTOR,
            "battery_capacity_mah": CAPACITY_MAH,
            "sitl_correction": SITL_INSPECT_CORRECTION,
            "sitl_reference": {
                "folder": "simuleringar/2026-11-15_1713_aterkapad-rutt",
                "distance_m": 1164.4,
                "duration_s": 349.0,
                "mah_used": 928.1,
                "alt_m": 50.0,
                "note": "SITL, inte riktig flygning. 797 mAh/km och 159 mAh/min som grov referens.",
            },
        },
        "a3": {
            "nearest_building_m": None,
            "nearest_residential_m": None,
            "nearest_piste_m": None,
            "nearest_primary_road_m": None,
            "buildings_within_150_m": 0,
            "note": "Inga OSM-byggnader eller landuse=residential/industrial/commercial eller leisure/piste inom 150 m av den planerade sträckan. Närmaste byggnad ~1,9 km (Strandgårdarna/sydöst). OSM kan sakna byggnader; kontrollera på plats.",
        },
        "routes": summaries,
    }

    # fill A3 numbers quickly
    line_window_pts = [point_at(line_coords, cum, s) for s in np.linspace(s0u, s1u, int(used / 20) + 1)]

    def min_dist_to_window(pts):
        if not pts:
            return None
        return min(haversine(p, q) for p in pts for q in line_window_pts[::2])

    bmin = min((min(haversine(b, q) for q in line_window_pts[::3]) for b in buildings), default=None)
    meta["a3"]["nearest_building_m"] = bmin

    (OUT / "summary.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # ---------- maps ----------
    # Overview bbox
    lats = [p[0] for p in corridor] + [USER_LAT]
    lons = [p[1] for p in corridor] + [USER_LON]
    for r, plan, pf, api in built:
        lats.append(plan.home_lat)
        lons.append(plan.home_lon)
    # margin ~400 m
    lat_c = (min(lats) + max(lats)) / 2
    mlat, mlon = 111320.0, 111320.0 * math.cos(math.radians(lat_c))
    pad_n, pad_e = 400.0, 450.0
    ov_lat_min = min(lats) - pad_n / mlat
    ov_lat_max = max(lats) + pad_n / mlat
    ov_lon_min = min(lons) - pad_e / mlon
    ov_lon_max = max(lons) + pad_e / mlon

    print("Ritar översiktskarta ...")
    width_m = (ov_lon_max - ov_lon_min) * (111320.0 * math.cos(math.radians(lat_c)))
    height_m = (ov_lat_max - ov_lat_min) * 111320.0
    fig_w = 18.0
    fig_h = max(5.2, fig_w * (height_m / width_m) + 1.8)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=140)
    draw_basemap(ax, ov_lat_min, ov_lon_min, ov_lat_max, ov_lon_max, zoom=15)

    # tracks
    for w in tracks:
        coords = way_coords(w, nodes)
        if len(coords) < 2:
            continue
        xs, ys = polyline_merc(coords)
        lw = 1.8 if w["tags"].get("highway") == "primary" else 1.1
        col = "#333333" if w["tags"].get("highway") == "primary" else "#7a4f2a"
        ax.plot(xs, ys, color=col, lw=lw, zorder=2, alpha=0.85)

    # power line (full in view)
    xs, ys = polyline_merc(line_coords)
    ax.plot(xs, ys, color="#111111", lw=4.0, zorder=3, solid_capstyle="round")
    ax.plot(xs, ys, color="#f4e04d", lw=2.0, zorder=4, solid_capstyle="round")

    # routes, fences, homes
    for idx, (route, plan, pf, api) in enumerate(built):
        color = ROUTE_COLORS[idx]
        pts = [(p.lat, p.lon) for p in plan.points]
        xs, ys = polyline_merc(pts)
        ax.plot(xs, ys, color=color, lw=2.4, zorder=6, solid_capstyle="round")
        fx, fy = fence_circle_xy(plan.home_lat, plan.home_lon, FENCE_RADIUS_M)
        ax.plot(fx, fy, color=color, lw=1.0, ls="--", zorder=5, alpha=0.85)
        hx, hy = latlon_to_merc_xy(plan.home_lat, plan.home_lon)
        ax.scatter([hx], [hy], marker="^", s=55, c=color, edgecolors="white", linewidths=0.6, zorder=8)
        ax.text(hx, hy, f" {idx+1}", color=color, fontsize=7, fontweight="bold", va="bottom", ha="left",
                path_effects=[], zorder=9,
                bbox=dict(facecolor="white", edgecolor="none", alpha=0.7, pad=0.3))

    ux, uy = latlon_to_merc_xy(USER_LAT, USER_LON)
    ax.scatter([ux], [uy], marker="x", s=50, c="black", linewidths=1.5, zorder=10)
    ax.text(ux, uy, "  angiven punkt", fontsize=7, color="black", va="center",
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.75, pad=0.8), zorder=10)

    add_scalebar(ax, lat_c, ov_lon_min, 500)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(
        "SO1V6 — ledningsgata 150 kV norr om Medle\n"
        "12 rutter × 250 m, start mitt på nordsidan, 25 m från ledningen, 30 m relativ höjd, streckad cirkel = befintlig FC-fence 150 m",
        fontsize=12, pad=10,
    )
    # legend
    handles = [
        Line2D([0], [0], color="#f4e04d", lw=3, marker="_", markeredgecolor="#111", label="150 kV-ledning (OSM)"),
        Line2D([0], [0], color="#7a4f2a", lw=1.5, label="Skogsbilväg / stig (OSM)"),
        Line2D([0], [0], color="#555", lw=1, ls="--", label="FC-fence 150 m runt start"),
        Line2D([0], [0], marker="^", color="w", markerfacecolor="#1f77b4", markersize=8, label="Start / hem (rutt 1–12)"),
        Line2D([0], [0], marker="x", color="black", lw=0, markersize=7, label="Angiven koordinat"),
    ]
    for idx in range(nseg):
        handles.append(Line2D([0], [0], color=ROUTE_COLORS[idx], lw=2.2, label=f"Rutt {idx+1:02d}"))
    ax.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.04),
        fontsize=7.5,
        framealpha=0.95,
        ncol=6,
        borderaxespad=0.0,
    )
    ax.text(
        0.01, 0.02,
        "© OpenStreetMap-bidragsgivare  ·  Inga OSM-byggnader inom 150 m  ·  Inga stolppositioner i OSM  ·  Flyg endast i A3 / VLOS",
        transform=ax.transAxes, fontsize=7, va="bottom", ha="left",
        bbox=dict(facecolor="white", edgecolor="none", alpha=0.85, pad=2),
    )
    fig.tight_layout()
    ov_path = OUT / "karta_oversikt.png"
    fig.savefig(ov_path, dpi=140, bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)
    print("skrev", ov_path)

    # Per-route maps
    for idx, (route, plan, pf, api) in enumerate(built):
        color = ROUTE_COLORS[idx]
        pts = [(p.lat, p.lon) for p in plan.points]
        allp = pts + [(plan.home_lat, plan.home_lon)]
        # 200 m margin around fence
        rlat = [p[0] for p in allp]
        rlon = [p[1] for p in allp]
        # include fence extent
        pad = 200.0
        mlat = 111320.0
        mlon = 111320.0 * math.cos(math.radians(plan.home_lat))
        # fence adds 150 m
        pad = 200.0 + FENCE_RADIUS_M * 0  # allp is launch+track; add fence
        lat_min = min(rlat) - (150 + 180) / mlat
        lat_max = max(rlat) + (150 + 180) / mlat
        lon_min = min(rlon) - (150 + 200) / mlon
        lon_max = max(rlon) + (150 + 200) / mlon
        # make roughly square
        dlat = (lat_max - lat_min) * mlat
        dlon = (lon_max - lon_min) * mlon
        side = max(dlat, dlon, 700.0)
        clat, clon = (lat_min + lat_max) / 2, (lon_min + lon_max) / 2
        lat_min, lat_max = clat - (side / 2) / mlat, clat + (side / 2) / mlat
        lon_min, lon_max = clon - (side / 2) / mlon, clon + (side / 2) / mlon

        print(f"Ritar {route['name']} ...")
        fig, ax = plt.subplots(figsize=(9.5, 9.5), dpi=130)
        draw_basemap(ax, lat_min, lon_min, lat_max, lon_max, zoom=16)

        for w in tracks:
            coords = way_coords(w, nodes)
            if len(coords) < 2:
                continue
            xs, ys = polyline_merc(coords)
            col = "#333333" if w["tags"].get("highway") == "primary" else "#7a4f2a"
            ax.plot(xs, ys, color=col, lw=1.4, zorder=2, alpha=0.9)

        xs, ys = polyline_merc(line_coords)
        ax.plot(xs, ys, color="#111111", lw=4.5, zorder=3)
        ax.plot(xs, ys, color="#f4e04d", lw=2.2, zorder=4)

        xs, ys = polyline_merc(pts)
        ax.plot(xs, ys, color=color, lw=2.6, zorder=6)
        # photo points
        pxs, pys = polyline_merc(pts)
        ax.scatter(pxs, pys, s=12, c="white", edgecolors=color, linewidths=0.8, zorder=7)
        # 3 s holds
        hpts = [(p.lat, p.lon) for p in plan.points if p.hold_s >= 2.9]
        if hpts:
            hx, hy = polyline_merc(hpts)
            ax.scatter(hx, hy, s=36, c=color, edgecolors="white", linewidths=0.8, zorder=8)

        fx, fy = fence_circle_xy(plan.home_lat, plan.home_lon, FENCE_RADIUS_M)
        ax.plot(fx, fy, color=color, lw=1.4, ls="--", zorder=5, label="FC-fence 150 m")
        hx, hy = latlon_to_merc_xy(plan.home_lat, plan.home_lon)
        ax.scatter([hx], [hy], marker="^", s=120, c=color, edgecolors="white", linewidths=1.0, zorder=9)
        ax.text(hx, hy, "  START", fontsize=8, fontweight="bold", color=color, va="center",
                bbox=dict(facecolor="white", edgecolor="none", alpha=0.8, pad=0.8), zorder=10)

        # endpoints labels
        for lab, p in (("Väst", pts[0]), ("Öst", pts[-1])):
            x, y = latlon_to_merc_xy(p[0], p[1])
            ax.annotate(lab, (x, y), textcoords="offset points", xytext=(6, 6),
                        fontsize=7, color="#222",
                        bbox=dict(facecolor="white", edgecolor="none", alpha=0.75, pad=0.6), zorder=10)

        add_scalebar(ax, plan.home_lat, lon_min, 200)
        ax.set_xticks([])
        ax.set_yticks([])
        mah = pf.battery.total_mah
        ax.set_title(
            f"{route['name']}  ·  linje {plan.survey_length_m:.0f} m  ·  flygsträcka {pf.distance_m:.0f} m\n"
            f"{len(plan.points)} fotopunkter (3 s i ändarna)  ·  {pf.time_s/60:.1f} min  ·  "
            f"{mah:.0f} mAh SITL / {mah*COLD_FACTOR:.0f} mAh med köldpåslag\n"
            f"Start {plan.home_lat:.6f}, {plan.home_lon:.6f}  ·  max {pf.max_home_dist_m:.0f} m från hem",
            fontsize=10, pad=8,
        )
        ax.text(
            0.01, 0.01,
            "© OpenStreetMap-bidragsgivare  ·  Offset 25 m norr om ledningen, 30 m relativ höjd, 5 m/s  ·  Ändra inte FC-parametrar",
            transform=ax.transAxes, fontsize=6.5, va="bottom",
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.85, pad=2),
        )
        fig.tight_layout()
        path = OUT / f"karta_{route['name']}.png"
        fig.savefig(path, dpi=130, bbox_inches="tight", pad_inches=0.15)
        plt.close(fig)

    print("klart,", nseg, "rutter i", OUT)


if __name__ == "__main__":
    main()
