#!/usr/bin/env python3
"""Enhetstester för sidecar och NavState. Ingen GPIO, kamera, serieport eller SSH."""
from __future__ import annotations

import json
import math
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "pi") not in sys.path:
    sys.path.insert(0, str(ROOT / "pi"))

import drone_cam  # noqa: E402


class FakeMsg:
    def __init__(self, typ: str, **fields):
        self._typ = typ
        for key, value in fields.items():
            setattr(self, key, value)

    def get_type(self) -> str:
        return self._typ


class TestSidecar(unittest.TestCase):
    def test_build_and_write_roundtrip(self):
        utc = datetime(2026, 11, 17, 12, 0, 8, tzinfo=timezone.utc)
        payload = drone_cam.build_sidecar(
            fil="insp_20261117_120008_0001.jpg",
            utc=utc,
            lat=64.77478106,
            lon=20.77611445,
            alt_m=118.4,
            fix=3,
            sats=14,
            eph=80,
            kurs_deg=47.2,
            roll_deg=1.25,
            pitch_deg=-2.5,
            yaw_deg=47.2,
            soc_temp_c=51.3,
        )
        self.assertEqual(payload["version"], 1)
        self.assertEqual(payload["fix"], 3)
        self.assertEqual(payload["kurs_deg"], 47.2)
        self.assertIn("30", payload["anmarkning"])
        with tempfile.TemporaryDirectory() as tmp:
            jpg = Path(tmp) / "insp_20261117_120008_0001.jpg"
            jpg.write_bytes(b"not-a-real-jpeg")
            dest = drone_cam.write_sidecar(jpg, payload)
            self.assertEqual(dest.name, "insp_20261117_120008_0001.json")
            self.assertFalse(dest.with_name(dest.name + ".tmp").exists())
            data = json.loads(dest.read_text(encoding="utf-8"))
            self.assertEqual(data["lat"], payload["lat"])
            self.assertEqual(data["kurs_deg"], 47.2)
            self.assertEqual(data["utc"], "2026-11-17T12:00:08+00:00")

    def test_sidecar_allows_missing_gps(self):
        payload = drone_cam.build_sidecar(
            fil="insp_20261117_120000_0000.jpg",
            utc="2026-11-17T12:00:00+00:00",
            lat=None,
            lon=None,
            alt_m=None,
        )
        self.assertIsNone(payload["lat"])
        self.assertIsNone(payload["kurs_deg"])


class TestKurs(unittest.TestCase):
    def test_gpi_preferred_over_attitude(self):
        gpi = FakeMsg("GLOBAL_POSITION_INT", hdg=12345)  # 123.45°
        att = FakeMsg("ATTITUDE", roll=0.0, pitch=0.0, yaw=math.radians(10))
        self.assertAlmostEqual(drone_cam.kurs_from_messages(gpi=gpi, attitude=att), 123.45, places=2)

    def test_unknown_gpi_falls_back_to_vfr_then_yaw(self):
        gpi = FakeMsg("GLOBAL_POSITION_INT", hdg=65535)
        vfr = FakeMsg("VFR_HUD", heading=80)
        self.assertEqual(drone_cam.kurs_from_messages(gpi=gpi, vfr=vfr), 80.0)
        att = FakeMsg("ATTITUDE", yaw=math.radians(-30))
        self.assertAlmostEqual(drone_cam.kurs_from_messages(gpi=gpi, attitude=att), 330.0, places=5)

    def test_none_when_empty(self):
        self.assertIsNone(drone_cam.kurs_from_messages())


class TestNavState(unittest.TestCase):
    def test_snapshot_from_fake_messages(self):
        clock = {"t": 100.0}

        def now():
            return clock["t"]

        nav = drone_cam.NavState(now=now)
        gps = FakeMsg(
            "GPS_RAW_INT",
            lat=int(64.774781 * 1e7),
            lon=int(20.776114 * 1e7),
            alt=118000,
            fix_type=3,
            satellites_visible=12,
            eph=80,
        )
        att = FakeMsg("ATTITUDE", roll=0.1, pitch=-0.05, yaw=math.radians(45))
        gpi = FakeMsg("GLOBAL_POSITION_INT", hdg=4500, lat=0, lon=0, alt=0)
        self.assertEqual(nav.update(gps), "GPS_RAW_INT")
        nav.update(att)
        nav.update(gpi)
        snap = nav.snapshot()
        self.assertTrue(snap["good"])
        self.assertAlmostEqual(snap["lat"], 64.774781, places=6)
        self.assertAlmostEqual(snap["lon"], 20.776114, places=6)
        self.assertAlmostEqual(snap["alt_m"], 118.0)
        self.assertEqual(snap["fix"], 3)
        self.assertEqual(snap["sats"], 12)
        self.assertEqual(snap["kurs_deg"], 45.0)
        self.assertAlmostEqual(snap["yaw_deg"], 45.0, places=4)

    def test_stale_attitude_is_dropped(self):
        clock = {"t": 0.0}

        def now():
            return clock["t"]

        nav = drone_cam.NavState(now=now)
        nav.update(FakeMsg("ATTITUDE", roll=0, pitch=0, yaw=math.radians(90)))
        clock["t"] = 4.0  # äldre än NAV_MAX_AGE_S
        nav.update(
            FakeMsg(
                "GPS_RAW_INT",
                lat=int(64.77 * 1e7),
                lon=int(20.77 * 1e7),
                alt=100000,
                fix_type=3,
                satellites_visible=10,
                eph=50,
            )
        )
        snap = nav.snapshot()
        self.assertIsNone(snap["kurs_deg"])
        self.assertTrue(snap["good"])

    def test_bad_gps_is_not_good(self):
        nav = drone_cam.NavState()
        nav.update(
            FakeMsg(
                "GPS_RAW_INT",
                lat=0,
                lon=0,
                alt=0,
                fix_type=1,
                satellites_visible=2,
                eph=9999,
            )
        )
        snap = nav.snapshot()
        self.assertFalse(snap["good"])


class TestParseGps(unittest.TestCase):
    def test_good_fix(self):
        msg = FakeMsg(
            "GPS_RAW_INT",
            lat=647747810,
            lon=207761144,
            alt=121500,
            fix_type=3,
            satellites_visible=11,
            eph=70,
        )
        parsed = drone_cam.parse_gps_raw(msg)
        self.assertTrue(parsed["good"])
        self.assertEqual(parsed["fix"], 3)
        self.assertAlmostEqual(parsed["alt_m"], 121.5)


if __name__ == "__main__":
    unittest.main()
