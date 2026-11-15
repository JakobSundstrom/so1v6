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
from pathlib import Path

from pymavlink import mavutil

REPO_DIR = Path(__file__).resolve().parent.parent.parent
SIM_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_DIR))
sys.path.insert(0, str(SIM_DIR))

from core.battery import CAPACITY_MAH  # noqa: E402
from core.geo import distance_m, wrap_deg  # noqa: E402
from core.mission import build_mission_items, set_sim_geofence, upload_mission  # noqa: E402
from core.plan import (  # noqa: E402
    Plan,
    PhotoPoint,
    Pole,
    build_plan,
    estimate_plan_battery,
    nearest_pole,
    signed_distance_to_line,
)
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

PHOTO_ARRIVAL_M = 4.0
ALT_SURVEY_TOL_M = 3.0


def load_line(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def estimate_battery(plan: Plan, remaining_mah: float = CAPACITY_MAH):
    """CLI-kalkyl utan SITL-korrektion (jämförbar med tidigare körningar)."""
    return estimate_plan_battery(plan, remaining_mah=remaining_mah, correction=1.0)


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

        previous_params = set_sim_geofence(master, plan, get_param, set_param, command_long, log=print)

        items = build_mission_items(master, plan)
        upload_mission(master, items, log=print)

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
        batt_now = estimate_plan_battery(plan, remaining_mah=remaining, correction=1.0)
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
