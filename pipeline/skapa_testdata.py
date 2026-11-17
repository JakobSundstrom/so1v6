#!/usr/bin/env python3
"""Skapa en liten syntetisk flygning för att testa efterbehandling och rapport.

Bilderna följer drone_cam.py: insp_YYYYMMDD_HHMMSS_NNNN.jpg, GPS-EXIF,
sidecar-JSON och en drone_cam.log. En bild saknar EXIF och sidecar och
geotaggas från loggen. En saknar EXIF men har sidecar. En är suddig, en är
en dubblett. Inga riktiga flygbilder.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "pi") not in sys.path:
    sys.path.insert(0, str(ROOT / "pi"))

from pipeline.exifgps import write_gps_jpeg
from pipeline.paths import DATA_ROOT, flight_data_dir
import drone_cam

# Ungefär vid 150 kV-ledningen norr om Medle, samma område som rutt 10.
LAT0 = 64.77478106
LON0 = 20.77611445
ALT = 118.0
# 20 m österut per steg (cos(64.77°) ≈ 0.427).
STEP_LON = 20.0 / (111320.0 * math.cos(math.radians(LAT0)))

FLIGHT_ID = "exempel_syntetisk_2026-11-17"


def draw_scene(seed: int, label: str, size=(640, 480)) -> Image.Image:
    img = Image.new("RGB", size, (40 + seed * 8, 90, 50 + seed * 5))
    d = ImageDraw.Draw(img)
    # Skarp "ledning" och "stolpe" så att Laplacian-variansen blir hög.
    d.rectangle((40, 40, 120, 440), fill=(180, 180, 190), outline=(20, 20, 20), width=3)
    for y in range(60, 440, 40):
        d.line((120, y, 600, y - 20 + seed * 3), fill=(230, 230, 230), width=3)
    d.rectangle((500, 80 + seed * 10, 600, 400), fill=(90, 70, 50), outline=(10, 10, 10), width=2)
    d.text((20, 10), label, fill=(255, 255, 255))
    return img


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--flight-id", default=FLIGHT_ID)
    ap.add_argument("--som-pi-hem", type=Path, help="Skriv även en fejkad Pi-hemkatalog för att testa hamta.py")
    args = ap.parse_args()

    data_dir = flight_data_dir(args.flight_id)
    flyg = "2026-11-17_120000"
    bilder = data_dir / "bilder" / flyg
    loggar = data_dir / "loggar"
    bilder.mkdir(parents=True, exist_ok=True)
    loggar.mkdir(parents=True, exist_ok=True)

    # UTC-tider som blir 13:00 Europe/Stockholm den 17 nov 2026 (UTC+1).
    specs = [
        # typ, suffix tid, index, steg, exif, blur, copy_of
        ("skarp", "120000", 0, 0, True, False),
        ("skarp", "120008", 1, 1, True, False),
        ("suddig", "120016", 2, 2, True, True),
        ("dublett", "120020", 3, 1, True, False),  # samma plats och nästan samma bild som index 1
        ("logg", "120028", 4, 3, False, False),  # ingen EXIF, ingen sidecar, bara logg
        ("sidecar", "120036", 5, 4, False, False),  # ingen EXIF, bara sidecar
    ]

    log_lines = [
        "Ansluter MAVLink…",
        "Heartbeat OK system=1",
        "GPS OK fix=3 lat={:.6f} lon={:.6f}".format(LAT0, LON0),
    ]
    names = []
    for typ, hhmmss, idx, step, with_exif, blur in specs:
        name = f"insp_20261117_{hhmmss}_{idx:04d}.jpg"
        names.append(name)
        lat = LAT0
        lon = LON0 + step * STEP_LON
        label = f"{typ} {name}"
        src_seed = 1 if typ == "dublett" else idx
        img = draw_scene(src_seed, label)
        if typ == "dublett":
            # Nästan identisk med bild 1, liten textskillnad men samma former.
            img = draw_scene(1, f"skarp insp_20261117_120008_0001.jpg")
        if blur:
            img = img.filter(ImageFilter.GaussianBlur(radius=8))
        path = bilder / name
        if with_exif:
            write_gps_jpeg(path, lat, lon, ALT + step, img)
        else:
            img.save(path, "JPEG", quality=92)
        if typ != "logg":
            utc = datetime.strptime(f"20261117{hhmmss}", "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
            drone_cam.write_sidecar(
                path,
                drone_cam.build_sidecar(
                    fil=name,
                    utc=utc,
                    lat=lat,
                    lon=lon,
                    alt_m=ALT + step,
                    fix=3,
                    sats=12,
                    eph=80,
                    kurs_deg=30.0 + step * 5,
                    roll_deg=0.4,
                    pitch_deg=-1.2,
                    yaw_deg=30.0 + step * 5,
                    armed=True,
                    flight_mode="LOITER",
                    alt_rel_m=12.5,
                    groundspeed_m_s=4.2,
                ),
            )
        log_lines.append(
            f"POS fix=3 sats=12 lat={lat:.7f} lon={lon:.7f} alt={ALT + step:.1f}m eph=80"
        )
        log_lines.append(f"Bild {idx + 1}: {name} lat={lat} lon={lon}")

    log_path = loggar / "drone_cam.log"
    log_path.write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    flight_json = {
        "version": 1,
        "start": "2026-11-17T12:00:00+00:00",
        "end": "2026-11-17T12:01:00+00:00",
        "count": len(names),
        "mode": "LOITER",
        "open": False,
        "bench": False,
    }
    (bilder / "flight.json").write_text(
        __import__("json").dumps(flight_json, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    # En gammal platt fil som inte ska följa med när vi hämtar flygmappen.
    leftover = data_dir / "bilder" / "insp_20261116_100000_9999.jpg"
    leftover.write_bytes((bilder / names[0]).read_bytes())

    if args.som_pi_hem:
        import shutil
        home = args.som_pi_hem
        if home.exists():
            shutil.rmtree(home)
        (home / "bilder" / flyg).mkdir(parents=True, exist_ok=True)
        (home / "logs").mkdir(parents=True, exist_ok=True)
        for pth in list(bilder.glob("*.jpg")) + list(bilder.glob("*.json")):
            (home / "bilder" / flyg / pth.name).write_bytes(pth.read_bytes())
        shutil.copy2(leftover, home / "bilder" / leftover.name)
        (home / "logs" / "drone_cam.log").write_text(log_path.read_text(encoding="utf-8"), encoding="utf-8")
        print(f"Fejkad Pi-hemkatalog: {home}")

    print(f"Testdata i {data_dir} ({len(names)} bilder, data-rot {DATA_ROOT})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
