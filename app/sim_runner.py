"""SITL-anslutning för ruttplaneraren. Pratar bara med loopback, aldrig en riktig FC."""
from __future__ import annotations

import logging
import queue
import sys
import threading
import time
from pathlib import Path

from pymavlink import mavutil

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "sim"))

from app.recorder import TrackSampler, record_and_push
from core.geo import distance_m
from core.mission import build_mission_items, set_sim_geofence, upload_mission
from core.plan import Plan
from sim.relocate_home import relocate_sitl_home
from smoke_test import (  # noqa: E402
    command_long,
    connect,
    ekf_ok,
    get_param,
    gps_ok,
    poll,
    release_rc,
    reset_sitl_battery,
    set_mode,
    set_param,
)

log = logging.getLogger("so1v6.app.sitl")

# v1: hårdlåst till lokal SITL-port. Ingen annan värd accepteras.
SITL_CONN = "tcp:127.0.0.1:5762"


def _assert_sitl_conn(conn: str) -> None:
    if conn != SITL_CONN:
        raise RuntimeError(
            "v1 skickar aldrig något till en riktig farkost. "
            f"Tillåten anslutning är bara {SITL_CONN}, inte {conn!r}."
        )


class SimRunner:
    def __init__(self) -> None:
        self._cmd: queue.Queue = queue.Queue()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._abort = threading.Event()
        self._thread: threading.Thread | None = None
        self._master = None
        self.telemetry: dict = self._empty_telem("disconnected")
        self.job: dict = {"state": "idle"}

    @staticmethod
    def _empty_telem(conn_state: str) -> dict:
        return {
            "connected": conn_state == "connected",
            "conn_state": conn_state,
            "conn": SITL_CONN,
            "mode": None,
            "armed": False,
            "alt_m": None,
            "lat": None,
            "lon": None,
            "heading": None,
            "battery_pct": None,
            "voltage_v": None,
            "current_a": None,
            "consumed_mah": None,
            "groundspeed": None,
            "t_boot_ms": None,
            "updated_s": time.time(),
        }

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="sitl-runner", daemon=True)
        self._thread.start()
        log.info("SITL-tråd startad, mål %s", SITL_CONN)

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)
        self._close()

    def snapshot(self) -> dict:
        with self._lock:
            tel = dict(self.telemetry)
            job = dict(self.job)
        tel["job"] = job
        return tel

    def request_simulate(
        self,
        plan: Plan,
        wait_qgc: float = 5.0,
        reset_battery: bool = True,
        name: str = "rutt",
        preflight=None,
        route: dict | None = None,
    ) -> None:
        with self._lock:
            state = self.job.get("state")
            armed = self.telemetry.get("armed")
        if state in ("uploading", "flying", "rtl", "starting", "wait_gps", "arming", "move_home"):
            raise RuntimeError(f"En simulering pågår redan ({state}). Avbryt först.")
        if armed:
            raise RuntimeError("Farkosten är redan armad i SITL. Avbryt/RTL och vänta på landning.")
        self._abort.clear()
        self._cmd.put(("simulate", plan, wait_qgc, reset_battery, name, preflight, route))
        log.info("Simulering köad (%s, %d punkter, namn=%s)", plan.mode, len(plan.points), name)

    def request_rtl(self) -> None:
        self._abort.set()
        self._cmd.put(("rtl",))
        log.info("RTL/avbryt begärt")

    def _close(self) -> None:
        if self._master is not None:
            try:
                release_rc(self._master)
            except Exception:
                pass
            try:
                self._master.close()
            except Exception:
                pass
            self._master = None
        with self._lock:
            self.telemetry = self._empty_telem("disconnected")

    def _ensure_connected(self) -> bool:
        if self._master is not None:
            return True
        try:
            _assert_sitl_conn(SITL_CONN)
            log.info("Ansluter till SITL %s", SITL_CONN)
            self._master = connect(SITL_CONN)
            _raise_on_eof(self._master)
            with self._lock:
                self.telemetry["conn_state"] = "connected"
                self.telemetry["connected"] = True
            return True
        except Exception as exc:
            log.warning("Kunde inte ansluta till SITL: %s", exc)
            self._master = None
            with self._lock:
                self.telemetry = self._empty_telem("disconnected")
                self.telemetry["error"] = str(exc)
            return False

    def _poll(self, hold_rc: bool = False, throttle: int = 1000) -> dict:
        state = {
            "mode": None,
            "armed": False,
            "alt_m": float("nan"),
            "lat": float("nan"),
            "lon": float("nan"),
            "heading": float("nan"),
            "battery_pct": float("nan"),
            "voltage_v": float("nan"),
            "current_a": float("nan"),
            "consumed_mah": float("nan"),
            "groundspeed": float("nan"),
        }
        # Återanvänd senaste kända värden så fält inte blinkar tomma.
        with self._lock:
            for k in state:
                v = self.telemetry.get(k)
                if v is not None:
                    state[k] = v
        if self._master is None:
            return state
        try:
            poll(self._master, state, timeout=0.25, hold_rc=hold_rc, throttle=throttle)
        except Exception as exc:
            log.warning("MAVLink-poll misslyckades: %s", exc)
            self._close()
            return state
        tel = {
            "connected": True,
            "conn_state": "connected",
            "conn": SITL_CONN,
            "mode": state.get("mode"),
            "armed": bool(state.get("armed")),
            "alt_m": _fin(state.get("alt_m")),
            "lat": _fin(state.get("lat")),
            "lon": _fin(state.get("lon")),
            "heading": _fin(state.get("heading")),
            "battery_pct": _fin(state.get("battery_pct")),
            "voltage_v": _fin(state.get("voltage_v")),
            "current_a": _fin(state.get("current_a")),
            "consumed_mah": _fin(state.get("consumed_mah")),
            "groundspeed": _fin(state.get("groundspeed")),
            "updated_s": time.time(),
        }
        with self._lock:
            self.telemetry.update(tel)
        return state

    def _set_job(self, **kwargs) -> None:
        with self._lock:
            self.job.update(kwargs)

    def _loop(self) -> None:
        while not self._stop.is_set():
            if not self._ensure_connected():
                time.sleep(2.0)
                continue
            try:
                cmd = self._cmd.get(timeout=0.2)
            except queue.Empty:
                self._poll(hold_rc=False)
                continue
            kind = cmd[0]
            try:
                if kind == "simulate":
                    self._fly(*cmd[1:])
                elif kind == "rtl":
                    self._do_rtl()
            except Exception as exc:
                log.exception("SITL-kommando misslyckades")
                self._set_job(state="error", stage="fel", error=str(exc), finished_s=time.time())

    def _do_rtl(self) -> None:
        if self._master is None:
            raise RuntimeError("Inte ansluten till SITL.")
        log.info("Sätter RTL")
        set_mode(self._master, "RTL")
        self._set_job(state="rtl", stage="RTL", event="rtl_requested")

    def _wait_fix(self, timeout: float = 60.0) -> dict:
        deadline = time.time() + timeout
        st: dict = {}
        while time.time() < deadline:
            st = self._poll(hold_rc=False)
            if gps_ok(st) and ekf_ok(st):
                return st
            if self._abort.is_set():
                raise RuntimeError("Avbruten före start")
        raise RuntimeError("GPS-fix eller EKF blev inte redo inom 60 s")

    def _maybe_relocate(self, plan: Plan) -> None:
        """Starta om SITL med planens hem om farkosten inte redan är där."""
        with self._lock:
            cur_lat = self.telemetry.get("lat")
            cur_lon = self.telemetry.get("lon")
        need = True
        if isinstance(cur_lat, (int, float)) and isinstance(cur_lon, (int, float)):
            d = distance_m(cur_lat, cur_lon, plan.home_lat, plan.home_lon)
            need = d > 15.0
            log.info("SITL är %.0f m från valt hem (tröskel 15 m)", d)
        if not need:
            return
        self._set_job(state="move_home", stage="flyttar_hem")
        log.info("Flyttar SITL-hem till %.6f, %.6f (lämnar MAVProxy/5770)", plan.home_lat, plan.home_lon)
        self._close()
        relocate_sitl_home(plan.home_lat, plan.home_lon, plan.home_alt_m, 0.0, speedup=1.0)
        # Vänta in att 5762 tar emot en ny anslutning.
        deadline = time.time() + 20
        while time.time() < deadline:
            if self._ensure_connected():
                break
            time.sleep(0.5)
        else:
            raise RuntimeError("Kunde inte återansluta till SITL efter flytt av hem.")

    def _sample(self, sampler: TrackSampler) -> None:
        with self._lock:
            tel = dict(self.telemetry)
        sampler.maybe_add(tel)

    def _save_run(self, sampler: TrackSampler, *, name: str, plan: Plan, preflight, route, outcome: str, error: str | None) -> None:
        try:
            with self._lock:
                tel = dict(self.telemetry)
            rows = sampler.finish(tel)
            mah_estimate = None
            if preflight is not None and getattr(preflight, "battery", None) is not None:
                mah_estimate = preflight.battery.total_mah
            record_and_push(
                name=name or "rutt",
                rows=rows,
                outcome=outcome,
                plan=plan,
                preflight=preflight,
                route=route,
                error=error,
                mah_estimate=mah_estimate,
                kalla="ruttplanerare",
                push=True,
                background=True,
            )
        except Exception:
            log.exception("Kunde inte spara simulering (appen kör vidare)")

    def _fly(self, plan: Plan, wait_qgc: float, reset_battery: bool, name: str = "rutt", preflight=None, route=None) -> None:
        _assert_sitl_conn(SITL_CONN)
        t0 = time.time()
        sampler = TrackSampler()
        outcome = "error"
        error_text = None
        user_rtl = False
        self._set_job(
            state="starting",
            stage="startar",
            error=None,
            started_s=t0,
            mode_plan=plan.mode,
            points=len(plan.points),
            photos=0,
            name=name,
        )
        yaw_prev = speed_prev = None
        try:
            try:
                self._maybe_relocate(plan)
            except RuntimeError as exc:
                if "Avbruten" in str(exc):
                    outcome = "aborted"
                    error_text = "Avbruten före start"
                    self._set_job(state="idle", stage=None, error=error_text)
                    return
                raise

            self._set_job(state="wait_gps", stage="väntar_på_GPS")
            try:
                self._wait_fix(60)
            except RuntimeError as exc:
                if "Avbruten" in str(exc):
                    outcome = "aborted"
                    error_text = "Avbruten före start"
                    self._set_job(state="idle", stage=None, error=error_text)
                    return
                raise

            master = self._master
            if master is None:
                raise RuntimeError("Inte ansluten till SITL.")

            if plan.mode == "ledning":
                yaw_prev = get_param(master, "WP_YAW_BEHAVIOR")
                set_param(master, "WP_YAW_BEHAVIOR", 0)
            speed_prev = get_param(master, "WP_SPD")
            set_param(master, "WP_SPD", float(plan.speed_m_s))
            set_sim_geofence(master, plan, get_param, set_param, command_long, log=log.info)

            self._set_job(state="uploading", stage="laddar_upp")
            items = build_mission_items(master, plan)
            upload_mission(master, items, log=log.info)
            self._set_job(state="waiting_qgc", stage="väntar_på_QGC")
            wait_end = time.time() + max(0.0, wait_qgc)
            while time.time() < wait_end:
                self._poll(hold_rc=False)
                self._sample(sampler)
                if self._abort.is_set():
                    outcome = "aborted"
                    error_text = "Avbruten före start"
                    self._set_job(state="idle", error=error_text)
                    return

            if reset_battery:
                reset_sitl_battery(master)
                self._poll(hold_rc=False)
                self._sample(sampler)

            self._set_job(state="arming", stage="armar")
            set_mode(master, "GUIDED")
            deadline = time.time() + 15
            while time.time() < deadline:
                st = self._poll(hold_rc=False, throttle=1000)
                self._sample(sampler)
                if st.get("mode") == "GUIDED":
                    break
            else:
                raise RuntimeError("Kom inte in i GUIDED")

            master.mav.command_long_send(
                master.target_system,
                master.target_component,
                mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
                0, 1, 0, 0, 0, 0, 0, 0,
            )
            deadline = time.time() + 20
            while time.time() < deadline:
                st = self._poll(hold_rc=False, throttle=1000)
                self._sample(sampler)
                if st.get("armed"):
                    break
                if self._abort.is_set():
                    break
            else:
                raise RuntimeError("Arming misslyckades (kolla SITL-loggar / prearm)")

            if self._abort.is_set() and not st.get("armed"):
                outcome = "aborted"
                error_text = "Avbruten före start"
                self._set_job(state="idle", error=error_text)
                return

            set_mode(master, "AUTO")
            self._set_job(state="flying", stage="flyger", air_s=time.time())
            t_air = time.time()
            deadline = time.time() + 15 * 60
            while time.time() < deadline:
                if self._abort.is_set() and (st.get("mode") not in ("RTL", "LAND")):
                    try:
                        set_mode(master, "RTL")
                        user_rtl = True
                        self._set_job(state="rtl", stage="RTL")
                    except Exception as exc:
                        log.warning("Kunde inte sätta RTL: %s", exc)
                    self._abort.clear()
                st = self._poll(hold_rc=True, throttle=1500)
                self._sample(sampler)
                landed = (not st.get("armed")) and (
                    (st.get("alt_m") or 99) < 1.0
                    or st.get("landed_state") == mavutil.mavlink.MAV_LANDED_STATE_ON_GROUND
                )
                if landed and time.time() - t_air > 10:
                    outcome = "RTL" if user_rtl else "landed"
                    self._set_job(
                        state="landed",
                        stage="landad",
                        finished_s=time.time(),
                        t_air_s=time.time() - t_air,
                        error=None,
                        outcome=outcome,
                    )
                    log.info("Simulering landad efter %.1f s (utfall %s)", time.time() - t_air, outcome)
                    return
            raise RuntimeError("Timeout: simuleringen landade inte inom 15 min")
        except Exception as exc:
            if outcome == "error" and error_text is None:
                if "Avbruten" in str(exc):
                    outcome = "aborted"
                error_text = str(exc)
            raise
        finally:
            try:
                if self._master is not None:
                    release_rc(self._master)
                    if yaw_prev is not None:
                        set_param(self._master, "WP_YAW_BEHAVIOR", float(yaw_prev))
                    if speed_prev is not None:
                        set_param(self._master, "WP_SPD", float(speed_prev))
            except Exception as exc:
                log.warning("Kunde inte återställa WP-parametrar: %s", exc)
            self._save_run(
                sampler,
                name=name,
                plan=plan,
                preflight=preflight,
                route=route,
                outcome=outcome,
                error=error_text,
            )


def _raise_on_eof(master) -> None:
    """Gör att en stängd SITL-socket kastar i stället för att spinna.

    pymavlinks mavtcp (autoreconnect=False) skriver bara "EOF on TCP socket"
    till stdout och returnerar b"" när SITL stänger anslutningen. recv_match
    loopar då tight och fyllde planner.stdout.log (116 GB, 2026-11-17/18)
    utan att _poll någonsin såg ett fel. Med detta stängs anslutningen och
    _loop återansluter var 2:a sekund med en varning i planner.log.
    """

    def _lost(*_args, **_kwargs):
        raise ConnectionError("SITL stängde TCP-anslutningen (EOF)")

    if hasattr(master, "handle_eof"):
        master.handle_eof = _lost
    if hasattr(master, "handle_disconnect"):
        master.handle_disconnect = _lost


def _fin(v):
    if v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if f != f:  # nan
        return None
    return f
