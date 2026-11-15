"""Återskapa simuleringsmappar från SITL-dataflash (.BIN) när inspelaren inte körde.

Kedja: läs logs/sim/logs/*.BIN med DFReader -> dela upp i armade flygningar
-> bygg track.csv / summary.json / plan från CMD-punkter och ev. missions/*.plan
-> skriv till simuleringar/ med kalla = "återskapad från SITL-BIN".
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from pymavlink import DFReader

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from app.recorder import (  # noqa: E402
    SIM_DIR,
    TZ,
    build_summary,
    commit_message,
    format_iso,
    push_run,
    write_run,
)
from core.geo import distance_m  # noqa: E402

log = logging.getLogger("so1v6.app.backfill")

LOG_DIR = REPO / "logs" / "sim" / "logs"
MISSIONS = REPO / "missions"

# GPS-tid: vecka 0 börjar 6 jan 1980 00:00 GPS. UTC = GPS − 18 s (sedan 2017).
GPS_EPOCH = datetime(1980, 1, 6, tzinfo=timezone.utc)
GPS_UTC_LEAP_S = 18

# ArduCopter flightmode-nummer (Mode-fältet i MODE-meddelandet).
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
    16: "POSHOLD",
    17: "BRAKE",
    18: "THROW",
    21: "SMART_RTL",
    22: "FLOWHOLD",
    23: "FOLLOW",
    24: "ZIGZAG",
    27: "AUTO_RTL",
}

KALLA = "återskapad från SITL-BIN"


def gps_to_stockholm(week: int | float, gms: int | float) -> datetime:
    dt = GPS_EPOCH + timedelta(weeks=int(week), milliseconds=int(gms)) - timedelta(seconds=GPS_UTC_LEAP_S)
    return dt.astimezone(TZ)


def mode_name(mode) -> str:
    try:
        n = int(mode)
    except (TypeError, ValueError):
        return str(mode)
    return COPTER_MODES.get(n, str(n))


def _attr(msg, *names, default=None):
    for n in names:
        if hasattr(msg, n):
            return getattr(msg, n)
        if isinstance(msg, dict) and n in msg:
            return msg[n]
    return default


class FlightBuilder:
    """Bygger en flygning från BIN-meddelanden i tidsordning."""

    def __init__(self, bin_name: str) -> None:
        self.bin_name = bin_name
        self.armed = False
        self.mode = None
        self.lat = self.lon = self.alt = None
        self.spd = self.hdg = None
        self.volt = self.curr = self.mah = self.pct = None
        self.boot_offset_s: float | None = None  # wall_clock - TimeUS/1e6
        self.samples: list[dict] = []
        self._last_keep_us: int | None = None
        self.arm_us: int | None = None
        self.disarm_us: int | None = None
        self.cmd_sets: list[list[dict]] = []
        self._cmd_buf: dict[int, dict] = {}
        self._cmd_tot: int | None = None
        self.msgs: list[str] = []
        self.saw_rtl_item = False
        self.saw_hit_ground = False
        self.max_alt = 0.0

    def _wall(self, time_us: int) -> datetime | None:
        if self.boot_offset_s is None:
            return None
        return datetime.fromtimestamp(self.boot_offset_s + time_us / 1e6, TZ)

    def _retouch_sample_times(self) -> None:
        """Sätt väggklocka på sampel som togs innan första GPS-tiden fanns."""
        if self.boot_offset_s is None:
            return
        for row in self.samples:
            us = row.get("_time_us")
            if us is None:
                continue
            wall = datetime.fromtimestamp(self.boot_offset_s + us / 1e6, TZ)
            row["time"] = format_iso(wall)
            row["_epoch"] = wall.timestamp()

    def _note_gps_time(self, time_us: int, week, gms) -> None:
        if week is None or gms is None or int(week) <= 0:
            return
        wall = gps_to_stockholm(week, gms)
        # Första (eller bättre) offset från GPS-tid till TimeUS.
        self.boot_offset_s = wall.timestamp() - time_us / 1e6
        self._retouch_sample_times()

    def _flush_cmd_buf(self) -> None:
        if self._cmd_tot and len(self._cmd_buf) >= min(self._cmd_tot, 1):
            items = [self._cmd_buf[i] for i in sorted(self._cmd_buf) if i < self._cmd_tot]
            if items:
                self.cmd_sets.append(items)
        self._cmd_buf = {}

    def handle(self, msg) -> list[dict]:
        """Returnerar avslutade flygningar (0 eller 1) när disarm/loggend."""
        typ = msg.get_type() if hasattr(msg, "get_type") else msg.get("_type")
        time_us = int(_attr(msg, "TimeUS") or 0)
        finished: list[dict] = []

        if typ == "GPS":
            week, gms = _attr(msg, "GWk"), _attr(msg, "GMS")
            self._note_gps_time(time_us, week, gms)
            if _attr(msg, "Status", default=0) and int(_attr(msg, "Status", default=0)) >= 2:
                if _attr(msg, "Lat") is not None:
                    self.lat = float(msg.Lat if hasattr(msg, "Lat") else msg["Lat"])
                    self.lon = float(msg.Lng if hasattr(msg, "Lng") else msg["Lng"])
                if _attr(msg, "Spd") is not None:
                    self.spd = float(_attr(msg, "Spd"))
                if _attr(msg, "GCrs") is not None:
                    self.hdg = float(_attr(msg, "GCrs"))
        elif typ == "POS":
            self.lat = float(_attr(msg, "Lat"))
            self.lon = float(_attr(msg, "Lng"))
            rel = _attr(msg, "RelHomeAlt")
            if rel is not None:
                self.alt = float(rel)
                self.max_alt = max(self.max_alt, self.alt)
        elif typ == "BAT":
            if _attr(msg, "Volt") is not None:
                self.volt = float(_attr(msg, "Volt"))
            if _attr(msg, "Curr") is not None:
                self.curr = float(_attr(msg, "Curr"))
            if _attr(msg, "CurrTot") is not None:
                self.mah = float(_attr(msg, "CurrTot"))
            if _attr(msg, "RemPct") is not None:
                self.pct = float(_attr(msg, "RemPct"))
        elif typ == "ATT":
            if _attr(msg, "Yaw") is not None and self.hdg is None:
                self.hdg = float(_attr(msg, "Yaw"))
        elif typ == "MODE":
            self.mode = mode_name(_attr(msg, "Mode"))
        elif typ == "CMD":
            ctot = int(_attr(msg, "CTot") or 0)
            cnum = int(_attr(msg, "CNum") or 0)
            if ctot != self._cmd_tot:
                self._flush_cmd_buf()
                self._cmd_tot = ctot
            self._cmd_buf[cnum] = {
                "seq": cnum,
                "command": int(_attr(msg, "CId") or 0),
                "params": [
                    float(_attr(msg, "Prm1") or 0),
                    float(_attr(msg, "Prm2") or 0),
                    float(_attr(msg, "Prm3") or 0),
                    float(_attr(msg, "Prm4") or 0),
                    float(_attr(msg, "Lat") or 0),
                    float(_attr(msg, "Lng") or 0),
                    float(_attr(msg, "Alt") or 0),
                ],
                "frame": int(_attr(msg, "Frame") or 3),
                "lat": float(_attr(msg, "Lat") or 0),
                "lon": float(_attr(msg, "Lng") or 0),
                "alt": float(_attr(msg, "Alt") or 0),
            }
            if self._cmd_tot and len(self._cmd_buf) >= self._cmd_tot:
                self._flush_cmd_buf()
                self._cmd_tot = ctot
        elif typ == "MSG":
            text = str(_attr(msg, "Message") or "")
            self.msgs.append(text)
            if "Arming motors" in text and not self.armed:
                self.armed = True
                self.arm_us = time_us
                self.samples = []
                self._last_keep_us = None
                self.disarm_us = None
                self.saw_rtl_item = False
                self.saw_hit_ground = False
                self.max_alt = 0.0
            elif "Disarming motors" in text and self.armed:
                self._sample(time_us, force=True)
                self.armed = False
                self.disarm_us = time_us
                finished.append(self._finish())
            if "Mission:" in text and "RTL" in text:
                self.saw_rtl_item = True
            if "Hit ground" in text or "Land complete" in text:
                self.saw_hit_ground = True
        elif typ == "EV":
            ev = int(_attr(msg, "Id") or 0)
            # 10 = ARMED, 11 = DISARMED i AP_Logger (vissa versioner).
            if ev == 10 and not self.armed:
                self.armed = True
                self.arm_us = time_us
                self.samples = []
                self._last_keep_us = None
            elif ev == 11 and self.armed:
                self._sample(time_us, force=True)
                self.armed = False
                self.disarm_us = time_us
                finished.append(self._finish())

        if self.armed and typ in ("GPS", "POS", "BAT", "MODE"):
            self._sample(time_us)
        return finished

    def _sample(self, time_us: int, force: bool = False) -> None:
        if self.lat is None or self.lon is None:
            return
        if not force and self._last_keep_us is not None and (time_us - self._last_keep_us) < 1_000_000:
            return
        wall = self._wall(time_us)
        self.samples.append(
            {
                "time": format_iso(wall) if wall else None,
                "lat": self.lat,
                "lon": self.lon,
                "alt_rel": self.alt,
                "groundspeed": self.spd,
                "heading": self.hdg,
                "mode": self.mode,
                "armed": True if self.disarm_us is None or time_us < self.disarm_us else False,
                "battery_v": self.volt,
                "current_a": self.curr,
                "mah_used": self.mah,
                "battery_pct": self.pct,
                "_epoch": (wall.timestamp() if wall else time_us / 1e6),
                "_time_us": time_us,
            }
        )
        self._last_keep_us = time_us

    def flush_open(self) -> dict | None:
        """Om loggen tar slut medan farkosten fortfarande är armad."""
        if self.armed and self.samples:
            self.armed = False
            return self._finish(open_ended=True)
        return None

    def _finish(self, open_ended: bool = False) -> dict:
        self._retouch_sample_times()
        last_mode = self.samples[-1]["mode"] if self.samples else self.mode
        last_alt = self.samples[-1]["alt_rel"] if self.samples else self.alt
        if open_ended:
            if last_alt is not None and last_alt > 2.0:
                outcome, error = "aborted", "Loggen tog slut medan farkosten fortfarande var i luften."
            else:
                outcome, error = "aborted", "Loggen tog slut innan disarm loggades."
        elif last_mode in ("RTL", "SMART_RTL", "AUTO_RTL") and not self.saw_rtl_item:
            outcome, error = "RTL", None
        else:
            outcome, error = "landed", None
        home = None
        items = self.cmd_sets[-1] if self.cmd_sets else []
        if items:
            home = {"lat": items[0]["lat"], "lon": items[0]["lon"], "alt_m": items[0]["alt"]}
        elif self.samples:
            home = {"lat": self.samples[0]["lat"], "lon": self.samples[0]["lon"], "alt_m": 20.0}
        start_wall = self._wall(self.arm_us) if self.arm_us is not None else None
        return {
            "rows": list(self.samples),
            "outcome": outcome,
            "error": error,
            "cmd_items": items,
            "home": home,
            "bin_name": self.bin_name,
            "start": start_wall,
            "msgs": list(self.msgs[-20:]),
            "saw_rtl_item": self.saw_rtl_item,
        }


def extract_flights(bin_path: Path) -> list[dict]:
    reader = DFReader.DFReader_binary(str(bin_path))
    builder = FlightBuilder(bin_path.name)
    flights: list[dict] = []
    while True:
        msg = reader.recv_msg()
        if msg is None:
            break
        flights.extend(builder.handle(msg))
    open_ended = builder.flush_open()
    if open_ended:
        flights.append(open_ended)
    return flights


def qgc_plan_from_cmd_items(items: list[dict], name: str, home: dict | None, speed_m_s: float = 5.0) -> dict | None:
    if not items:
        return None
    # Hoppa över index 0 (hem) som i to_qgc_plan.
    mission_items = items[1:] if len(items) > 1 else items
    qgc_items = []
    jump = 1
    for row in mission_items:
        params = list(row["params"])
        if len(params) < 7:
            params = params + [0] * (7 - len(params))
        qgc_items.append(
            {
                "AMSLAltAboveTerrain": None,
                "Altitude": params[6],
                "AltitudeMode": 1,
                "autoContinue": True,
                "command": row["command"],
                "doJumpId": jump,
                "frame": row.get("frame") or 3,
                "params": params,
                "type": "SimpleItem",
            }
        )
        jump += 1
    if home is None and items:
        home = {"lat": items[0]["lat"], "lon": items[0]["lon"], "alt_m": items[0].get("alt") or 20}
    home = home or {"lat": 0, "lon": 0, "alt_m": 20}
    return {
        "fileType": "Plan",
        "groundStation": "SO1V6-ruttplanerare",
        "version": 1,
        "geoFence": {
            "circles": [{"center": [home["lat"], home["lon"]], "radius": 400, "inclusion": True}],
            "polygons": [],
            "version": 2,
        },
        "rallyPoints": {"points": [], "version": 2},
        "mission": {
            "cruiseSpeed": speed_m_s,
            "firmwareType": 3,
            "globalPlanAltitudeMode": 1,
            "hoverSpeed": speed_m_s,
            "items": qgc_items,
            "plannedHomePosition": [home["lat"], home["lon"], home.get("alt_m") or 20],
            "vehicleType": 2,
            "version": 2,
            "plannedHomePositionName": name,
        },
    }


def infer_params(items: list[dict]) -> dict:
    params = {
        "survey_alt_m": None,
        "speed_m_s": None,
        "rtl_at_end": False,
    }
    # MAV_CMD_NAV_TAKEOFF = 22, DO_CHANGE_SPEED = 178, NAV_RETURN_TO_LAUNCH = 20, NAV_WAYPOINT = 16
    alts = []
    for row in items:
        cmd = row["command"]
        p = row["params"]
        if cmd == 22:
            params["survey_alt_m"] = p[6]
        elif cmd == 178 and p[1]:
            params["speed_m_s"] = p[1]
        elif cmd == 20:
            params["rtl_at_end"] = True
        elif cmd == 16 and p[6]:
            alts.append(p[6])
    if params["survey_alt_m"] is None and alts:
        params["survey_alt_m"] = alts[0]
    return params


def plan_from_flight(flight: dict, name: str, matched_plan: dict | None = None) -> dict:
    items = flight.get("cmd_items") or []
    home = flight.get("home") or {}
    params = infer_params(items)
    points = []
    seq = 1
    for row in items:
        if row["command"] != 16:
            continue
        if row["lat"] == 0 and row["lon"] == 0:
            continue
        points.append(
            {
                "seq": seq,
                "lat": row["lat"],
                "lon": row["lon"],
                "alt_m": row["alt"],
                "is_pole": False,
                "hold_s": row["params"][0] if row["params"] else 0,
            }
        )
        seq += 1
    doc = {
        "name": name,
        "mode": "ledning" if points else "okand",
        "home": home,
        "params": params,
        "points": points,
        "kalla": KALLA,
        "sitl_bin": flight.get("bin_name"),
    }
    if matched_plan:
        doc["matchad_planfil"] = matched_plan.get("_path")
        # Behåll hem/parametrar från den matchade filen om de finns.
        mission = matched_plan.get("mission") or {}
        pos = mission.get("plannedHomePosition")
        if pos and len(pos) >= 2:
            doc["home"] = {"lat": pos[0], "lon": pos[1], "alt_m": pos[2] if len(pos) > 2 else 20}
        if mission.get("cruiseSpeed"):
            doc["params"]["speed_m_s"] = mission["cruiseSpeed"]
    return doc


def load_mission_plans(missions_dir: Path) -> list[tuple[Path, dict]]:
    out = []
    if not missions_dir.is_dir():
        return out
    for path in sorted(missions_dir.glob("*.plan")):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        doc["_path"] = str(path)
        out.append((path, doc))
    return out


def match_plan(flight: dict, plans: list[tuple[Path, dict]], max_home_m: float = 40.0) -> tuple[Path, dict] | None:
    home = flight.get("home") or {}
    if home.get("lat") is None:
        if not flight["rows"]:
            return None
        home = {"lat": flight["rows"][0]["lat"], "lon": flight["rows"][0]["lon"]}
    best = None
    best_d = max_home_m
    for path, doc in plans:
        pos = (doc.get("mission") or {}).get("plannedHomePosition") or []
        if len(pos) < 2:
            continue
        d = distance_m(home["lat"], home["lon"], pos[0], pos[1])
        if d < best_d:
            best = (path, doc)
            best_d = d
    return best


def flight_name(flight: dict, matched: tuple[Path, dict] | None) -> str:
    if matched:
        # 2026-11-15_1533_v1-hem-forst.plan -> v1-hem-forst
        stem = matched[0].stem
        parts = stem.split("_", 2)
        return parts[2] if len(parts) >= 3 else stem
    return "aterkapad-rutt"


def in_window(flight: dict, since: datetime | None, until: datetime | None) -> bool:
    start = flight.get("start")
    if start is None and flight["rows"]:
        raw = flight["rows"][0].get("time")
        if raw:
            start = datetime.fromisoformat(raw)
    if start is None:
        return False
    if start.tzinfo is None:
        start = start.replace(tzinfo=TZ)
    if since and start < since:
        return False
    if until and start > until:
        return False
    return True


def backfill(
    *,
    log_dir: Path = LOG_DIR,
    missions_dir: Path = MISSIONS,
    dest_dir: Path = SIM_DIR,
    since: datetime | None = None,
    until: datetime | None = None,
    push: bool = False,
    repo: Path | None = None,
) -> list[Path]:
    plans = load_mission_plans(missions_dir)
    written: list[Path] = []
    bins = sorted(log_dir.glob("*.BIN")) + sorted(log_dir.glob("*.bin"))
    # Hoppa över LASTLOG.TXT etc. Unika sökvägar, skippa tomma/pågående väldigt små.
    seen = set()
    for path in bins:
        key = path.resolve()
        if key in seen or path.name.upper() == "LASTLOG.TXT":
            continue
        seen.add(key)
        if path.stat().st_size < 1024:
            log.info("Hoppar över %s (för liten)", path.name)
            continue
        log.info("Läser %s", path.name)
        try:
            flights = extract_flights(path)
        except Exception:
            log.exception("Kunde inte läsa %s", path)
            continue
        for i, flight in enumerate(flights, 1):
            if not flight["rows"]:
                log.info("Hoppar över tom flygning i %s #%s", path.name, i)
                continue
            if not in_window(flight, since, until):
                start = flight.get("start")
                log.info("Hoppar över flygning i %s #%s (start %s utanför fönstret)", path.name, i, start)
                continue
            matched = match_plan(flight, plans)
            name = flight_name(flight, matched)
            plan_doc = plan_from_flight(flight, name, matched[1] if matched else None)
            qgc = None
            if matched:
                qgc = {k: v for k, v in matched[1].items() if k != "_path"}
            else:
                qgc = qgc_plan_from_cmd_items(flight.get("cmd_items") or [], name, flight.get("home"))
            dest = write_run(
                name=name,
                rows=flight["rows"],
                outcome=flight["outcome"],
                plan=plan_doc,
                qgc_plan=qgc,
                error=flight.get("error"),
                kalla=KALLA,
                started=flight.get("start"),
                base=dest_dir,
                extra_summary={
                    "sitl_bin": path.name,
                    "matchad_planfil": str(matched[0].relative_to(repo or REPO)) if matched else None,
                },
            )
            written.append(dest)
            if push:
                summary = build_summary(
                    name=name,
                    rows=flight["rows"],
                    outcome=flight["outcome"],
                    error=flight.get("error"),
                    kalla=KALLA,
                )
                msg = commit_message(name, flight["outcome"], summary.get("mah_used"))
                try:
                    push_run(dest, msg, repo=repo or REPO)
                except Exception:
                    log.exception("Kunde inte pusha återskapad simulering %s", dest)
    return written


def _parse_when(raw: str | None) -> datetime | None:
    if not raw:
        return None
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ)
    return dt.astimezone(TZ)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    p = argparse.ArgumentParser(description="Återskapa simuleringsmappar från SITL-BIN.")
    p.add_argument("--since", help="ISO-tid Europe/Stockholm, t.ex. 2026-11-15T16:30:00")
    p.add_argument("--until", help="ISO-tid, uteslut flygningar som startar efter denna")
    p.add_argument("--push", action="store_true", help="Committa och pusha varje mapp")
    p.add_argument("--log-dir", default=str(LOG_DIR))
    p.add_argument("--dest", default=str(SIM_DIR))
    args = p.parse_args(argv)
    written = backfill(
        log_dir=Path(args.log_dir),
        dest_dir=Path(args.dest),
        since=_parse_when(args.since),
        until=_parse_when(args.until),
        push=args.push,
    )
    if not written:
        print("Ingen armad flygning i fönstret.")
        return 0
    for d in written:
        summary = json.loads((d / "summary.json").read_text(encoding="utf-8"))
        print(
            f"{d.name}: utfall={summary['outcome']} tid={summary['duration_s']}s "
            f"sträcka={summary['distance_m']} m mAh={summary.get('mah_used')}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
