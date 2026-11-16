#!/usr/bin/env python3
"""Enhetstester för simuleringsinspelaren. Rör inte en körande SITL."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from app.backfill import (  # noqa: E402
    FlightBuilder,
    KALLA,
    gps_to_stockholm,
    in_window,
    infer_params,
    plan_from_flight,
    qgc_plan_from_cmd_items,
)
from app.recorder import (  # noqa: E402
    TRACK_FIELDS,
    TrackSampler,
    UTFALL_SV,
    build_summary,
    commit_message,
    push_run,
    read_track_csv,
    run_folder_name,
    safe_slug,
    unique_run_dir,
    write_run,
)
from core.mission import validate_qgc_plan  # noqa: E402
from sim.relocate_home import sitl_detach_command  # noqa: E402


TZ_NAME = "Europe/Stockholm"


def _dt(h, m, s=0):
    return datetime(2026, 11, 15, h, m, s, tzinfo=__import__("zoneinfo").ZoneInfo(TZ_NAME))


def _row(t, lat, lon, alt, **kw):
    base = {
        "time": t.isoformat(timespec="seconds"),
        "lat": lat,
        "lon": lon,
        "alt_rel": alt,
        "groundspeed": kw.get("groundspeed", 5.0),
        "heading": kw.get("heading", 0.0),
        "mode": kw.get("mode", "AUTO"),
        "armed": kw.get("armed", True),
        "battery_v": kw.get("battery_v", 24.5),
        "current_a": kw.get("current_a", 10.0),
        "mah_used": kw.get("mah_used", 0.0),
        "battery_pct": kw.get("battery_pct", 100.0),
        "_epoch": t.timestamp(),
    }
    base.update(kw)
    return base


class FakeMsg(dict):
    def __init__(self, typ, **fields):
        super().__init__(fields)
        self._type = typ
        for k, v in fields.items():
            setattr(self, k, v)

    def get_type(self):
        return self._type


class RecorderTests(unittest.TestCase):
    def test_slug_and_folder_name(self):
        self.assertEqual(safe_slug("v1 hem först!"), "v1_hem_först")
        self.assertEqual(safe_slug(""), "rutt")
        name = run_folder_name(_dt(17, 13), "Min rutt")
        self.assertEqual(name, "2026-11-15_1713_Min_rutt")

    def test_unique_run_dir_suffix(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            first = unique_run_dir(base, _dt(17, 13), "rutt")
            first.mkdir()
            second = unique_run_dir(base, _dt(17, 13), "rutt")
            self.assertNotEqual(first, second)
            self.assertTrue(second.name.endswith("_2"))

    def test_sampler_is_about_one_hz(self):
        sampler = TrackSampler(interval_s=1.0)
        t0 = _dt(17, 13, 0)
        for i in range(25):
            # 0,2 s steg: 25 sampel -> ca 5 behållna + ev. sista
            sampler.maybe_add(
                {"lat": 64.75, "lon": 20.95, "alt_m": 10, "armed": True, "mode": "AUTO"},
                when=t0 + timedelta(milliseconds=200 * i),
            )
        rows = sampler.finish()
        self.assertGreaterEqual(len(rows), 5)
        self.assertLessEqual(len(rows), 8)

    def test_summary_distance_battery_and_readme(self):
        # 100 m norrut ungefär (111,32 m per grad lat).
        t0 = _dt(17, 13, 0)
        t1 = _dt(17, 15, 7)
        rows = [
            _row(t0, 64.7500, 20.9528, 0.1, mah_used=0, battery_pct=100, mode="GUIDED"),
            _row(t0 + timedelta(seconds=30), 64.75045, 20.9528, 30.0, mah_used=80, battery_pct=96, mode="AUTO"),
            _row(t1, 64.75090, 20.9528, 0.2, mah_used=288, battery_pct=87, mode="RTL", armed=False),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            dest = write_run(
                name="test-rutt",
                rows=rows,
                outcome="landed",
                plan={"mode": "ledning", "home": {"lat": 64.7507, "lon": 20.9528}, "params": {"survey_alt_m": 30}},
                mah_estimate=260,
                kalla="ruttplanerare",
                started=t0,
                base=Path(tmp),
            )
            self.assertTrue((dest / "plan.json").is_file())
            self.assertTrue((dest / "track.csv").is_file())
            self.assertTrue((dest / "summary.json").is_file())
            self.assertTrue((dest / "README.md").is_file())
            summary = json.loads((dest / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["outcome"], "landed")
            self.assertEqual(summary["tidzon"], "Europe/Stockholm")
            self.assertTrue(summary["start_tid"].startswith("2026-11-15T17:13:00"))
            self.assertIn("+01:00", summary["start_tid"])
            self.assertAlmostEqual(summary["duration_s"], 127.0, delta=1)
            self.assertGreater(summary["distance_m"], 90)
            self.assertLess(summary["distance_m"], 120)
            self.assertEqual(summary["max_alt_m"], 30.0)
            self.assertEqual(summary["battery_start_pct"], 100)
            self.assertEqual(summary["battery_end_pct"], 87)
            self.assertEqual(summary["mah_used"], 288)
            self.assertEqual(summary["mah_estimate"], 260)
            plan = json.loads((dest / "plan.json").read_text(encoding="utf-8"))
            self.assertEqual(plan["plan"]["home"]["lat"], 64.7507)
            self.assertEqual(plan["plan"]["params"]["survey_alt_m"], 30)
            csv_rows = read_track_csv(dest / "track.csv")
            header = (dest / "track.csv").read_text(encoding="utf-8").splitlines()[0].split(",")
            self.assertEqual(header, TRACK_FIELDS)
            self.assertEqual(len(csv_rows), 3)
            self.assertTrue(csv_rows[0]["armed"])
            readme = (dest / "README.md").read_text(encoding="utf-8")
            self.assertIn("landad", readme)
            self.assertIn("288 mAh", readme)
            self.assertIn("kalkyl 260 mAh", readme)
            self.assertIn("Europe/Stockholm", readme)

    def test_commit_message_swedish(self):
        self.assertEqual(commit_message("v1-hem-forst", "landed", 288), "Simulering: v1-hem-forst (landad, 288 mAh)")
        self.assertEqual(commit_message("rutt", "aborted", None), "Simulering: rutt (avbruten, mAh okänd)")
        self.assertEqual(commit_message("x", "RTL", 100.4), "Simulering: x (RTL, 100 mAh)")
        self.assertEqual(commit_message("x", "error", 0), "Simulering: x (fel, 0 mAh)")
        self.assertEqual(set(UTFALL_SV), {"landed", "RTL", "aborted", "error"})

    def test_push_run_on_temp_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            (repo / "README.md").write_text("test\n", encoding="utf-8")
            (repo / "simuleringar").mkdir()
            (repo / "simuleringar" / "README.md").write_text("förklaring\n", encoding="utf-8")
            subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)
            # Ingen remote: vi testar commit-delen genom att fånga push-felet? Nej,
            # push_run kör git push. Skapa en bar remote.
            bare = Path(tmp) / "bare.git"
            subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
            subprocess.run(["git", "remote", "add", "origin", str(bare)], cwd=repo, check=True)
            subprocess.run(["git", "branch", "-M", "main"], cwd=repo, check=True)
            subprocess.run(["git", "push", "-u", "origin", "main"], cwd=repo, check=True, capture_output=True)

            t0 = _dt(17, 20, 0)
            dest = write_run(
                name="push-test",
                rows=[_row(t0, 64.75, 20.95, 10, mah_used=50, battery_pct=98)],
                outcome="landed",
                plan={"home": {"lat": 64.75, "lon": 20.95}},
                started=t0,
                base=repo / "simuleringar",
            )
            push_run(dest, commit_message("push-test", "landed", 50), repo=repo)
            log = subprocess.check_output(["git", "log", "-1", "--pretty=%s"], cwd=repo, text=True)
            self.assertEqual(log.strip(), "Simulering: push-test (landad, 50 mAh)")
            files = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=repo, text=True)
            self.assertIn("track.csv", files)
            self.assertIn("summary.json", files)
            # En andra push utan ändring ska inte krascha.
            push_run(dest, "ska inte committa", repo=repo)

    def test_unknown_outcome_rejected(self):
        with self.assertRaises(ValueError):
            build_summary(name="x", rows=[], outcome="flying")


class BackfillTests(unittest.TestCase):
    def test_gps_week_to_stockholm(self):
        # Samma värde som i 00000005.BIN: söndag 15 nov 2026 15:31:49 Europe/Stockholm.
        dt = gps_to_stockholm(2445, 52327400)
        self.assertEqual(dt.tzinfo.key if hasattr(dt.tzinfo, "key") else "Europe/Stockholm", "Europe/Stockholm")
        self.assertEqual(dt.strftime("%Y-%m-%d %H:%M:%S"), "2026-11-15 15:31:49")

    def test_builder_splits_armed_flights_and_1hz(self):
        b = FlightBuilder("00000099.BIN")
        week, gms0 = 2445, 58398000  # ca 17:13 Stockholm
        finished = []
        # 5 sekunder i luften, POS var 0,2 s, men track ska grovt bli 1 Hz.
        for i in range(26):
            tus = 1_000_000 + i * 200_000
            gms = gms0 + i * 200
            finished.extend(b.handle(FakeMsg("GPS", TimeUS=tus, GWk=week, GMS=gms, Status=6, Lat=64.765, Lng=20.841, Spd=5.0, GCrs=180.0)))
            if i == 0:
                finished.extend(b.handle(FakeMsg("MSG", TimeUS=tus, Message="Arming motors")))
            finished.extend(b.handle(FakeMsg(
                "POS", TimeUS=tus, Lat=64.765 + i * 0.00001, Lng=20.841, Alt=70, RelHomeAlt=30.0 + (0.1 if i else 0)
            )))
            finished.extend(b.handle(FakeMsg(
                "BAT", TimeUS=tus, Volt=24.5, Curr=10.0, CurrTot=float(i), RemPct=100 - i / 5
            )))
            finished.extend(b.handle(FakeMsg("MODE", TimeUS=tus, Mode=3, ModeNum=3)))
        finished.extend(b.handle(FakeMsg("MSG", TimeUS=6_000_000, Message="Disarming motors")))
        self.assertEqual(len(finished), 1)
        flight = finished[0]
        self.assertEqual(flight["outcome"], "landed")
        self.assertGreaterEqual(len(flight["rows"]), 5)
        self.assertLessEqual(len(flight["rows"]), 8)
        self.assertTrue(all(r["time"] and "+01:00" in r["time"] for r in flight["rows"]))
        self.assertTrue(in_window(flight, _dt(16, 30), None))
        self.assertFalse(in_window(flight, _dt(17, 30), None))

    def test_samples_before_gps_time_get_retouched(self):
        b = FlightBuilder("x.BIN")
        # Arm and sample BEFORE any GPS week/ms arrives.
        b.handle(FakeMsg("MSG", TimeUS=2_000_000, Message="Arming motors"))
        b.handle(FakeMsg("POS", TimeUS=2_000_000, Lat=64.76, Lng=20.84, Alt=70, RelHomeAlt=5.0))
        b.handle(FakeMsg("BAT", TimeUS=2_000_000, Volt=25.0, Curr=10, CurrTot=0, RemPct=100))
        self.assertTrue(b.samples)
        self.assertTrue(b.samples[0]["time"] is None or b.samples[0]["time"].startswith("1970"))
        # GPS time arrives one second later (same week as the 17:13 Stockholm fixture).
        b.handle(FakeMsg("GPS", TimeUS=3_000_000, GWk=2445, GMS=58398000, Status=6, Lat=64.76, Lng=20.84, Spd=5, GCrs=0))
        b.handle(FakeMsg("POS", TimeUS=3_000_000, Lat=64.76, Lng=20.84, Alt=70, RelHomeAlt=10.0))
        b.handle(FakeMsg("MSG", TimeUS=4_000_000, Message="Disarming motors"))
        # handle(Disarm) finishes the flight; samples must all be in 2026.
        # Re-run a clean flight that ends via flush to inspect builder samples? Disarm already finished
        # and copied rows. Parse from a new builder ending with flush after GPS.
        b2 = FlightBuilder("x.BIN")
        b2.handle(FakeMsg("MSG", TimeUS=2_000_000, Message="Arming motors"))
        b2.handle(FakeMsg("POS", TimeUS=2_000_000, Lat=64.76, Lng=20.84, Alt=70, RelHomeAlt=5.0))
        b2.handle(FakeMsg("GPS", TimeUS=3_000_000, GWk=2445, GMS=58398000, Status=6, Lat=64.76, Lng=20.84, Spd=5, GCrs=0))
        flight = b2.flush_open()
        self.assertTrue(all(r["time"] and r["time"].startswith("2026-11-15T") for r in flight["rows"]))
        # 2e6 us is 1 s before the GPS at 3e6 us / GMS 58398000.
        self.assertLess(flight["rows"][0]["_epoch"], flight["rows"][-1]["_epoch"])

    def test_open_ended_flight_is_aborted(self):

        b = FlightBuilder("x.BIN")
        b.handle(FakeMsg("GPS", TimeUS=1_000_000, GWk=2445, GMS=58398000, Status=6, Lat=64.76, Lng=20.84, Spd=5, GCrs=0))
        b.handle(FakeMsg("MSG", TimeUS=1_000_000, Message="Arming motors"))
        b.handle(FakeMsg("POS", TimeUS=1_000_000, Lat=64.76, Lng=20.84, Alt=70, RelHomeAlt=25.0))
        b.handle(FakeMsg("BAT", TimeUS=1_000_000, Volt=24.0, Curr=10, CurrTot=10, RemPct=99))
        flight = b.flush_open()
        self.assertIsNotNone(flight)
        self.assertEqual(flight["outcome"], "aborted")
        self.assertIn("i luften", flight["error"])

    def test_qgc_plan_from_cmd_and_params(self):
        items = [
            {"seq": 0, "command": 16, "params": [0, 0, 0, 0, 64.75, 20.95, 20], "frame": 0, "lat": 64.75, "lon": 20.95, "alt": 20},
            {"seq": 1, "command": 22, "params": [0, 0, 0, 0, 64.75, 20.95, 30], "frame": 3, "lat": 64.75, "lon": 20.95, "alt": 30},
            {"seq": 2, "command": 178, "params": [1, 5, 0, 0, 0, 0, 0], "frame": 2, "lat": 0, "lon": 0, "alt": 0},
            {"seq": 3, "command": 16, "params": [0, 0, 0, 0, 64.751, 20.951, 30], "frame": 3, "lat": 64.751, "lon": 20.951, "alt": 30},
            {"seq": 4, "command": 20, "params": [0, 0, 0, 0, 0, 0, 0], "frame": 3, "lat": 0, "lon": 0, "alt": 0},
        ]
        params = infer_params(items)
        self.assertEqual(params["survey_alt_m"], 30)
        self.assertEqual(params["speed_m_s"], 5)
        self.assertTrue(params["rtl_at_end"])
        doc = qgc_plan_from_cmd_items(items, "test", {"lat": 64.75, "lon": 20.95, "alt_m": 20})
        errs = validate_qgc_plan(doc)
        self.assertEqual(errs, [])
        plan = plan_from_flight({"cmd_items": items, "home": {"lat": 64.75, "lon": 20.95, "alt_m": 20}, "bin_name": "x.BIN"}, "test")
        self.assertEqual(plan["kalla"], KALLA)
        self.assertEqual(len(plan["points"]), 2)  # hem-WP + survey-WP (takeoff/rtl räknas inte)

    def test_write_backfilled_folder(self):
        t0 = _dt(17, 13, 0)
        rows = [_row(t0, 64.765, 20.841, 0.1, mah_used=0, battery_pct=100),
                _row(t0 + timedelta(seconds=60), 64.766, 20.842, 50, mah_used=150, battery_pct=93)]
        flight_plan = plan_from_flight(
            {"cmd_items": [], "home": {"lat": 64.765, "lon": 20.841, "alt_m": 20}, "bin_name": "00000006.BIN"},
            "aterkapad-rutt",
        )
        with tempfile.TemporaryDirectory() as tmp:
            dest = write_run(
                name="aterkapad-rutt",
                rows=rows,
                outcome="landed",
                plan=flight_plan,
                kalla=KALLA,
                started=t0,
                base=Path(tmp),
                extra_summary={"sitl_bin": "00000006.BIN"},
            )
            summary = json.loads((dest / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["kalla"], "återskapad från SITL-BIN")
            self.assertEqual(summary["sitl_bin"], "00000006.BIN")
            readme = (dest / "README.md").read_text(encoding="utf-8")
            self.assertIn("återskapad från SITL-BIN", readme)


class RelocateTests(unittest.TestCase):
    def test_start_sitl_only_script_is_detached(self):
        script = (REPO / "sim" / "start_sitl_only.sh").read_text(encoding="utf-8")
        self.assertIn("daemonize_exec.py", script)
        self.assertIn("mavproxy", script.lower())  # nämns bara som något som INTE rörs
        self.assertIn("Rör inte MAVProxy", script)
        helper = (REPO / "sim" / "daemonize_exec.py").read_text(encoding="utf-8")
        self.assertIn("os.setsid", helper)
        self.assertIn("os.fork", helper)

    def test_sitl_launch_uses_setsid_nohup(self):
        argv, shell = sitl_detach_command(
            bin_path="/workspace/ardupilot/build/sitl/bin/arducopter",
            model="bfx:../../sim/frames/so1v6.json",
            speedup=1.0,
            home="64.7507,20.9528,20.0,0.0",
            defaults="copter.parm,so1v6.parm",
            log_path="/tmp/sitl.log",
        )
        self.assertEqual(argv[0], "bash")
        self.assertIn("setsid", shell)
        self.assertIn("nohup", shell)
        self.assertIn("/dev/null", shell)
        self.assertIn("echo $!", shell)
        # Själva binären skickas som argument, inte interpolerad i skalsträngen.
        self.assertIn("/workspace/ardupilot/build/sitl/bin/arducopter", argv)


if __name__ == "__main__":
    raise SystemExit(unittest.main(verbosity=2))
