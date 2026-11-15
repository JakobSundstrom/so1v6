#!/usr/bin/env python3
"""
Simulerad ledningsinspektion för SO1V6 (ArduCopter SITL).

Läser en fiktiv stolplinje (standard: line_demo.json), bygger en AUTO-färdplan
25 m vid sidan av ledningen på 30 m höjd, laddar upp den så att QGroundControl
kan visa spåret, sätter en cirkel-geofence (sim only), nollställer batteriet
och flyger uppdraget: start, inspektion med foton, RTL och landning.

Ansluter bara till lokal SITL. Pekar aldrig mot den riktiga Pi:n
eller flygkontrollern.

Användning (simulatorn måste redan köra, utom vid --dry-run):
    python3 sim/missions/inspect_line.py --dry-run
    python3 sim/missions/inspect_line.py
    python3 sim/missions/inspect_line.py --wait-qgc 20
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from pymavlink import mavutil

REPO_DIR = Path(__file__).resolve().parent.parent.parent
SIM_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SIM_DIR))

from smoke_test import (  # noqa: E402
    DEFAULT_CONN,
    command_long,
    connect,
    ekf_ok,
    get_param,
    gps_ok,
    poll as base_poll,
    release_rc,
    reset_sitl_battery,
    send_rc,
    set_mode,
    set_param,
)

DEFAULT_LINE = Path(__file__).resolve().parent / "line_demo.json"
DEFAULT_CSV = REPO_DIR / "logs" / "sim" / "inspect_line.csv"

# Batterimodell från SO1V6-ramen (sim/frames/so1v6.json), samma som uthållighetstestet.
HOVER_CURRENT_A = 10.0
CRUISE_CURRENT_A = 12.0  # 5 m/s, lite mer än hovring
CLIMB_CURRENT_A = 15.0
CAPACITY_MAH = 2200.0
RESERVE_FRAC = 0.25
CLIMB_RATE_MS = 2.5
DESCENT_RATE_MS = 1.5

# Öppen kategori i Sverige: max 120 m, VLOS. Vi håller oss till 30 m AGL.
GEOFENCE_RADIUS_M = 400.0
GEOFENCE_ALT_MAX_M = 120.0
# FENCE_TYPE: bit0 = max alt, bit1 = cirkel runt hem. Ingen polygon.
FENCE_TYPE_ALT_AND_CIRCLE = 3
FENCE_ACTION_RTL = 1

PHOTO_ARRIVAL_M = 4.0  # hur nära ett planerat fotopunkt vi räknar "framme"
ALT_SURVEY_TOL_M = 3.0


# ---------------------------------------------------------------------------
# Geometri
# ---------------------------------------------------------------------------

def _m_per_deg(lat: float) -> tuple[float, float]:
    m_lat = 111320.0
    m_lon = 111320.0 * math.cos(math.radians(lat))
    return m_lat, m_lon


def wrap_deg(deg: float) -> float:
    return (deg + 360.0) % 360.0


def offset_latlon(lat: float, lon: float, heading_deg: float, dist_m: float) -> tuple[float, float]:
    m_lat, m_lon = _m_per_deg(lat)
    east = dist_m * math.sin(math.radians(heading_deg))
    north = dist_m * math.cos(math.radians(heading_deg))
    return lat + north / m_lat, lon + east / m_lon


def ned_from(lat0: float, lon0: float, lat: float, lon: float) -> tuple[float, float]:
    """Öst, norr i meter från (lat0, lon0)."""
    m_lat, m_lon = _m_per_deg(lat0)
    return (lon - lon0) * m_lon, (lat - lat0) * m_lat


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    east, north = ned_from(lat1, lon1, lat2, lon2)
    return math.hypot(east, north)


def bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    east, north = ned_from(lat1, lon1, lat2, lon2)
    return wrap_deg(math.degrees(math.atan2(east, north)))


# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------

@dataclass
class Pole:
    id: int
    lat: float
    lon: float
    height_m: float


@dataclass
class PhotoPoint:
    seq: int  # 1-baserat längs spåret
    lat: float
    lon: float
    alt_m: float
    is_pole: bool
    pole_id: int | None
    station_m: float  # avstånd längs ledningen från första stolpen
    hold_s: float
    dist_to_line_m: float
    dist_to_nearest_pole_m: float


@dataclass
class Plan:
    home_lat: float
    home_lon: float
    line_heading_deg: float
    offset_m: float
    offset_side: str
    survey_alt_m: float
    speed_m_s: float
    camera_yaw_deg: float
    aircraft_yaw_deg: float
    bearing_to_line_deg: float
    pole_hover_s: float
    photo_spacing_m: float
    geofence_radius_m: float
    geofence_alt_max_m: float
    poles: list[Pole]
    points: list[PhotoPoint]
    dist_home_to_start_m: float
    dist_end_to_home_m: float
    survey_length_m: float


@dataclass
class BatteryEstimate:
    takeoff_mah: float
    to_start_mah: float
    survey_cruise_mah: float
    hover_mah: float
    rtl_mah: float
    descent_mah: float
    total_mah: float
    reserve_mah: float
    remaining_after_mah: float
    ok: bool
    reason: str
    time_s: float


def load_line(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def build_plan(cfg: dict) -> Plan:
    home = cfg["home"]
    home_lat, home_lon = float(home["lat"]), float(home["lon"])
    heading = float(cfg["line_heading_deg"])
    offset_m = float(cfg.get("offset_m", 25))
    side = str(cfg.get("offset_side", "right")).lower()
    alt = float(cfg.get("survey_alt_m", 30))
    speed = float(cfg.get("speed_m_s", 5))
    cam_yaw = float(cfg.get("camera_yaw_deg", -30))
    hover_s = float(cfg.get("pole_hover_s", 3))
    spacing = float(cfg.get("photo_spacing_m", 20))
    fence_r = float(cfg.get("geofence_radius_m", GEOFENCE_RADIUS_M))
    fence_alt = float(cfg.get("geofence_alt_max_m", GEOFENCE_ALT_MAX_M))

    poles = [
        Pole(int(p["id"]), float(p["lat"]), float(p["lon"]), float(p.get("height_m", 12)))
        for p in cfg["poles"]
    ]
    if len(poles) < 2:
        raise ValueError("Linjen måste ha minst två stolpar")

    # Offset åt höger (sett i ledningens riktning) ger ledningen till vänster,
    # vilket passar en kamera med negativ yaw (åt vänster / babord).
    sign = 1.0 if side == "right" else -1.0
    offset_heading = wrap_deg(heading + 90.0 * sign)
    bearing_to_line = wrap_deg(heading - 90.0 * sign)
    # Kamerans axel = farkostens nos + fast kamerayaw. Välj nos så att axeln
    # pekar vinkelrätt mot ledningen (närmaste punkt / stolpe vid sidostopp).
    aircraft_yaw = wrap_deg(bearing_to_line - cam_yaw)

    def offset_of(lat: float, lon: float) -> tuple[float, float]:
        return offset_latlon(lat, lon, offset_heading, offset_m)

    # Stationer var ~20 m längs ledningen, inklusive stolparna.
    length = 0.0
    segs: list[tuple[Pole, Pole, float]] = []
    for a, b in zip(poles, poles[1:]):
        d = distance_m(a.lat, a.lon, b.lat, b.lon)
        segs.append((a, b, d))
        length += d

    stations: list[float] = []
    s = 0.0
    while s < length - 0.01:
        stations.append(round(s, 3))
        s += spacing
    if not stations or abs(stations[-1] - length) > 0.05:
        stations.append(round(length, 3))

    def point_on_line(station: float) -> tuple[float, float, int | None]:
        acc = 0.0
        for a, b, d in segs:
            if station <= acc + d + 1e-6:
                t = 0.0 if d <= 0 else (station - acc) / d
                t = min(1.0, max(0.0, t))
                # Interpolera i NED, inte lat/lon, så stegen blir jämna.
                e0, n0 = ned_from(home_lat, home_lon, a.lat, a.lon)
                e1, n1 = ned_from(home_lat, home_lon, b.lat, b.lon)
                e = e0 + t * (e1 - e0)
                n = n0 + t * (n1 - n0)
                m_lat, m_lon = _m_per_deg(home_lat)
                lat = home_lat + n / m_lat
                lon = home_lon + e / m_lon
                near = a.id if t < 0.5 else b.id
                # Stolpe om vi är inom en halvmeter från en stolpes station.
                pole_id = None
                if abs(station - acc) < 0.5:
                    pole_id = a.id
                elif abs(station - (acc + d)) < 0.5:
                    pole_id = b.id
                return lat, lon, pole_id
            acc += d
        last = poles[-1]
        return last.lat, last.lon, last.id

    points: list[PhotoPoint] = []
    for i, station in enumerate(stations, 1):
        lat, lon, pole_id = point_on_line(station)
        olat, olon = offset_of(lat, lon)
        is_pole = pole_id is not None
        # Avstånd till ledning och närmaste stolpe från den offset-punkten.
        d_line = signed_distance_to_line(olat, olon, poles, home_lat, home_lon)
        nearest, d_pole = nearest_pole(olat, olon, poles)
        points.append(
            PhotoPoint(
                seq=i,
                lat=olat,
                lon=olon,
                alt_m=alt,
                is_pole=is_pole,
                pole_id=pole_id if is_pole else None,
                station_m=station,
                hold_s=hover_s if is_pole else 0.0,
                dist_to_line_m=abs(d_line),
                dist_to_nearest_pole_m=d_pole,
            )
        )

    start = points[0]
    end = points[-1]
    return Plan(
        home_lat=home_lat,
        home_lon=home_lon,
        line_heading_deg=heading,
        offset_m=offset_m,
        offset_side=side,
        survey_alt_m=alt,
        speed_m_s=speed,
        camera_yaw_deg=cam_yaw,
        aircraft_yaw_deg=aircraft_yaw,
        bearing_to_line_deg=bearing_to_line,
        pole_hover_s=hover_s,
        photo_spacing_m=spacing,
        geofence_radius_m=fence_r,
        geofence_alt_max_m=fence_alt,
        poles=poles,
        points=points,
        dist_home_to_start_m=distance_m(home_lat, home_lon, start.lat, start.lon),
        dist_end_to_home_m=distance_m(end.lat, end.lon, home_lat, home_lon),
        survey_length_m=length,
    )


def signed_distance_to_line(
    lat: float, lon: float, poles: list[Pole], home_lat: float, home_lon: float
) -> float:
    """Tecken: positivt på samma sida som (line_heading + 90°), dvs. 'höger'."""
    e, n = ned_from(home_lat, home_lon, lat, lon)
    e0, n0 = ned_from(home_lat, home_lon, poles[0].lat, poles[0].lon)
    e1, n1 = ned_from(home_lat, home_lon, poles[-1].lat, poles[-1].lon)
    dx, dy = e1 - e0, n1 - n0
    seg = math.hypot(dx, dy)
    if seg <= 0:
        return math.hypot(e - e0, n - n0)
    # 2D-tväravstånd: höger är positivt (east,north) x (dx,dy) / |seg| med
    # tecken (e-e0, n-n0) × (dx,dy) = (e-e0)*dy - (n-n0)*dx? 
    # I EN-plan: cross = east_vec * north_dir - north_vec * east_dir, hmm.
    # Vektor längs linjen: (dx, dy) = (east, north). Normal åt höger:
    # heading+90 ⇒ (dy, -dx) om (east, north)... heading 45, +90 = 135:
    # unit line (sin45, cos45)=(0.707, 0.707); right (sin135, cos135)=(0.707, -0.707)
    # = (dy, -dx)? dy=0.707*seg, -dx=-0.707*seg. Yes (dy, -dx).
    # Signed distance along right-normal:
    rx, ry = dy / seg, -dx / seg
    return (e - e0) * rx + (n - n0) * ry


def nearest_pole(lat: float, lon: float, poles: list[Pole]) -> tuple[Pole, float]:
    best = poles[0]
    best_d = distance_m(lat, lon, best.lat, best.lon)
    for p in poles[1:]:
        d = distance_m(lat, lon, p.lat, p.lon)
        if d < best_d:
            best, best_d = p, d
    return best, best_d


def estimate_battery(plan: Plan, remaining_mah: float = CAPACITY_MAH) -> BatteryEstimate:
    alt = plan.survey_alt_m
    climb_s = alt / CLIMB_RATE_MS
    descent_s = alt / DESCENT_RATE_MS
    to_start_s = plan.dist_home_to_start_m / max(plan.speed_m_s, 0.1)
    survey_s = plan.survey_length_m / max(plan.speed_m_s, 0.1)
    hover_s = sum(p.hold_s for p in plan.points)
    rtl_s = plan.dist_end_to_home_m / max(plan.speed_m_s, 0.1)

    def mah(current_a: float, seconds: float) -> float:
        return current_a * seconds / 3600.0 * 1000.0

    takeoff = mah(CLIMB_CURRENT_A, climb_s)
    to_start = mah(CRUISE_CURRENT_A, to_start_s)
    survey = mah(CRUISE_CURRENT_A, survey_s)
    hover = mah(HOVER_CURRENT_A, hover_s)
    rtl = mah(CRUISE_CURRENT_A, rtl_s)
    descent = mah(HOVER_CURRENT_A, descent_s)
    total = takeoff + to_start + survey + hover + rtl + descent
    reserve = CAPACITY_MAH * RESERVE_FRAC
    leftover = remaining_mah - total - reserve
    ok = leftover >= 0
    time_s = climb_s + to_start_s + survey_s + hover_s + rtl_s + descent_s
    if ok:
        reason = (
            f"OK: beräknad förbrukning {total:.0f} mAh, 25 % reserv {reserve:.0f} mAh, "
            f"kvar efter uppdrag {leftover:.0f} mAh av {remaining_mah:.0f} mAh."
        )
    else:
        reason = (
            f"NEJ: remaining ({remaining_mah:.0f}) − kostnad ({total:.0f}) − "
            f"reserv ({reserve:.0f}) = {leftover:.0f} mAh < 0. Uppdraget flygs inte."
        )
    return BatteryEstimate(
        takeoff_mah=takeoff,
        to_start_mah=to_start,
        survey_cruise_mah=survey,
        hover_mah=hover,
        rtl_mah=rtl,
        descent_mah=descent,
        total_mah=total,
        reserve_mah=reserve,
        remaining_after_mah=leftover,
        ok=ok,
        reason=reason,
        time_s=time_s,
    )


def print_plan(plan: Plan, batt: BatteryEstimate) -> None:
    print("=== Inspektionsplan ===")
    print(f"  Hem:            {plan.home_lat:.7f}, {plan.home_lon:.7f}")
    print(f"  Ledning:        {len(plan.poles)} stolpar, {plan.survey_length_m:.1f} m, kurs {plan.line_heading_deg:.0f}°")
    print(f"  Offset:         {plan.offset_m:.1f} m åt {plan.offset_side} (sett längs ledningen)")
    print(f"  Höjd / fart:    {plan.survey_alt_m:.0f} m AGL, {plan.speed_m_s:.1f} m/s")
    print(f"  Kamera:         {plan.camera_yaw_deg:.0f}° relativt nosen")
    print(f"  Bäring till linjen (vinkelrätt): {plan.bearing_to_line_deg:.0f}°")
    print(f"  Farkostyaw:     {plan.aircraft_yaw_deg:.0f}°  "
          f"(så att kameran pekar mot linjen: {plan.aircraft_yaw_deg:.0f}{plan.camera_yaw_deg:+.0f} = {plan.bearing_to_line_deg:.0f}°)")
    print(f"  Hem → start:    {plan.dist_home_to_start_m:.1f} m")
    print(f"  Slut → hem:     {plan.dist_end_to_home_m:.1f} m")
    print(f"  Geofence:       cirkel {plan.geofence_radius_m:.0f} m, max {plan.geofence_alt_max_m:.0f} m AGL (bara SITL)")
    print(f"  Fotopunkter:    {len(plan.points)} "
          f"({sum(1 for p in plan.points if p.is_pole)} stolpar, "
          f"{sum(1 for p in plan.points if not p.is_pole)} mellan punkter)")
    print("  Stolpar:")
    for p in plan.poles:
        print(f"    #{p.id}  {p.lat:.7f}, {p.lon:.7f}  höjd {p.height_m:.0f} m")
    print("  Spår (offset):")
    for pt in plan.points:
        tag = f"stolpe {pt.pole_id}, hovra {pt.hold_s:.0f} s" if pt.is_pole else "foto längs linjen"
        print(
            f"    {pt.seq:2d}  s={pt.station_m:6.1f} m  "
            f"{pt.lat:.7f}, {pt.lon:.7f}  {tag}  "
            f"linjeavstånd {pt.dist_to_line_m:.1f} m"
        )
    print("=== Batterikalkyl (all-or-nothing, 25 % reserv) ===")
    print(f"  Start / stigning:     {batt.takeoff_mah:6.0f} mAh")
    print(f"  Ut till linjen:       {batt.to_start_mah:6.0f} mAh")
    print(f"  Inspektion (fart):    {batt.survey_cruise_mah:6.0f} mAh")
    print(f"  Hovring vid stolpar:  {batt.hover_mah:6.0f} mAh")
    print(f"  RTL (horisontellt):   {batt.rtl_mah:6.0f} mAh")
    print(f"  Nedstigning:          {batt.descent_mah:6.0f} mAh")
    print(f"  Summa:                {batt.total_mah:6.0f} mAh  (~{batt.time_s/60:.1f} min flygtid)")
    print(f"  {batt.reason}")


# ---------------------------------------------------------------------------
# MAVLink: färdplan och geofence
# ---------------------------------------------------------------------------

def _item(
    master,
    seq: int,
    command: int,
    p1=0, p2=0, p3=0, p4=0,
    lat=0.0, lon=0.0, alt=0.0,
    frame=None,
):
    if frame is None:
        frame = mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT
    return master.mav.mission_item_int_encode(
        master.target_system,
        master.target_component,
        seq,
        frame,
        command,
        0,
        1,
        float(p1), float(p2), float(p3), float(p4),
        int(round(lat * 1e7)),
        int(round(lon * 1e7)),
        float(alt),
        mavutil.mavlink.MAV_MISSION_TYPE_MISSION,
    )


def build_mission_items(master, plan: Plan) -> list:
    """Index 0 är hem (ignoreras av ArduPilot vid uppladdning, krävs av protokollet)."""
    M = mavutil.mavlink
    frame_do = M.MAV_FRAME_MISSION
    items = []
    items.append(_item(master, 0, M.MAV_CMD_NAV_WAYPOINT, lat=plan.home_lat, lon=plan.home_lon, alt=0))
    items.append(_item(
        master, 1, M.MAV_CMD_NAV_TAKEOFF,
        lat=plan.home_lat, lon=plan.home_lon, alt=plan.survey_alt_m,
    ))
    # typ 1 = groundspeed, värde i m/s (Copter 4.7).
    items.append(_item(master, 2, M.MAV_CMD_DO_CHANGE_SPEED, p1=1, p2=plan.speed_m_s, frame=frame_do))
    # Absolut yaw, kortaste vägen, 30 °/s.
    items.append(_item(
        master, 3, M.MAV_CMD_CONDITION_YAW,
        p1=plan.aircraft_yaw_deg, p2=30, p3=0, p4=0, frame=frame_do,
    ))
    seq = 4
    for pt in plan.points:
        items.append(_item(
            master, seq, M.MAV_CMD_NAV_WAYPOINT,
            p1=pt.hold_s, p2=2.0, p3=0, p4=plan.aircraft_yaw_deg,
            lat=pt.lat, lon=pt.lon, alt=pt.alt_m,
        ))
        seq += 1
        # param5 (index 4) = 1 tar ett kort. Syns som kamera-händelse i QGC om den lyssnar.
        items.append(_item(
            master, seq, M.MAV_CMD_DO_DIGICAM_CONTROL,
            p1=0, p2=0, p3=0, p4=0, frame=frame_do,
        ))
        # mission_item_int har bara 4 float-params innan x/y/z. DO_DIGICAM_CONTROL
        # använder param5 för avtryckare. Packa den i x? Nej – använd command_int
        # fel. I mission_item är param5/6/7 lat/lon/alt. ArduPilot mappar
        # DO_DIGICAM_CONTROL param5 från ... we need to put shoot=1 in the right place.
        seq += 1
    items.append(_item(master, seq, M.MAV_CMD_NAV_RETURN_TO_LAUNCH))
    # Rätta seq efter omstuvning
    for i, it in enumerate(items):
        it.seq = i
    return items


# DIGICAM: I MAVLink är param5 "shoot command". I mission_item_int ligger
# param5/6/7 i x/y/z-fälten för kommandon utan position. Sätt x=1 för avtryckare.
def _patch_digicam_items(items) -> None:
    for it in items:
        if it.command == mavutil.mavlink.MAV_CMD_DO_DIGICAM_CONTROL:
            it.x = 1  # param5 = shoot
            it.y = 0
            it.z = 0


def upload_mission(master, items, timeout: float = 30.0) -> None:
    typ = mavutil.mavlink.MAV_MISSION_TYPE_MISSION
    print(f"Rensar gammal färdplan och laddar upp {len(items)} punkter (inkl. hem på index 0) ...")
    master.mav.mission_clear_all_send(master.target_system, master.target_component, typ)
    ack = master.recv_match(type="MISSION_ACK", blocking=True, timeout=3)
    if ack is not None:
        print(f"  clear ACK type={ack.type}")
    time.sleep(0.3)
    master.mav.mission_count_send(master.target_system, master.target_component, len(items), typ)
    pending = set(range(len(items)))
    t0 = time.time()
    while pending:
        if time.time() - t0 > timeout:
            raise RuntimeError(f"Timeout vid uppladdning, kvar: {sorted(pending)}")
        msg = master.recv_match(
            type=["MISSION_REQUEST", "MISSION_REQUEST_INT", "MISSION_ACK"],
            blocking=True,
            timeout=1.0,
        )
        if msg is None:
            continue
        kind = msg.get_type()
        if kind == "MISSION_ACK":
            # Kan vara en överbliven ACK; hoppa över om vi inte är klara.
            if not pending and msg.type == mavutil.mavlink.MAV_MISSION_ACCEPTED:
                print("  Uppladdning accepterad.")
                return
            if msg.type != mavutil.mavlink.MAV_MISSION_ACCEPTED and getattr(msg, "mission_type", typ) == typ:
                raise RuntimeError(f"Färdplanen avvisades: MISSION_ACK type={msg.type}")
            continue
        seq = int(msg.seq)
        if seq < 0 or seq >= len(items):
            print(f"  (oväntad förfrågan om seq {seq}, hoppar över)")
            continue
        items[seq].pack(master.mav)
        master.mav.send(items[seq])
        pending.discard(seq)
        print(f"  skickade {seq}/{len(items)-1}  cmd={items[seq].command}")
        t0 = time.time()  # förläng timeout vid livstecken
    # Vänta på slut-ACK.
    ack = master.recv_match(type="MISSION_ACK", blocking=True, timeout=5)
    if ack is None:
        print("  (ingen slut-ACK, fortsätter ändå)")
    elif ack.type != mavutil.mavlink.MAV_MISSION_ACCEPTED:
        raise RuntimeError(f"Färdplanen avvisades: type={ack.type}")
    else:
        print("  Uppladdning accepterad.")
    # Börja från början (index 0 ⇒ ArduPilot startar på 1).
    master.mav.mission_set_current_send(master.target_system, master.target_component, 0)


def set_sim_geofence(master, plan: Plan) -> dict:
    """Sätter cirkel + maxhöjd i SITL. Rör inte den riktiga FC:n."""
    previous = {}
    updates = {
        "FENCE_TYPE": float(FENCE_TYPE_ALT_AND_CIRCLE),
        "FENCE_RADIUS": float(plan.geofence_radius_m),
        "FENCE_ALT_MAX": float(plan.geofence_alt_max_m),
        "FENCE_ACTION": float(FENCE_ACTION_RTL),
        "FENCE_ENABLE": 1.0,
    }
    print("Sätter geofence i SITL "
          f"(cirkel {plan.geofence_radius_m:.0f} m, max {plan.geofence_alt_max_m:.0f} m) ...")
    for name, value in updates.items():
        old = get_param(master, name, timeout=2.0)
        previous[name] = old
        set_param(master, name, value)
    command_long(master, mavutil.mavlink.MAV_CMD_DO_FENCE_ENABLE, 1)
    return previous


# ---------------------------------------------------------------------------
# Flygning
# ---------------------------------------------------------------------------

def request_extra_messages(master) -> None:
    for mid in (
        mavutil.mavlink.MAVLINK_MSG_ID_ATTITUDE,
        mavutil.mavlink.MAVLINK_MSG_ID_MISSION_CURRENT,
        mavutil.mavlink.MAVLINK_MSG_ID_MISSION_ITEM_REACHED,
        mavutil.mavlink.MAVLINK_MSG_ID_CAMERA_FEEDBACK,
        mavutil.mavlink.MAVLINK_MSG_ID_NAV_CONTROLLER_OUTPUT,
    ):
        try:
            master.mav.command_long_send(
                master.target_system, master.target_component,
                mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL,
                0, mid, 200000, 0, 0, 0, 0, 0,
            )
        except Exception:
            pass


def poll_extra(master, state: dict, timeout: float, hold_rc: bool, throttle: int) -> None:
    base_poll(master, state, timeout, hold_rc=hold_rc, throttle=throttle)
    # base_poll har redan tömt de flesta meddelandena. Vi gör ett extra
    # icke-blockerande svep efter mer specifika typ-matchningar i nästa recv.
    # (heading/yaw kommer från VFR_HUD i base_poll.)


class FlightLog:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._fh = path.open("w", newline="")
        self.fields = [
            "t_s", "phase", "mode", "alt_m", "battery_pct", "voltage_v", "current_a",
            "heading", "lat", "lon", "dist_to_line_m", "dist_to_nearest_pole_m",
            "nearest_pole", "mission_seq", "armed", "event",
        ]
        self._w = csv.DictWriter(self._fh, fieldnames=self.fields)
        self._w.writeheader()
        self.rows: list[dict] = []

    def write(self, t0: float, phase: str, state: dict, plan: Plan, event: str = "") -> dict:
        lat = state.get("lat", float("nan"))
        lon = state.get("lon", float("nan"))
        d_line = d_pole = nearest = float("nan")
        pole_id = ""
        if isinstance(lat, float) and not math.isnan(lat):
            d_line = signed_distance_to_line(lat, lon, plan.poles, plan.home_lat, plan.home_lon)
            p, d_pole = nearest_pole(lat, lon, plan.poles)
            pole_id = p.id
        row = {
            "t_s": f"{time.time() - t0:.2f}",
            "phase": phase,
            "mode": state.get("mode") or "",
            "alt_m": _fmt(state.get("alt_m"), 2),
            "battery_pct": _fmt(state.get("battery_pct"), 1),
            "voltage_v": _fmt(state.get("voltage_v"), 2),
            "current_a": _fmt(state.get("current_a"), 2),
            "heading": _fmt(state.get("heading"), 1),
            "lat": _fmt(lat, 7),
            "lon": _fmt(lon, 7),
            "dist_to_line_m": _fmt(d_line, 2),
            "dist_to_nearest_pole_m": _fmt(d_pole, 2),
            "nearest_pole": pole_id,
            "mission_seq": state.get("mission_seq", ""),
            "armed": int(bool(state.get("armed"))),
            "event": event,
        }
        self._w.writerow(row)
        self._fh.flush()
        numeric = {
            "t_s": float(row["t_s"]),
            "phase": phase,
            "event": event,
            "alt_m": _num(row["alt_m"]),
            "battery_pct": _num(row["battery_pct"]),
            "heading": _num(row["heading"]),
            "lat": _num(row["lat"]),
            "lon": _num(row["lon"]),
            "dist_to_line_m": _num(row["dist_to_line_m"]),
            "dist_to_nearest_pole_m": _num(row["dist_to_nearest_pole_m"]),
            "mode": row["mode"],
        }
        self.rows.append(numeric)
        return numeric

    def close(self) -> None:
        self._fh.close()


def _fmt(v, n) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    if isinstance(v, (int, float)):
        return f"{float(v):.{n}f}"
    return str(v)


def _num(s) -> float:
    try:
        return float(s) if s != "" else float("nan")
    except (TypeError, ValueError):
        return float("nan")


def maybe_log_photo(plan: Plan, state: dict, taken: set[int]) -> PhotoPoint | None:
    lat, lon = state.get("lat"), state.get("lon")
    alt = state.get("alt_m")
    if not isinstance(lat, float) or math.isnan(lat) or not isinstance(alt, float):
        return None
    if abs(alt - plan.survey_alt_m) > ALT_SURVEY_TOL_M:
        return None
    best = None
    best_d = PHOTO_ARRIVAL_M
    for pt in plan.points:
        if pt.seq in taken:
            continue
        d = distance_m(lat, lon, pt.lat, pt.lon)
        if d < best_d:
            best, best_d = pt, d
    return best


def run_flight(conn: str, plan: Plan, batt: BatteryEstimate, csv_path: Path, wait_qgc: float, reset_batt: bool) -> int:
    t0 = time.time()
    log = FlightLog(csv_path)
    state: dict = {
        "mode": None, "armed": False,
        "alt_m": float("nan"), "battery_pct": float("nan"),
        "voltage_v": float("nan"), "current_a": float("nan"),
        "heading": float("nan"), "lat": float("nan"), "lon": float("nan"),
        "fix_type": None, "ekf_flags": None, "landed_state": None,
        "mission_seq": "",
    }
    summary: dict = {"ok": False}
    previous_params: dict = {}
    yaw_prev = None
    speed_prev = None
    photos: list[dict] = []
    taken: set[int] = set()
    failsafes: list[str] = []
    path_m = 0.0
    last_ll: tuple[float, float] | None = None
    master = None

    def tick(phase: str, hold_rc=True, throttle=1500, event="") -> None:
        nonlocal path_m, last_ll
        poll_extra(master, state, 0.3, hold_rc=hold_rc, throttle=throttle)
        # Plocka upp mission/kamera som kan ha kommit in mellan varven:
        # base_poll äter meddelanden, så vi lyssnar löpande via extra typ-koll
        # i en kort non-blocking loop already done. mission_seq sätts nedan
        # om vi sett MISSION_CURRENT i en utökad poll – patch: läs latest.
        lat, lon = state.get("lat"), state.get("lon")
        if isinstance(lat, float) and not math.isnan(lat):
            if last_ll is not None:
                path_m += distance_m(last_ll[0], last_ll[1], lat, lon)
            last_ll = (lat, lon)
        log.write(t0, phase, state, plan, event=event)

    try:
        master = connect(conn)
        request_extra_messages(master)
        tick("connect", hold_rc=False)

        # Vänta på GPS/EKF.
        deadline = time.time() + 60
        while time.time() < deadline:
            tick("wait_fix", throttle=1000)
            if gps_ok(state) and ekf_ok(state):
                break
        else:
            raise RuntimeError("GPS-fix eller EKF blev inte redo inom 60 s")
        print("GPS och EKF redo.")

        yaw_prev = get_param(master, "WP_YAW_BEHAVIOR")
        speed_prev = get_param(master, "WP_SPD")
        print(f"Sätter WP_YAW_BEHAVIOR=0 (behåll CONDITION_YAW) och WP_SPD={plan.speed_m_s}")
        set_param(master, "WP_YAW_BEHAVIOR", 0)
        set_param(master, "WP_SPD", float(plan.speed_m_s))

        previous_params = set_sim_geofence(master, plan)

        items = build_mission_items(master, plan)
        _patch_digicam_items(items)
        upload_mission(master, items)

        print(f"Väntar {wait_qgc:.0f} s så att QGroundControl hinner synka färdplanen ...")
        wait_end = time.time() + max(0.0, wait_qgc)
        while time.time() < wait_end:
            tick("wait_qgc", throttle=1000)
        print("Klar att starta.")

        if reset_batt:
            reset_sitl_battery(master)
            tick("battery_reset", throttle=1000)
        summary["batt_start"] = state.get("battery_pct")
        summary["volt_start"] = state.get("voltage_v")

        # All-or-nothing på nytt med rapporterad nivå om den inte är 100.
        pct = state.get("battery_pct")
        remaining = CAPACITY_MAH if not isinstance(pct, float) else CAPACITY_MAH * pct / 100.0
        batt_now = estimate_battery(plan, remaining_mah=remaining)
        summary["preflight_estimate_mah"] = batt_now.total_mah
        if not batt_now.ok:
            print(batt_now.reason)
            summary["error"] = batt_now.reason
            return 2

        print("Sätter GUIDED och armar")
        set_mode(master, "GUIDED")
        deadline = time.time() + 15
        while time.time() < deadline:
            tick("guided", throttle=1000)
            if state.get("mode") == "GUIDED":
                break
        else:
            raise RuntimeError("kom inte in i GUIDED")

        master.mav.command_long_send(
            master.target_system, master.target_component,
            mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
            0, 1, 0, 0, 0, 0, 0, 0,
        )
        deadline = time.time() + 20
        while time.time() < deadline:
            tick("arm", throttle=1000)
            if state.get("armed"):
                break
        else:
            raise RuntimeError("arming misslyckades (kolla prearm-meddelanden ovan)")
        print("Armad. Startar AUTO-färdplanen.")

        set_mode(master, "AUTO")
        t_air = time.time()
        deadline = time.time() + 20
        while time.time() < deadline:
            tick("auto_enter", throttle=1500)
            if state.get("mode") == "AUTO":
                break
        else:
            raise RuntimeError("kom inte in i AUTO")

        # Flyg tills landad och disarmad, eller timeout.
        timeout = 10 * 60
        last_print = 0.0
        survey_alts: list[float] = []
        while True:
            tick("fly", throttle=1500)
            now = time.time()
            mode = state.get("mode") or ""
            # Fånga failsafe-lägen.
            if mode in ("RTL", "LAND", "BRAKE", "SMART_RTL", "QRTL") and mode not in failsafes:
                # RTL i slutet av uppdraget är förväntat – markera bara som
                # oväntat om vi inte är nära slutet (sista punkten / hemåt).
                if mode != "RTL" or (state.get("alt_m") or 0) > 1 and len(taken) < len(plan.points):
                    # Kan vara planerat RTL efter sista fotot. Kolla tagna foton.
                    if len(taken) >= len(plan.points) or mode in ("LAND", "BRAKE"):
                        pass
                    elif mode in ("BRAKE", "SMART_RTL"):
                        failsafes.append(mode)
                        print(f"  Oväntat läge {mode}")
            pt = maybe_log_photo(plan, state, taken)
            if pt is not None:
                taken.add(pt.seq)
                d_line = signed_distance_to_line(
                    state["lat"], state["lon"], plan.poles, plan.home_lat, plan.home_lon
                )
                _, d_pole = nearest_pole(state["lat"], state["lon"], plan.poles)
                photo = {
                    "seq": pt.seq,
                    "is_pole": pt.is_pole,
                    "pole_id": pt.pole_id,
                    "t_s": now - t0,
                    "lat": state["lat"],
                    "lon": state["lon"],
                    "alt_m": state.get("alt_m"),
                    "heading": state.get("heading"),
                    "camera_bearing": wrap_deg((state.get("heading") or 0) + plan.camera_yaw_deg),
                    "dist_to_line_m": abs(d_line),
                    "signed_dist_to_line_m": d_line,
                    "dist_to_nearest_pole_m": d_pole,
                }
                photos.append(photo)
                log.write(t0, "fly", state, plan, event=f"photo:{pt.seq}{'pole'+str(pt.pole_id) if pt.is_pole else ''}")
                tag = f"stolpe {pt.pole_id}" if pt.is_pole else f"s={pt.station_m:.0f} m"
                print(
                    f"  FOTO {len(photos)}/{len(plan.points)}  {tag}  "
                    f"alt={photo['alt_m']:.1f} m  linje={photo['dist_to_line_m']:.1f} m  "
                    f"stolpe={photo['dist_to_nearest_pole_m']:.1f} m  "
                    f"nos={photo['heading']:.0f}°  kamera={photo['camera_bearing']:.0f}°"
                )

            alt = state.get("alt_m")
            if (
                isinstance(alt, float)
                and not math.isnan(alt)
                and len(taken) > 0
                and abs(alt - plan.survey_alt_m) <= ALT_SURVEY_TOL_M
            ):
                # Höjdband bara runt inspektionshöjden, inte RTL-nedstigningen.
                survey_alts.append(alt)

            landed = (not state.get("armed")) and (
                (state.get("alt_m") or 99) < 1.0
                or state.get("landed_state") == mavutil.mavlink.MAV_LANDED_STATE_ON_GROUND
            )
            if landed and now - t_air > 15:
                log.write(t0, "landed", state, plan)
                print("Landad och disarmad.")
                break
            if now - t_air > timeout:
                raise RuntimeError(f"Timeout efter {timeout:.0f} s, läge={mode} alt={alt}")
            if now - last_print >= 8:
                print(
                    f"  t={now-t0:6.1f}s  mode={mode:8s}  alt={state.get('alt_m', float('nan')):5.1f} m  "
                    f"batt={state.get('battery_pct', float('nan')):5.1f}%  "
                    f"foton={len(photos)}/{len(plan.points)}"
                )
                last_print = now

        summary["ok"] = True
        summary["t_total_s"] = time.time() - t0
        summary["t_air_s"] = time.time() - t_air
        summary["batt_end"] = state.get("battery_pct")
        summary["volt_end"] = state.get("voltage_v")
        summary["photos"] = len(photos)
        summary["photos_planned"] = len(plan.points)
        summary["path_m"] = path_m
        if photos:
            dists = [p["dist_to_line_m"] for p in photos]
            summary["photo_dist_to_line_min_m"] = min(dists)
            summary["photo_dist_to_line_max_m"] = max(dists)
            # Tecken: negativt skulle betyda fel sida / över ledningen.
            signed = [p["signed_dist_to_line_m"] for p in photos]
            summary["photo_signed_dist_min_m"] = min(signed)
            summary["photo_signed_dist_max_m"] = max(signed)
        if survey_alts:
            summary["survey_alt_min_m"] = min(survey_alts)
            summary["survey_alt_max_m"] = max(survey_alts)
        if isinstance(summary.get("batt_start"), (int, float)) and isinstance(summary.get("batt_end"), (int, float)):
            used_pp = summary["batt_start"] - summary["batt_end"]
            summary["batt_used_pp"] = used_pp
            summary["batt_used_mah"] = used_pp / 100.0 * CAPACITY_MAH
        summary["failsafes"] = failsafes
        return 0
    except Exception as exc:
        summary["ok"] = False
        summary["error"] = str(exc)
        summary["t_total_s"] = time.time() - t0
        print(f"MISSLYCKADES: {exc}", file=sys.stderr)
        return 1
    finally:
        if master is not None:
            try:
                release_rc(master)
            except Exception:
                pass
            # Återställ yaw/fart så senare tester inte överraskas. Lämna geofencen på
            # så att den syns i QGC efter flygningen (bara SITL).
            try:
                if yaw_prev is not None:
                    set_param(master, "WP_YAW_BEHAVIOR", float(yaw_prev))
                if speed_prev is not None:
                    set_param(master, "WP_SPD", float(speed_prev))
            except Exception as exc:
                print(f"  (kunde inte återställa WP-parametrar: {exc})")
        log.close()
        print()
        print("=== Inspektionsresultat ===")
        print(f"CSV: {csv_path}")
        if summary.get("t_air_s") is not None:
            print(f"  Flygtid (armad→landad): {summary['t_air_s']:.1f} s  ({summary['t_air_s']/60:.2f} min)")
        if summary.get("t_total_s") is not None:
            print(f"  Total tid inkl. väntan: {summary['t_total_s']:.1f} s")
        if summary.get("path_m") is not None:
            print(f"  Tillryggalagd sträcka (GPS): {summary['path_m']:.1f} m")
        print(f"  Foton: {summary.get('photos', 0)}/{summary.get('photos_planned', len(plan.points))}")
        if "photo_dist_to_line_min_m" in summary:
            print(
                f"  Avstånd till ledningen vid foto: "
                f"{summary['photo_dist_to_line_min_m']:.1f}–{summary['photo_dist_to_line_max_m']:.1f} m "
                f"(mål {plan.offset_m:.0f} m, aldrig över linjen om min>5 m och samma tecken)"
            )
            print(
                f"  Signerat linjeavstånd (positivt = offset-sidan): "
                f"{summary['photo_signed_dist_min_m']:.1f}–{summary['photo_signed_dist_max_m']:.1f} m"
            )
        if "survey_alt_min_m" in summary:
            print(
                f"  Höjd under inspektion: "
                f"{summary['survey_alt_min_m']:.1f}–{summary['survey_alt_max_m']:.1f} m  "
                f"(mål {plan.survey_alt_m:.0f} m)"
            )
        est = summary.get("preflight_estimate_mah")
        used = summary.get("batt_used_mah")
        if est is not None:
            print(f"  Batteri, kalkyl före start: {est:.0f} mAh")
        if used is not None:
            print(
                f"  Batteri, verklig förbrukning: {used:.0f} mAh  "
                f"({summary.get('batt_start'):.0f} % → {summary.get('batt_end'):.0f} %)"
            )
            if est:
                print(f"  Avvikelse kalkyl/verklig: {used - est:+.0f} mAh")
        if summary.get("failsafes"):
            print(f"  Oväntade lägen: {summary['failsafes']}")
        else:
            print("  Failsafe: ingen oväntad (RTL i slutet är en del av färdplanen)")
        if summary.get("ok"):
            print("  Status: LYCKADES")
        else:
            print(f"  Status: MISSLYCKADES ({summary.get('error')})")
        summary_path = csv_path.with_suffix(".summary.txt")
        # Gör fotolistan serialiserbar.
        summary["photo_list"] = photos
        with summary_path.open("w", encoding="utf-8") as fh:
            for k, v in summary.items():
                fh.write(f"{k}={v}\n")
        print(f"Sammanfattning: {summary_path}")


def main() -> int:
    p = argparse.ArgumentParser(description="Simulerad ledningsinspektion för SO1V6 SITL")
    p.add_argument("--conn", default=DEFAULT_CONN, help=f"MAVLink-anslutning (standard {DEFAULT_CONN})")
    p.add_argument("--line", default=str(DEFAULT_LINE), help="JSON med stolplinjen")
    p.add_argument("--csv", default=str(DEFAULT_CSV), help="CSV-logg")
    p.add_argument("--dry-run", action="store_true", help="Visa plan och batterikalkyl, flyg inte")
    p.add_argument("--wait-qgc", type=float, default=20.0, help="Sekunder att vänta efter uppladdning (standard 20)")
    p.add_argument(
        "--no-reset-battery",
        dest="reset_battery",
        action="store_false",
        help="Behåll aktuellt batteri (standard är att nollställa till 100 %)",
    )
    p.set_defaults(reset_battery=True)
    args = p.parse_args()

    cfg = load_line(Path(args.line))
    plan = build_plan(cfg)
    batt = estimate_battery(plan)
    print_plan(plan, batt)
    if args.dry_run:
        return 0 if batt.ok else 2
    if not batt.ok:
        print("Avbryter före anslutning: batterikalkylen går inte ihop.")
        return 2
    return run_flight(args.conn, plan, batt, Path(args.csv), args.wait_qgc, args.reset_battery)


if __name__ == "__main__":
    sys.exit(main())
