#!/usr/bin/env python3
"""
Smoke test för SO1V6-simulatorn (ArduCopter SITL).

Väntar på GPS-fix och EKF, sätter GUIDED, armar, lyfter till 50 m,
flyger ett varv i CIRCLE (radie 20 m), gör RTL och bekräftar landning
samt disarm. Loggar höjd, läge och batteri till CSV.

Ansluter bara till lokal SITL. Pekar aldrig mot den riktiga Pi:n
eller flygkontrollern.

Användning (simulatorn måste redan köra):
    python3 sim/smoke_test.py
    python3 sim/smoke_test.py --conn tcp:127.0.0.1:5762
    python3 sim/smoke_test.py --no-reset-battery   # behåll aktuellt SoC
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
import time
from pathlib import Path

from pymavlink import mavutil

REPO_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CSV = REPO_DIR / "logs" / "sim" / "smoke_test.csv"
DEFAULT_CONN = "tcp:127.0.0.1:5762"

# CIRCLE_RADIUS är i centimeter i ArduCopter.
CIRCLE_RADIUS_CM = 2000
TAKEOFF_ALT_M = 50.0
ALT_TOLERANCE_M = 2.0


class FlightLog:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._fh = path.open("w", newline="")
        self._w = csv.DictWriter(
            self._fh,
            fieldnames=[
                "t_s",
                "phase",
                "mode",
                "alt_m",
                "battery_pct",
                "voltage_v",
                "current_a",
                "throttle_pct",
                "consumed_mah",
                "armed",
                "lat",
                "lon",
                "fix_type",
            ],
        )
        self._w.writeheader()
        self.rows: list[dict] = []

    def write(self, t0: float, phase: str, state: dict) -> None:
        row = {
            "t_s": f"{time.time() - t0:.2f}",
            "phase": phase,
            "mode": state.get("mode") or "",
            "alt_m": f"{state.get('alt_m', float('nan')):.2f}",
            "battery_pct": f"{state.get('battery_pct', float('nan')):.1f}",
            "voltage_v": f"{state.get('voltage_v', float('nan')):.2f}",
            "current_a": f"{state.get('current_a', float('nan')):.2f}",
            "throttle_pct": f"{state.get('throttle_pct', float('nan')):.1f}",
            "consumed_mah": f"{state.get('consumed_mah', float('nan')):.0f}",
            "armed": int(bool(state.get("armed"))),
            "lat": f"{state.get('lat', float('nan')):.7f}",
            "lon": f"{state.get('lon', float('nan')):.7f}",
            "fix_type": state.get("fix_type") if state.get("fix_type") is not None else "",
        }
        self._w.writerow(row)
        self._fh.flush()
        self.rows.append(
            {
                "t_s": float(row["t_s"]),
                "phase": phase,
                "mode": row["mode"],
                "alt_m": float(row["alt_m"]),
                "battery_pct": float(row["battery_pct"]),
                "voltage_v": float(row["voltage_v"]),
                "current_a": float(row["current_a"]),
                "throttle_pct": float(row["throttle_pct"]),
                "armed": int(row["armed"]),
            }
        )

    def close(self) -> None:
        self._fh.close()


def battery_at(rows: list[dict], phase: str, which: str) -> float | None:
    subset = [r for r in rows if r["phase"] == phase and not math.isnan(r["battery_pct"])]
    if not subset:
        return None
    return subset[0]["battery_pct"] if which == "first" else subset[-1]["battery_pct"]


def connect(conn: str) -> mavutil.mavfile:
    print(f"Ansluter till {conn} ...")
    master = mavutil.mavlink_connection(conn, robust_parsing=True)
    master.wait_heartbeat(timeout=30)
    print(
        f"Heartbeat från system {master.target_system} "
        f"komponent {master.target_component}"
    )
    # Be om de meddelanden vi behöver, ifall strömmen är gles.
    for mid in (
        mavutil.mavlink.MAVLINK_MSG_ID_HEARTBEAT,
        mavutil.mavlink.MAVLINK_MSG_ID_GLOBAL_POSITION_INT,
        mavutil.mavlink.MAVLINK_MSG_ID_GPS_RAW_INT,
        mavutil.mavlink.MAVLINK_MSG_ID_SYS_STATUS,
        mavutil.mavlink.MAVLINK_MSG_ID_EKF_STATUS_REPORT,
        mavutil.mavlink.MAVLINK_MSG_ID_EXTENDED_SYS_STATE,
        mavutil.mavlink.MAVLINK_MSG_ID_BATTERY_STATUS,
        mavutil.mavlink.MAVLINK_MSG_ID_VFR_HUD,
        mavutil.mavlink.MAVLINK_MSG_ID_SERVO_OUTPUT_RAW,
        mavutil.mavlink.MAVLINK_MSG_ID_SYSTEM_TIME,
    ):
        master.mav.command_long_send(
            master.target_system,
            master.target_component,
            mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL,
            0,
            mid,
            200000,  # 5 Hz, mikrosekunder
            0,
            0,
            0,
            0,
            0,
        )
    return master


def poll(master: mavutil.mavfile, state: dict, timeout: float = 0.2, hold_rc: bool = True, throttle: int = 1500) -> None:
    if hold_rc:
        send_rc(master, throttle=throttle)
    deadline = time.time() + timeout
    while time.time() < deadline:
        msg = master.recv_match(blocking=True, timeout=max(0.0, deadline - time.time()))
        if msg is None:
            break
        t = msg.get_type()
        if t == "HEARTBEAT" and msg.get_srcSystem() == master.target_system:
            state["mode"] = mavutil.mode_string_v10(msg)
            state["armed"] = bool(msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)
        elif t == "GLOBAL_POSITION_INT":
            state["alt_m"] = msg.relative_alt / 1000.0
            state["lat"] = msg.lat / 1e7
            state["lon"] = msg.lon / 1e7
        elif t == "VFR_HUD":
            # Relativ höjd i VFR_HUD.alt är MSL; föredra GLOBAL_POSITION_INT.
            state["heading"] = msg.heading
            state["climb"] = msg.climb
            # 0–100, ungefär CTUN.ThO * 100.
            state["throttle_pct"] = float(msg.throttle)
            if getattr(msg, "groundspeed", None) is not None:
                state["groundspeed"] = float(msg.groundspeed)
        elif t == "GPS_RAW_INT":
            state["fix_type"] = msg.fix_type
            state["satellites"] = msg.satellites_visible
        elif t == "EKF_STATUS_REPORT":
            state["ekf_flags"] = msg.flags
        elif t == "SYS_STATUS":
            # battery_remaining är procent, 0–100, eller -1 om okänt.
            if msg.battery_remaining >= 0:
                state["battery_pct"] = float(msg.battery_remaining)
            if msg.voltage_battery > 0:
                state["voltage_v"] = msg.voltage_battery / 1000.0
            # current_battery är i cA (0,01 A), -1 om okänt.
            if msg.current_battery >= 0:
                state["current_a"] = msg.current_battery / 100.0
        elif t == "BATTERY_STATUS":
            if msg.battery_remaining >= 0:
                state["battery_pct"] = float(msg.battery_remaining)
            volts = [v for v in msg.voltages if 0 < v < 65535]
            if volts:
                state["voltage_v"] = sum(volts) / 1000.0
            if msg.current_battery >= 0:
                state["current_a"] = msg.current_battery / 100.0
            if msg.current_consumed >= 0:
                state["consumed_mah"] = float(msg.current_consumed)
        elif t == "SERVO_OUTPUT_RAW":
            pwms = [getattr(msg, f"servo{i}_raw", 0) or 0 for i in range(1, 5)]
            live = [v for v in pwms if v > 0]
            if live:
                state["motor_pwm"] = list(pwms)
                state["motor_pwm_avg"] = sum(live) / len(live)
        elif t == "SYSTEM_TIME":
            if msg.time_boot_ms:
                state["time_boot_ms"] = int(msg.time_boot_ms)
        elif t == "HEARTBEAT" and msg.get_srcSystem() == master.target_system and getattr(msg, "time_boot_ms", 0):
            # Certain dialects may not have this on HEARTBEAT; SYSTEM_TIME is preferred.
            pass
        elif t == "EXTENDED_SYS_STATE":
            state["landed_state"] = msg.landed_state
        elif t == "STATUSTEXT":
            text = msg.text if isinstance(msg.text, str) else msg.text.decode("utf-8", "replace")
            text = text.strip()
            if text:
                print(f"  FC: {text}")


def wait_until(master, state, t0, log, phase, predicate, timeout, description, hold_rc: bool = True, throttle: int = 1500) -> None:
    print(f"Väntar: {description} (max {timeout:.0f} s)")
    deadline = time.time() + timeout
    last_log = 0.0
    while time.time() < deadline:
        poll(master, state, 0.3, hold_rc=hold_rc, throttle=throttle)
        now = time.time()
        if now - last_log >= 1.0:
            log.write(t0, phase, state)
            last_log = now
            print(
                f"  t={now - t0:6.1f}s  mode={state.get('mode', '?'):8s}  "
                f"alt={state.get('alt_m', float('nan')):6.1f} m  "
                f"batt={state.get('battery_pct', float('nan')):5.1f}%  "
                f"fix={state.get('fix_type', '?')}  "
                f"ekf={state.get('ekf_flags', '?')}  "
                f"armed={state.get('armed', False)}"
            )
        if predicate(state):
            log.write(t0, phase, state)
            print(f"OK: {description}")
            return
    log.write(t0, phase, state)
    raise TimeoutError(f"Timeout: {description}. Senaste state={state}")


def set_mode(master, mode: str) -> None:
    mapping = master.mode_mapping()
    if mapping is None or mode not in mapping:
        raise RuntimeError(f"Okänt flygläge {mode}. Tillgängliga: {mapping}")
    master.set_mode(mapping[mode])


def command_long(master, command, *params, timeout=5) -> None:
    params = list(params) + [0] * (7 - len(params))
    master.mav.command_long_send(
        master.target_system,
        master.target_component,
        command,
        0,
        *params[:7],
    )
    ack = master.recv_match(type="COMMAND_ACK", blocking=True, timeout=timeout)
    if ack is None:
        print(f"  (ingen ACK för kommando {command})")
        return
    if ack.result != mavutil.mavlink.MAV_RESULT_ACCEPTED:
        print(f"  ACK för {command}: result={ack.result}")


def set_param(master, name: str, value: float) -> None:
    master.mav.param_set_send(
        master.target_system,
        master.target_component,
        name.encode("ascii"),
        float(value),
        mavutil.mavlink.MAV_PARAM_TYPE_REAL32,
    )
    # Vänta på bekräftelse om den kommer, men faila inte hårt.
    deadline = time.time() + 3
    while time.time() < deadline:
        msg = master.recv_match(type="PARAM_VALUE", blocking=True, timeout=0.5)
        if msg is None:
            continue
        ident = msg.param_id
        if isinstance(ident, bytes):
            ident = ident.decode("ascii", "replace")
        ident = ident.split("\x00", 1)[0]
        if ident == name:
            print(f"  Parameter {name} = {msg.param_value}")
            return
    print(f"  (ingen bekräftelse på {name}, fortsätter)")


def get_param(master, name: str, timeout: float = 3.0) -> float | None:
    master.mav.param_request_read_send(
        master.target_system,
        master.target_component,
        name.encode("ascii"),
        -1,
    )
    deadline = time.time() + timeout
    while time.time() < deadline:
        msg = master.recv_match(type="PARAM_VALUE", blocking=True, timeout=0.5)
        if msg is None:
            continue
        ident = msg.param_id
        if isinstance(ident, bytes):
            ident = ident.decode("ascii", "replace")
        ident = ident.split("\x00", 1)[0]
        if ident == name:
            return float(msg.param_value)
    return None


def reset_sitl_battery(master, voltage: float = 25.2, capacity_ah: float = 2.2) -> None:
    """Nollställ SITL-batteriet till fullt och FC:ns förbrukade mAh till 100 %.

    SITL återinitierar SoC när SIM_BATT_VOLTAGE eller SIM_BATT_CAP_AH *ändras*
    (SIM_Frame.cpp / SIM_Battery.cpp). Sätter därför först ett avvikande värde
    och sedan målvärdet. MAV_CMD_BATTERY_RESET nollställer FC-monitorn, som
    annars skulle komma ihåg förbrukad mAh.
    """
    print(f"Nollställer SITL-batteri till {voltage:.1f} V, {capacity_ah:.1f} Ah (100 %)")
    # Tvinga en förändring så att SITL detekterar den.
    set_param(master, "SIM_BATT_VOLTAGE", voltage - 0.15)
    time.sleep(0.2)
    set_param(master, "SIM_BATT_VOLTAGE", voltage)
    set_param(master, "SIM_BATT_CAP_AH", max(0.1, capacity_ah - 0.01))
    time.sleep(0.2)
    set_param(master, "SIM_BATT_CAP_AH", capacity_ah)
    master.mav.command_long_send(
        master.target_system,
        master.target_component,
        mavutil.mavlink.MAV_CMD_BATTERY_RESET,
        0,
        65535,  # alla batterier
        100,    # procent
        0, 0, 0, 0, 0,
    )
    ack = master.recv_match(type="COMMAND_ACK", blocking=True, timeout=3)
    if ack is None:
        print("  (ingen ACK för MAV_CMD_BATTERY_RESET)")
    elif ack.result != mavutil.mavlink.MAV_RESULT_ACCEPTED:
        print(f"  MAV_CMD_BATTERY_RESET result={ack.result}")
    # Vänta tills rapporterad nivå är nära 100 %.
    deadline = time.time() + 8
    state: dict = {}
    while time.time() < deadline:
        poll(master, state, 0.3, hold_rc=False)
        pct = state.get("battery_pct")
        if isinstance(pct, (int, float)) and pct >= 98:
            print(f"  Batteri nollställt: {pct:.1f} %, {state.get('voltage_v', float('nan')):.2f} V")
            return
    print(
        f"  Varning: batteriet visade {state.get('battery_pct')} % efter nollställning, fortsätter."
    )


def send_rc(master, roll=1500, pitch=1500, throttle=1500, yaw=1500) -> None:
    """Håll pinnarna i mittläge så CIRCLE inte sjunker p.g.a. tom gas."""
    master.mav.rc_channels_override_send(
        master.target_system,
        master.target_component,
        roll, pitch, throttle, yaw,
        0, 0, 0, 0,
    )


def release_rc(master) -> None:
    master.mav.rc_channels_override_send(
        master.target_system,
        master.target_component,
        0, 0, 0, 0, 0, 0, 0, 0,
    )


def ekf_ok(state: dict) -> bool:
    flags = state.get("ekf_flags")
    if flags is None:
        return False
    # Bit 0 attitude, 1 vel horiz, 2 vel vert, 3 pos horiz rel,
    # 4 pos horiz abs, 5 pos vert abs, 6 pos vert agl (valfri).
    needed = 0x1F  # attitude + vel + pos horiz (rel+abs)
    return (flags & needed) == needed


def gps_ok(state: dict) -> bool:
    return (state.get("fix_type") or 0) >= 3


def _phase_mean(rows: list[dict], phase: str, field: str) -> float | None:
    vals = [
        r[field]
        for r in rows
        if r["phase"] == phase and field in r and not math.isnan(r[field])
    ]
    if not vals:
        return None
    return sum(vals) / len(vals)


def run(conn: str, csv_path: Path, reset_battery: bool = True) -> int:
    t0 = time.time()
    log = FlightLog(csv_path)
    state: dict = {
        "mode": None,
        "armed": False,
        "alt_m": float("nan"),
        "battery_pct": float("nan"),
        "voltage_v": float("nan"),
        "current_a": float("nan"),
        "throttle_pct": float("nan"),
        "consumed_mah": float("nan"),
        "lat": float("nan"),
        "lon": float("nan"),
        "fix_type": None,
        "ekf_flags": None,
        "landed_state": None,
        "heading": float("nan"),
    }
    summary: dict = {}
    try:
        master = connect(conn)
        poll(master, state, 1.0)
        log.write(t0, "connect", state)

        if reset_battery:
            reset_sitl_battery(master)
            poll(master, state, 1.0)
            log.write(t0, "battery_reset", state)

        wait_until(
            master,
            state,
            t0,
            log,
            "wait_fix",
            lambda s: gps_ok(s) and ekf_ok(s),
            60,
            "GPS-fix (3D) och EKF redo",
            throttle=1000,
        )
        summary["t_fix_s"] = time.time() - t0
        summary["home_lat"] = state.get("lat")
        summary["home_lon"] = state.get("lon")

        set_param(master, "CIRCLE_RADIUS", float(CIRCLE_RADIUS_CM))

        print("Sätter GUIDED")
        set_mode(master, "GUIDED")
        wait_until(
            master, state, t0, log, "guided",
            lambda s: s.get("mode") == "GUIDED",
            15, "läge GUIDED",
            throttle=1000,
        )

        print("Armar (gas i botten, RC3=1000)")
        master.mav.command_long_send(
            master.target_system,
            master.target_component,
            mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
            0, 1, 0, 0, 0, 0, 0, 0,
        )
        wait_until(
            master, state, t0, log, "arm",
            lambda s: bool(s.get("armed")),
            20, "armad",
            throttle=1000,
        )
        summary["batt_start"] = state.get("battery_pct")
        summary["t_arm_s"] = time.time() - t0

        print(f"Takeoff till {TAKEOFF_ALT_M:.0f} m")
        command_long(
            master,
            mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
            0, 0, 0, 0, 0, 0, TAKEOFF_ALT_M,
        )
        t_takeoff = time.time()
        wait_until(
            master, state, t0, log, "takeoff",
            lambda s: (s.get("alt_m") or 0) >= TAKEOFF_ALT_M - ALT_TOLERANCE_M
            and abs(s.get("climb") or 0) < 0.6,
            90,
            f"höjd {TAKEOFF_ALT_M:.0f} m och stig hastighet under 0,6 m/s",
        )
        summary["t_to_50m_s"] = time.time() - t_takeoff
        summary["alt_after_takeoff"] = state.get("alt_m")
        summary["batt_after_takeoff"] = state.get("battery_pct")
        summary["volt_after_takeoff"] = state.get("voltage_v")
        summary["current_after_takeoff"] = state.get("current_a")
        summary["throttle_after_takeoff"] = state.get("throttle_pct")

        print("Byter till CIRCLE (radie 20 m)")
        set_mode(master, "CIRCLE")
        wait_until(
            master, state, t0, log, "circle_enter",
            lambda s: s.get("mode") == "CIRCLE",
            15, "läge CIRCLE",
        )
        heading0 = state.get("heading")
        # Ett varv: kursen måste passera startkursen efter att ha rört sig
        # minst ~300 grader. Fallback: minst 20 s i CIRCLE (20 deg/s default).
        t_circle = time.time()
        accumulated = 0.0
        last_heading = heading0 if heading0 is not None and not math.isnan(heading0) else None
        print(f"Flyger ett varv, startkurs={heading0}")

        def one_lap(s: dict) -> bool:
            nonlocal accumulated, last_heading
            h = s.get("heading")
            if h is None or (isinstance(h, float) and math.isnan(h)):
                return (time.time() - t_circle) >= 25.0
            if last_heading is not None:
                dh = (h - last_heading + 180) % 360 - 180
                accumulated += abs(dh)
            last_heading = h
            return accumulated >= 330 or (time.time() - t_circle) >= 40.0

        wait_until(
            master, state, t0, log, "circle",
            one_lap,
            60,
            "ett varv i CIRCLE (eller 40 s fallback)",
        )
        summary["t_circle_s"] = time.time() - t_circle
        summary["circle_heading_deg"] = accumulated
        summary["batt_after_circle"] = state.get("battery_pct")
        circle_alts = [r["alt_m"] for r in log.rows if r["phase"] == "circle" and not math.isnan(r["alt_m"])]
        if circle_alts:
            summary["circle_alt_min"] = min(circle_alts)
            summary["circle_alt_max"] = max(circle_alts)

        print("RTL")
        set_mode(master, "RTL")
        t_rtl = time.time()
        wait_until(
            master, state, t0, log, "rtl",
            lambda s: s.get("mode") in ("RTL", "LAND", "QRTL"),
            15, "läge RTL",
        )
        release_rc(master)
        wait_until(
            master, state, t0, log, "land",
            lambda s: (
                (not s.get("armed"))
                and (
                    (s.get("alt_m") or 99) < 1.0
                    or s.get("landed_state") == mavutil.mavlink.MAV_LANDED_STATE_ON_GROUND
                )
            ),
            180,
            "landad och disarmad",
            hold_rc=False,
        )
        summary["t_rtl_s"] = time.time() - t_rtl
        summary["batt_end"] = state.get("battery_pct")
        summary["t_total_s"] = time.time() - t0
        summary["landed_armed"] = state.get("armed")
        summary["landed_alt"] = state.get("alt_m")
        summary["ok"] = True
        return 0
    except Exception as exc:
        summary["ok"] = False
        summary["error"] = str(exc)
        summary["t_total_s"] = time.time() - t0
        print(f"MISSLYCKADES: {exc}", file=sys.stderr)
        return 1
    finally:
        log.close()
        print()
        print("=== Smoke test-resultat ===")
        print(f"CSV: {csv_path}")
        for key, label in (
            ("t_fix_s", "Tid till GPS/EKF"),
            ("t_to_50m_s", "Tid från takeoff till 50 m"),
            ("t_circle_s", "Tid för cirkelvarv"),
            ("t_rtl_s", "Tid för RTL + landning"),
            ("t_total_s", "Total tid"),
        ):
            if key in summary:
                print(f"  {label}: {summary[key]:.1f} s")
        def batt(name, a, b):
            va, vb = summary.get(a), summary.get(b)
            if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and not (
                math.isnan(va) or math.isnan(vb)
            ):
                print(f"  Batteri {name}: {va:.1f}% → {vb:.1f}%  (förbrukning {va - vb:.1f} procentenheter)")
        batt("takeoff", "batt_start", "batt_after_takeoff")
        batt("cirkel", "batt_after_takeoff", "batt_after_circle")
        batt("RTL/landning", "batt_after_circle", "batt_end")
        batt("hela flygningen", "batt_start", "batt_end")
        # Medelvärden i slutet av takeoff / under cirkeln (närmaste hovring).
        for phase, label in (("takeoff", "slutet av stigning / 50 m"), ("circle", "cirkel")):
            thr = _phase_mean(log.rows, phase, "throttle_pct")
            cur = _phase_mean(log.rows, phase, "current_a")
            volt = _phase_mean(log.rows, phase, "voltage_v")
            parts = []
            if thr is not None:
                parts.append(f"gas {thr:.1f} %")
                summary[f"throttle_mean_{phase}"] = thr
            if cur is not None:
                parts.append(f"ström {cur:.2f} A")
                summary[f"current_mean_{phase}"] = cur
            if volt is not None:
                parts.append(f"spänning {volt:.2f} V")
                summary[f"voltage_mean_{phase}"] = volt
            if parts:
                print(f"  {label}: " + ", ".join(parts))
        try:
            hover = get_param(master, "MOT_THST_HOVER")
            if hover is not None:
                summary["mot_thst_hover"] = hover
                print(f"  MOT_THST_HOVER (inlärd/start): {hover:.3f} ({hover*100:.1f} %)")
        except Exception as exc:
            print(f"  (kunde inte läsa MOT_THST_HOVER: {exc})")
        if summary.get("home_lat") is not None:
            print(f"  Hem (SITL): {summary.get('home_lat'):.6f}, {summary.get('home_lon'):.6f}")
        if "circle_heading_deg" in summary:
            print(f"  Ackumulerad kursändring i cirkeln: {summary['circle_heading_deg']:.0f}°")
        if "circle_alt_min" in summary:
            print(
                f"  Höjd under cirkeln: {summary['circle_alt_min']:.1f}–{summary['circle_alt_max']:.1f} m"
            )
        if summary.get("ok"):
            print("  Status: LYCKADES (landad och disarmad)")
        else:
            print(f"  Status: MISSLYCKADES ({summary.get('error')})")
        # Skriv en kort sammanfattning bredvid CSV:n för CHANGELOG/rapport.
        summary_path = csv_path.with_suffix(".summary.txt")
        with summary_path.open("w") as fh:
            for k, v in summary.items():
                fh.write(f"{k}={v}\n")
        print(f"Sammanfattning: {summary_path}")


def main() -> int:
    p = argparse.ArgumentParser(description="Smoke test för SO1V6 ArduCopter SITL")
    p.add_argument("--conn", default=DEFAULT_CONN, help=f"MAVLink-anslutning (standard {DEFAULT_CONN})")
    p.add_argument("--csv", default=str(DEFAULT_CSV), help="Sökväg till CSV-logg")
    p.add_argument(
        "--no-reset-battery",
        dest="reset_battery",
        action="store_false",
        help="Behåll aktuellt batteri (standard är att nollställa till 100 %)",
    )
    p.set_defaults(reset_battery=True)
    args = p.parse_args()
    return run(args.conn, Path(args.csv), reset_battery=args.reset_battery)


if __name__ == "__main__":
    sys.exit(main())
