"""Bygg inspektions- och friplansrutter, plus preflight-kontroller."""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

from core.battery import (
    CAPACITY_MAH,
    SITL_INSPECT_CORRECTION,
    BatteryEstimate,
    estimate_battery,
    CLIMB_RATE_MS,
    DESCENT_RATE_MS,
)
from core.geo import (
    bearing_deg,
    distance_m,
    latlon_from_ned,
    ned_from,
    offset_latlon,
    wrap_deg,
)

DEFAULT_HOME_LAT = 64.7507
DEFAULT_HOME_LON = 20.9528
DEFAULT_HOME_ALT_M = 20.0
OPEN_CATEGORY_ALT_MAX_M = 120.0
GEOFENCE_RADIUS_M = 400.0
GEOFENCE_ALT_MAX_M = 120.0


@dataclass
class Pole:
    id: int
    lat: float
    lon: float
    height_m: float = 12.0


@dataclass
class PhotoPoint:
    seq: int
    lat: float
    lon: float
    alt_m: float
    is_pole: bool
    pole_id: int | None
    station_m: float
    hold_s: float
    dist_to_line_m: float
    dist_to_nearest_pole_m: float
    aircraft_yaw_deg: float = 0.0
    heading_deg: float = 0.0


@dataclass
class Plan:
    mode: str
    home_lat: float
    home_lon: float
    home_alt_m: float
    home_source: str  # "user" eller "auto"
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
    rtl_at_end: bool
    poles: list[Pole]
    points: list[PhotoPoint]
    dist_home_to_start_m: float
    dist_end_to_home_m: float
    survey_length_m: float
    track_length_m: float  # längd längs det faktiska flygspåret (offset eller fria punkter)

    def to_dict(self) -> dict:
        d = asdict(self)
        return d


@dataclass
class Check:
    id: str
    ok: bool
    label: str
    detail: str
    short: str = ""


@dataclass
class Preflight:
    ok: bool
    checks: list[Check]
    battery: BatteryEstimate
    distance_m: float
    time_s: float
    max_home_dist_m: float
    reasons: list[str] = field(default_factory=list)


def fmt_m(meters: float) -> str:
    """Heltal med mellanslag som tusentalsavgränsare (4 559)."""
    return f"{int(round(meters)):,}".replace(",", " ")


def user_home_specified(cfg: dict) -> bool:
    """True om anroparen uttryckligen valt hem. source=auto betyder nej.

    Äldre JSON (t.ex. line_demo) skickar lat/lon utan source och räknas som valt.
    """
    home = cfg.get("home") or {}
    source = str(home.get("source") or cfg.get("home_source") or "").lower()
    if source == "auto":
        return False
    if source == "user" or home.get("set") is True:
        return True
    if "lat" in home and "lon" in home:
        return True
    return False


def auto_home_ledning(poles: list[Pole], offset_m: float, side: str, heading_override) -> tuple[float, float]:
    """Startpunkt = 40 m bakom början av offset-spåret, längs ledningen bakåt."""
    if len(poles) < 2:
        raise ValueError("Ledningen måste ha minst två stolpar.")
    heading = (
        float(heading_override)
        if heading_override is not None
        else bearing_deg(poles[0].lat, poles[0].lon, poles[1].lat, poles[1].lon)
    )
    sign = 1.0 if side == "right" else -1.0
    olat, olon = offset_latlon(poles[0].lat, poles[0].lon, wrap_deg(heading + 90.0 * sign), offset_m)
    return offset_latlon(olat, olon, wrap_deg(heading + 180.0), 40.0)


def resolve_home(cfg: dict, *, poles: list[Pole] | None = None, waypoints: list | None = None) -> tuple[float, float, float, str]:
    """Returnerar (lat, lon, alt_m, source). Kastar om hem inte kan härledas."""
    home = cfg.get("home") or {}
    alt = float(home.get("alt_m", cfg.get("home_alt_m", DEFAULT_HOME_ALT_M)))
    if user_home_specified(cfg):
        return float(home["lat"]), float(home["lon"]), alt, "user"
    raise ValueError("Startpunkt saknas. Klicka på kartan för att sätta hem först.")


def load_defaults(cfg: dict) -> dict:
    params = cfg.get("params") or cfg
    return {
        "offset_m": float(params.get("offset_m", cfg.get("offset_m", 25))),
        "offset_side": str(params.get("offset_side", cfg.get("offset_side", "right"))).lower(),
        "survey_alt_m": float(params.get("survey_alt_m", cfg.get("survey_alt_m", 30))),
        "speed_m_s": float(params.get("speed_m_s", cfg.get("speed_m_s", 5))),
        "camera_yaw_deg": float(params.get("camera_yaw_deg", cfg.get("camera_yaw_deg", -30))),
        "pole_hover_s": float(params.get("pole_hover_s", cfg.get("pole_hover_s", 3))),
        "photo_spacing_m": float(params.get("photo_spacing_m", cfg.get("photo_spacing_m", 20))),
        "geofence_radius_m": float(params.get("geofence_radius_m", cfg.get("geofence_radius_m", GEOFENCE_RADIUS_M))),
        "geofence_alt_max_m": float(params.get("geofence_alt_max_m", cfg.get("geofence_alt_max_m", GEOFENCE_ALT_MAX_M))),
        "rtl_at_end": bool(params.get("rtl_at_end", cfg.get("rtl_at_end", True))),
        "line_heading_deg": params.get("line_heading_deg", cfg.get("line_heading_deg")),
    }


def signed_distance_to_line(
    lat: float, lon: float, poles: list[Pole], home_lat: float, home_lon: float
) -> float:
    """Tecken: positivt på 'höger' sida sett längs första→sista stolpen."""
    if len(poles) < 2:
        return 0.0
    e, n = ned_from(home_lat, home_lon, lat, lon)
    e0, n0 = ned_from(home_lat, home_lon, poles[0].lat, poles[0].lon)
    e1, n1 = ned_from(home_lat, home_lon, poles[-1].lat, poles[-1].lon)
    dx, dy = e1 - e0, n1 - n0
    seg = math.hypot(dx, dy)
    if seg <= 0:
        return math.hypot(e - e0, n - n0)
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


def _yaw_for_heading(heading: float, side: str, cam_yaw: float) -> tuple[float, float]:
    sign = 1.0 if side == "right" else -1.0
    bearing_to_line = wrap_deg(heading - 90.0 * sign)
    aircraft_yaw = wrap_deg(bearing_to_line - cam_yaw)
    return aircraft_yaw, bearing_to_line


def build_plan(cfg: dict) -> Plan:
    """Ledningsplan: offset-spår parallellt med stolplinjen, foto vid stolpar och var N m."""
    p = load_defaults(cfg)
    raw_poles = cfg.get("poles") or []
    if len(raw_poles) < 2:
        raise ValueError("Ledningen måste ha minst två stolpar.")
    poles = [
        Pole(
            int(x.get("id", i + 1)),
            float(x["lat"]),
            float(x["lon"]),
            float(x.get("height_m", 12)),
        )
        for i, x in enumerate(raw_poles)
    ]
    heading_override = p["line_heading_deg"]
    overall_heading = (
        float(heading_override)
        if heading_override is not None
        else bearing_deg(poles[0].lat, poles[0].lon, poles[-1].lat, poles[-1].lon)
    )
    side = p["offset_side"]
    if side not in ("right", "left"):
        raise ValueError("offset_side måste vara 'right' eller 'left'")
    cam_yaw = p["camera_yaw_deg"]
    alt = p["survey_alt_m"]
    spacing = p["photo_spacing_m"]
    if spacing <= 0:
        raise ValueError("Fotointervallet måste vara större än 0 m.")
    hover_s = p["pole_hover_s"]
    offset_m = p["offset_m"]
    home_lat, home_lon, home_alt_m, home_source = resolve_home(cfg, poles=poles)

    default_yaw, default_bearing = _yaw_for_heading(overall_heading, side, cam_yaw)

    segs: list[tuple[Pole, Pole, float, float]] = []
    length = 0.0
    for a, b in zip(poles, poles[1:]):
        d = distance_m(a.lat, a.lon, b.lat, b.lon)
        hdg = bearing_deg(a.lat, a.lon, b.lat, b.lon)
        segs.append((a, b, d, hdg))
        length += d
    if length <= 0:
        raise ValueError("Stolparna ligger på samma punkt.")

    stations: list[float] = []
    s = 0.0
    while s < length - 0.01:
        stations.append(round(s, 3))
        s += spacing
    if not stations or abs(stations[-1] - length) > 0.05:
        stations.append(round(length, 3))

    def point_on_line(station: float) -> tuple[float, float, int | None, float]:
        acc = 0.0
        for a, b, d, hdg in segs:
            if station <= acc + d + 1e-6:
                t = 0.0 if d <= 0 else (station - acc) / d
                t = min(1.0, max(0.0, t))
                e0, n0 = ned_from(home_lat, home_lon, a.lat, a.lon)
                e1, n1 = ned_from(home_lat, home_lon, b.lat, b.lon)
                e = e0 + t * (e1 - e0)
                n = n0 + t * (n1 - n0)
                lat, lon = latlon_from_ned(home_lat, home_lon, e, n)
                pole_id = None
                if abs(station - acc) < 0.5:
                    pole_id = a.id
                elif abs(station - (acc + d)) < 0.5:
                    pole_id = b.id
                return lat, lon, pole_id, hdg
            acc += d
        last = poles[-1]
        return last.lat, last.lon, last.id, segs[-1][3]

    points: list[PhotoPoint] = []
    for i, station in enumerate(stations, 1):
        lat, lon, pole_id, hdg = point_on_line(station)
        sign = 1.0 if side == "right" else -1.0
        olat, olon = offset_latlon(lat, lon, wrap_deg(hdg + 90.0 * sign), offset_m)
        yaw, _bearing = _yaw_for_heading(hdg, side, cam_yaw)
        is_pole = pole_id is not None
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
                aircraft_yaw_deg=yaw,
                heading_deg=hdg,
            )
        )

    start, end = points[0], points[-1]
    track = 0.0
    for a, b in zip(points, points[1:]):
        track += distance_m(a.lat, a.lon, b.lat, b.lon)

    return Plan(
        mode="ledning",
        home_lat=home_lat,
        home_lon=home_lon,
        home_alt_m=home_alt_m,
        home_source=home_source,
        line_heading_deg=overall_heading,
        offset_m=offset_m,
        offset_side=side,
        survey_alt_m=alt,
        speed_m_s=p["speed_m_s"],
        camera_yaw_deg=cam_yaw,
        aircraft_yaw_deg=default_yaw,
        bearing_to_line_deg=default_bearing,
        pole_hover_s=hover_s,
        photo_spacing_m=spacing,
        geofence_radius_m=p["geofence_radius_m"],
        geofence_alt_max_m=p["geofence_alt_max_m"],
        rtl_at_end=True if p["rtl_at_end"] else True,  # v1: alltid på
        poles=poles,
        points=points,
        dist_home_to_start_m=distance_m(home_lat, home_lon, start.lat, start.lon),
        dist_end_to_home_m=distance_m(end.lat, end.lon, home_lat, home_lon),
        survey_length_m=length,
        track_length_m=track,
    )


def build_free_plan(cfg: dict) -> Plan:
    """Fria vägpunkter i den ordning de angavs."""
    p = load_defaults(cfg)
    raw = cfg.get("waypoints") or cfg.get("points") or []
    if len(raw) < 1:
        raise ValueError("Lägg minst en vägpunkt.")
    alt = p["survey_alt_m"]
    home_lat, home_lon, home_alt_m, home_source = resolve_home(cfg, waypoints=raw)
    points: list[PhotoPoint] = []
    prev = None
    station = 0.0
    for i, x in enumerate(raw, 1):
        lat, lon = float(x["lat"]), float(x["lon"])
        if prev is not None:
            station += distance_m(prev[0], prev[1], lat, lon)
        hdg = bearing_deg(prev[0], prev[1], lat, lon) if prev is not None else 0.0
        points.append(
            PhotoPoint(
                seq=i,
                lat=lat,
                lon=lon,
                alt_m=float(x.get("alt_m", alt)),
                is_pole=False,
                pole_id=None,
                station_m=station,
                hold_s=float(x.get("hold_s", 0.0)),
                dist_to_line_m=0.0,
                dist_to_nearest_pole_m=0.0,
                aircraft_yaw_deg=0.0,
                heading_deg=hdg,
            )
        )
        prev = (lat, lon)
    start, end = points[0], points[-1]
    return Plan(
        mode="fria",
        home_lat=home_lat,
        home_lon=home_lon,
        home_alt_m=home_alt_m,
        home_source=home_source,
        line_heading_deg=start.heading_deg,
        offset_m=0.0,
        offset_side="right",
        survey_alt_m=alt,
        speed_m_s=p["speed_m_s"],
        camera_yaw_deg=p["camera_yaw_deg"],
        aircraft_yaw_deg=0.0,
        bearing_to_line_deg=0.0,
        pole_hover_s=0.0,
        photo_spacing_m=p["photo_spacing_m"],
        geofence_radius_m=p["geofence_radius_m"],
        geofence_alt_max_m=p["geofence_alt_max_m"],
        rtl_at_end=True,
        poles=[],
        points=points,
        dist_home_to_start_m=distance_m(home_lat, home_lon, start.lat, start.lon),
        dist_end_to_home_m=distance_m(end.lat, end.lon, home_lat, home_lon),
        survey_length_m=station,
        track_length_m=station,
    )


def plan_from_route(route: dict) -> Plan:
    mode = str(route.get("mode") or "ledning").lower()
    if mode in ("ledning", "line", "led"):
        return build_plan(route)
    if mode in ("fria", "free", "waypoints", "fria_punkter"):
        return build_free_plan(route)
    raise ValueError(f"Okänt läge '{mode}'. Använd 'ledning' eller 'fria'.")


def estimate_plan_battery(
    plan: Plan,
    remaining_mah: float = CAPACITY_MAH,
    correction: float = 1.0,
) -> BatteryEstimate:
    hover = sum(pt.hold_s for pt in plan.points)
    # Kostnad längs det faktiska flygspåret (offset-spår eller fria punkter),
    # inte längs stolplinjen.
    return estimate_battery(
        alt_m=plan.survey_alt_m,
        speed_m_s=plan.speed_m_s,
        dist_home_to_start_m=plan.dist_home_to_start_m,
        survey_length_m=plan.track_length_m,
        hover_s=hover,
        dist_end_to_home_m=plan.dist_end_to_home_m,
        remaining_mah=remaining_mah,
        correction=correction,
    )


def preflight(
    plan: Plan,
    remaining_mah: float = CAPACITY_MAH,
    correction: float = SITL_INSPECT_CORRECTION,
) -> Preflight:
    batt = estimate_plan_battery(plan, remaining_mah=remaining_mah, correction=correction)
    checks: list[Check] = []

    alt_ok = plan.survey_alt_m <= OPEN_CATEGORY_ALT_MAX_M + 1e-6
    checks.append(
        Check(
            "alt",
            alt_ok,
            "Maxhöjd 120 m (öppen kategori)",
            (
                f"Uppdragshöjd {plan.survey_alt_m:.1f} m AGL är inom taket 120 m."
                if alt_ok
                else f"Uppdragshöjd {plan.survey_alt_m:.1f} m AGL överstiger 120 m."
            ),
        )
    )
    # Även om användaren sänkt geofence-taket.
    fence_alt_ok = plan.survey_alt_m <= plan.geofence_alt_max_m + 1e-6
    checks.append(
        Check(
            "fence_alt",
            fence_alt_ok,
            f"Geofence-tak {plan.geofence_alt_max_m:.0f} m",
            (
                f"Höjden ryms under geofence-taket {plan.geofence_alt_max_m:.0f} m."
                if fence_alt_ok
                else f"Höjden {plan.survey_alt_m:.1f} m är över geofence-taket {plan.geofence_alt_max_m:.0f} m."
            ),
        )
    )

    samples: list[tuple[str, float, float]] = [("hem", plan.home_lat, plan.home_lon)]
    for pt in plan.points:
        samples.append((f"spår {pt.seq}", pt.lat, pt.lon))
    for pole in plan.poles:
        samples.append((f"stolpe {pole.id}", pole.lat, pole.lon))
    farthest_name, farthest = "hem", 0.0
    offenders = []
    for name, lat, lon in samples:
        d = distance_m(plan.home_lat, plan.home_lon, lat, lon)
        if d > farthest:
            farthest_name, farthest = name, d
        if d > plan.geofence_radius_m + 0.5:
            offenders.append(f"{name} ({d:.0f} m)")
    fence_ok = not offenders
    checks.append(
        Check(
            "fence_r",
            fence_ok,
            f"Avstånd från hem (geofence {plan.geofence_radius_m:.0f} m)",
            (
                f"Längst bort är {farthest_name} på {fmt_m(farthest)} m, inom {fmt_m(plan.geofence_radius_m)} m."
                if fence_ok
                else f"Avstånd från hem: längst {fmt_m(farthest)} m, max {fmt_m(plan.geofence_radius_m)} m"
            ),
            short=(
                f"Längst {fmt_m(farthest)} m från hem, inom {fmt_m(plan.geofence_radius_m)} m"
                if fence_ok
                else f"Avstånd från hem: längst {fmt_m(farthest)} m, max {fmt_m(plan.geofence_radius_m)} m"
            ),
        )
    )

    checks.append(
        Check(
            "battery",
            batt.ok,
            "Batteri (all-or-nothing, 25 % reserv)",
            batt.reason,
        )
    )

    has_points = len(plan.points) >= 1
    checks.append(
        Check(
            "points",
            has_points,
            "Minst en flygpunkt",
            "Spåret har punkter." if has_points else "Spåret är tomt.",
        )
    )

    # Korta rader till fel-bannern (inte en punktlista).
    for i, c in enumerate(checks):
        if c.short:
            continue
        if c.id == "alt":
            short = (
                f"Höjd {fmt_m(plan.survey_alt_m)} m, max 120 m"
                if not c.ok
                else c.detail
            )
        elif c.id == "fence_alt":
            short = (
                f"Höjd {fmt_m(plan.survey_alt_m)} m, geofence-tak {fmt_m(plan.geofence_alt_max_m)} m"
                if not c.ok
                else c.detail
            )
        elif c.id == "battery":
            if c.ok:
                short = f"Batteri OK, {fmt_m(batt.total_mah)} mAh av {fmt_m(batt.remaining_mah)} mAh"
            else:
                short = (
                    f"Batteri: kvar {fmt_m(batt.remaining_mah)} − kostnad {fmt_m(batt.total_mah)} − "
                    f"reserv {fmt_m(batt.reserve_mah)} = {fmt_m(batt.remaining_after_mah)} mAh"
                )
        else:
            short = c.detail
        checks[i] = Check(c.id, c.ok, c.label, c.detail, short)

    ok = all(c.ok for c in checks)
    reasons = [c.short or c.detail for c in checks if not c.ok]
    total_dist = plan.dist_home_to_start_m + plan.track_length_m + plan.dist_end_to_home_m
    return Preflight(
        ok=ok,
        checks=checks,
        battery=batt,
        distance_m=total_dist,
        time_s=batt.time_s,
        max_home_dist_m=farthest,
        reasons=reasons,
    )



def flight_legs(plan: Plan, batt: BatteryEstimate) -> list[dict]:
    """Delsträckor hem → rutt → hem, med avstånd, tid och mAh."""
    speed = max(float(plan.speed_m_s), 0.1)
    hover = sum(pt.hold_s for pt in plan.points)
    climb_s = max(float(plan.survey_alt_m), 0.0) / CLIMB_RATE_MS
    descent_s = max(float(plan.survey_alt_m), 0.0) / DESCENT_RATE_MS
    return [
        {"id": "takeoff", "label": "Stigning vid hem", "distance_m": 0.0,
         "time_s": climb_s, "mah": batt.takeoff_mah},
        {"id": "outbound", "label": "Ut till rutten", "distance_m": plan.dist_home_to_start_m,
         "time_s": plan.dist_home_to_start_m / speed, "mah": batt.to_start_mah},
        {"id": "route", "label": "Rutt", "distance_m": plan.track_length_m,
         "time_s": plan.track_length_m / speed + hover,
         "mah": batt.survey_cruise_mah + batt.hover_mah},
        {"id": "return", "label": "Tillbaka till hem", "distance_m": plan.dist_end_to_home_m,
         "time_s": plan.dist_end_to_home_m / speed, "mah": batt.rtl_mah},
        {"id": "land", "label": "Landning vid hem", "distance_m": 0.0,
         "time_s": descent_s, "mah": batt.descent_mah},
    ]


def plan_for_api(plan: Plan, pf: Preflight) -> dict:
    """JSON som frontenden och testerna använder."""
    batt = pf.battery
    return {
        "ok": pf.ok,
        "mode": plan.mode,
        "reasons": pf.reasons,
        "home": {
            "lat": plan.home_lat,
            "lon": plan.home_lon,
            "alt_m": plan.home_alt_m,
            "source": plan.home_source,
            "set": plan.home_source == "user",
        },
        "params": {
            "survey_alt_m": plan.survey_alt_m,
            "offset_m": plan.offset_m,
            "offset_side": plan.offset_side,
            "speed_m_s": plan.speed_m_s,
            "photo_spacing_m": plan.photo_spacing_m,
            "pole_hover_s": plan.pole_hover_s,
            "camera_yaw_deg": plan.camera_yaw_deg,
            "aircraft_yaw_deg": plan.aircraft_yaw_deg,
            "bearing_to_line_deg": plan.bearing_to_line_deg,
            "line_heading_deg": plan.line_heading_deg,
            "geofence_radius_m": plan.geofence_radius_m,
            "geofence_alt_max_m": plan.geofence_alt_max_m,
            "rtl_at_end": plan.rtl_at_end,
        },
        "poles": [asdict(p) for p in plan.poles],
        "points": [asdict(pt) for pt in plan.points],
        "distances": {
            "home_to_start_m": plan.dist_home_to_start_m,
            "survey_line_m": plan.survey_length_m,
            "track_m": plan.track_length_m,
            "end_to_home_m": plan.dist_end_to_home_m,
            "total_m": pf.distance_m,
            "max_home_dist_m": pf.max_home_dist_m,
        },
        "battery": asdict(batt),
        "legs": flight_legs(plan, batt),
        "preflight": {
            "ok": pf.ok,
            "time_s": pf.time_s,
            "distance_m": pf.distance_m,
            "checks": [asdict(c) for c in pf.checks],
            "reasons": pf.reasons,
        },
    }
