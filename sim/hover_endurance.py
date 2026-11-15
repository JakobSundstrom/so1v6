#!/usr/bin/env python3
"""
Hovringsuthållighet för SO1V6-simulatorn.

Lyfter till 10 m i GUIDED, håller hovring och kör tills låg batterinivå
(25 % kvar / RTL-failsafe) eller tills kritisk nivå. Skriver tid till
25 % reserv och tid till failsafe, plus typisk hovringsgas, ström och
spänning.

Ansluter bara till lokal SITL. Pekar aldrig mot den riktiga Pi:n
eller flygkontrollern.

Användning (simulatorn måste redan köra):
    python3 sim/hover_endurance.py
    python3 sim/hover_endurance.py --speedup 5
    python3 sim/hover_endurance.py --no-reset-battery
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
import time
from pathlib import Path

from pymavlink import mavutil

# Gör sim/-mappen importerbar även när skriptet körs från repots rot.
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Återanvänd anslutning, parametrar och batterinollställning från smoke testet.
from smoke_test import (  # noqa: E402
    connect,
    poll,
    reset_sitl_battery,
    send_rc,
    release_rc,
    set_mode,
    set_param,
    get_param,
    command_long,
    ekf_ok,
    gps_ok,
)

REPO_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CSV = REPO_DIR / "logs" / "sim" / "hover_endurance.csv"
DEFAULT_CONN = "tcp:127.0.0.1:5762"
HOVER_ALT_M = 10.0
ALT_TOLERANCE_M = 1.5
RESERVE_PCT = 25.0


def sim_seconds(state: dict, wall_t0: float, boot0_ms: int | None, speedup: float) -> float:
    """Simulerad tid sedan wall_t0.

    Föredra time_boot_ms (följer SIM_SPEEDUP i SITL). Om den saknas: väggklocka
    multiplicerad med aktuell speedup, vilket stämmer så länge speedup är konstant.
    """
    boot = state.get("time_boot_ms")
    if boot0_ms is not None and isinstance(boot, int) and boot >= boot0_ms:
        return (boot - boot0_ms) / 1000.0
    return (time.time() - wall_t0) * max(speedup, 0.001)


def main() -> int:
    p = argparse.ArgumentParser(description="Hovringsuthållighet för SO1V6 ArduCopter SITL")
    p.add_argument("--conn", default=DEFAULT_CONN, help=f"MAVLink-anslutning (standard {DEFAULT_CONN})")
    p.add_argument("--csv", default=str(DEFAULT_CSV), help="Sökväg till CSV-logg")
    p.add_argument("--speedup", type=float, default=5.0, help="SIM_SPEEDUP under hovringen (standard 5)")
    p.add_argument("--alt", type=float, default=HOVER_ALT_M, help="Hovringshöjd i meter (standard 10)")
    p.add_argument(
        "--no-reset-battery",
        dest="reset_battery",
        action="store_false",
        help="Behåll aktuellt batteri (standard är att nollställa till 100 %)",
    )
    p.set_defaults(reset_battery=True)
    args = p.parse_args()

    csv_path = Path(args.csv)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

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
    summary: dict = {"ok": False}
    rows: list[dict] = []
    wall_t0 = time.time()
    boot0_ms: int | None = None
    original_speedup: float | None = None
    t_hover_start_sim: float | None = None
    t_to_reserve_s: float | None = None
    t_to_failsafe_s: float | None = None
    failsafe_mode: str | None = None
    master = None

    def log_row(phase: str) -> None:
        t = sim_seconds(state, wall_t0, boot0_ms, float(args.speedup))
        row = {
            "t_sim_s": t,
            "t_wall_s": time.time() - wall_t0,
            "phase": phase,
            "mode": state.get("mode") or "",
            "alt_m": state.get("alt_m", float("nan")),
            "battery_pct": state.get("battery_pct", float("nan")),
            "voltage_v": state.get("voltage_v", float("nan")),
            "current_a": state.get("current_a", float("nan")),
            "throttle_pct": state.get("throttle_pct", float("nan")),
            "consumed_mah": state.get("consumed_mah", float("nan")),
        }
        rows.append(row)
        print(
            f"  t_sim={t:7.1f}s  {phase:12s}  mode={row['mode']:8s}  "
            f"alt={row['alt_m'] if not isinstance(row['alt_m'], float) or not math.isnan(row['alt_m']) else float('nan'):6.1f} m  "
            f"batt={row['battery_pct'] if isinstance(row['battery_pct'], (int, float)) else float('nan'):5.1f}%  "
            f"{row['voltage_v'] if isinstance(row['voltage_v'], (int, float)) else float('nan'):5.2f} V  "
            f"{row['current_a'] if isinstance(row['current_a'], (int, float)) else float('nan'):5.2f} A  "
            f"gas={row['throttle_pct'] if isinstance(row['throttle_pct'], (int, float)) else float('nan'):5.1f}%"
        )

    try:
        master = connect(args.conn)
        poll(master, state, 1.0, hold_rc=False)
        if state.get("time_boot_ms") is not None:
            boot0_ms = int(state["time_boot_ms"])
        log_row("connect")

        if args.reset_battery:
            reset_sitl_battery(master)
            poll(master, state, 1.0, hold_rc=False)
            log_row("battery_reset")
            summary["batt_start"] = state.get("battery_pct")
            summary["volt_start"] = state.get("voltage_v")

        # Vänta på GPS/EKF.
        deadline = time.time() + 60
        while time.time() < deadline:
            poll(master, state, 0.3, hold_rc=True, throttle=1000)
            if gps_ok(state) and ekf_ok(state):
                break
        else:
            raise RuntimeError("GPS-fix eller EKF blev inte redo inom 60 s")
        log_row("wait_fix")

        sp = get_param(master, "SIM_SPEEDUP")
        original_speedup = sp if sp is not None else 1.0
        print(f"Sätter SIM_SPEEDUP={args.speedup} (var {original_speedup})")
        set_param(master, "SIM_SPEEDUP", float(args.speedup))

        print("Sätter GUIDED och armar")
        set_mode(master, "GUIDED")
        deadline = time.time() + 15
        while time.time() < deadline:
            poll(master, state, 0.3, hold_rc=True, throttle=1000)
            if state.get("mode") == "GUIDED":
                break
        else:
            raise RuntimeError("kom inte in i GUIDED")

        master.mav.command_long_send(
            master.target_system,
            master.target_component,
            mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
            0, 1, 0, 0, 0, 0, 0, 0,
        )
        deadline = time.time() + 20
        while time.time() < deadline:
            poll(master, state, 0.3, hold_rc=True, throttle=1000)
            if state.get("armed"):
                break
        else:
            raise RuntimeError("arming misslyckades")
        log_row("arm")
        summary["batt_at_arm"] = state.get("battery_pct")

        print(f"Takeoff till {args.alt:.0f} m")
        command_long(
            master,
            mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
            0, 0, 0, 0, 0, 0, float(args.alt),
        )
        deadline = time.time() + max(30.0, 90.0 / max(args.speedup, 0.5))
        while time.time() < deadline:
            poll(master, state, 0.3, hold_rc=True, throttle=1500)
            alt = state.get("alt_m") or 0
            climb = abs(state.get("climb") or 99)
            if alt >= args.alt - ALT_TOLERANCE_M and climb < 0.6:
                break
        else:
            raise RuntimeError(f"nådde inte {args.alt:.0f} m i tid (alt={state.get('alt_m')})")
        log_row("hover_start")
        t_hover_start_sim = sim_seconds(state, wall_t0, boot0_ms, float(args.speedup))
        summary["alt_hover"] = state.get("alt_m")
        summary["batt_hover_start"] = state.get("battery_pct")
        summary["volt_hover_start"] = state.get("voltage_v")
        summary["current_hover_start"] = state.get("current_a")
        summary["throttle_hover_start"] = state.get("throttle_pct")

        print(
            f"Hovrar på {args.alt:.0f} m tills 25 % kvar eller failsafe "
            f"(speedup={args.speedup})"
        )
        # Simulerad max tid: 25 minuter räcker långt för 2,2 Ah.
        max_sim_s = 25 * 60
        last_print = 0.0
        hover_currents: list[float] = []
        hover_volts: list[float] = []
        hover_throttles: list[float] = []

        while True:
            poll(master, state, 0.25, hold_rc=True, throttle=1500)
            now_sim = sim_seconds(state, wall_t0, boot0_ms, float(args.speedup))
            hovered = now_sim - (t_hover_start_sim or now_sim)
            pct = state.get("battery_pct")
            mode = state.get("mode") or ""
            cur = state.get("current_a")
            volt = state.get("voltage_v")
            thr = state.get("throttle_pct")

            if isinstance(cur, float) and not math.isnan(cur) and mode == "GUIDED":
                hover_currents.append(cur)
            if isinstance(volt, float) and not math.isnan(volt) and mode == "GUIDED":
                hover_volts.append(volt)
            if isinstance(thr, float) and not math.isnan(thr) and mode == "GUIDED":
                hover_throttles.append(thr)

            if (
                t_to_reserve_s is None
                and isinstance(pct, (int, float))
                and pct <= RESERVE_PCT
            ):
                t_to_reserve_s = hovered
                log_row("reserve_25")
                print(f"  Nådde {RESERVE_PCT:.0f} % kvar efter {hovered:.1f} s hovring")

            if t_to_failsafe_s is None and mode in ("RTL", "LAND", "SMART_RTL", "QRTL", "BRAKE"):
                t_to_failsafe_s = hovered
                failsafe_mode = mode
                log_row("failsafe")
                print(f"  Failsafe: läge {mode} efter {hovered:.1f} s hovring")
                # Låt den påbörja RTL/landning en kort stund så vi ser att det händer,
                # men vi behöver inte vänta på full landning för uthållighetssiffran.
                settle_until = time.time() + 8
                while time.time() < settle_until:
                    poll(master, state, 0.3, hold_rc=False)
                log_row("failsafe_settle")
                break

            if hovered >= max_sim_s:
                log_row("timeout")
                print("  Timeout: 25 min simulerad hovring utan 25 % / failsafe")
                break

            if now_sim - last_print >= 15:
                log_row("hover")
                last_print = now_sim

        summary["t_to_25pct_s"] = t_to_reserve_s
        summary["t_to_failsafe_s"] = t_to_failsafe_s
        summary["failsafe_mode"] = failsafe_mode
        summary["batt_end"] = state.get("battery_pct")
        summary["volt_end"] = state.get("voltage_v")
        summary["mode_end"] = state.get("mode")
        if hover_currents:
            summary["hover_current_mean_a"] = sum(hover_currents) / len(hover_currents)
        if hover_volts:
            summary["hover_voltage_mean_v"] = sum(hover_volts) / len(hover_volts)
        if hover_throttles:
            summary["hover_throttle_mean_pct"] = sum(hover_throttles) / len(hover_throttles)
        try:
            hover = get_param(master, "MOT_THST_HOVER")
            if hover is not None:
                summary["mot_thst_hover"] = hover
        except Exception:
            pass
        summary["ok"] = True
        return 0
    except Exception as exc:
        summary["ok"] = False
        summary["error"] = str(exc)
        print(f"MISSLYCKADES: {exc}", file=sys.stderr)
        return 1
    finally:
        if master is not None:
            try:
                # Tillbaka till speedup 1 så att QGC på Macen inte ser en snabbspolad värld.
                set_param(master, "SIM_SPEEDUP", 1.0)
            except Exception as exc:
                print(f"  (kunde inte återställa SIM_SPEEDUP: {exc})")
            try:
                release_rc(master)
            except Exception:
                pass
        with csv_path.open("w", newline="") as fh:
            fields = [
                "t_sim_s",
                "t_wall_s",
                "phase",
                "mode",
                "alt_m",
                "battery_pct",
                "voltage_v",
                "current_a",
                "throttle_pct",
                "consumed_mah",
            ]
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            for r in rows:
                out = {}
                for k in fields:
                    v = r.get(k, "")
                    if isinstance(v, float):
                        out[k] = f"{v:.3f}" if k.startswith("t_") or k.endswith("_m") or k.endswith("_v") or k.endswith("_a") or k.endswith("_pct") or k.endswith("_mah") else f"{v:.3f}"
                    else:
                        out[k] = v
                w.writerow(out)

        def fmt_min(seconds: float | None) -> str:
            if seconds is None:
                return "—"
            return f"{seconds/60:.2f} min ({seconds:.0f} s)"

        print()
        print("=== Hovringsuthållighet ===")
        print(f"CSV: {csv_path}")
        if "hover_throttle_mean_pct" in summary:
            print(f"  Medelgas i hovring: {summary['hover_throttle_mean_pct']:.1f} %")
        if "hover_current_mean_a" in summary:
            print(f"  Medelström i hovring: {summary['hover_current_mean_a']:.2f} A")
        if "hover_voltage_mean_v" in summary:
            print(f"  Medelspänning i hovring: {summary['hover_voltage_mean_v']:.2f} V")
        if "mot_thst_hover" in summary:
            print(f"  MOT_THST_HOVER: {summary['mot_thst_hover']:.3f}")
        print(f"  Tid till 25 % reserv: {fmt_min(summary.get('t_to_25pct_s'))}")
        fs = summary.get("failsafe_mode") or "ingen"
        print(f"  Tid till failsafe ({fs}): {fmt_min(summary.get('t_to_failsafe_s'))}")
        print(f"  Batteri vid avslut: {summary.get('batt_end')} %  {summary.get('volt_end')} V  läge {summary.get('mode_end')}")
        if summary.get("ok"):
            print("  Status: KLAR")
        else:
            print(f"  Status: MISSLYCKADES ({summary.get('error')})")
        summary_path = csv_path.with_suffix(".summary.txt")
        with summary_path.open("w") as fh:
            for k, v in summary.items():
                fh.write(f"{k}={v}\n")
        print(f"Sammanfattning: {summary_path}")
        print("SIM_SPEEDUP är återställd till 1.")


if __name__ == "__main__":
    sys.exit(main())
