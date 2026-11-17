#!/usr/bin/env python3
"""Kör en lokal röktest av steg 2 (lokal källa), 3, 7 och konvertering.

Startar ingen Colab-session och rör inte Pi:n.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.paths import DATA_ROOT, flight_data_dir, flight_repo_dir

PY = sys.executable
FLIGHT = "exempel_syntetisk_2026-11-17"
FAKE_PI = DATA_ROOT / "testdata" / "fejk-pi-hem"


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, cwd=str(ROOT))


def main() -> int:
    errors = []

    run([PY, "pipeline/skapa_testdata.py", "--flight-id", FLIGHT, "--som-pi-hem", str(FAKE_PI)])
    # Rensa dest så att skapade arbetsfiler inte blandas med hämtningen.
    shutil.rmtree(flight_data_dir(FLIGHT) / "bilder", ignore_errors=True)
    run(
        [
            PY,
            "pipeline/hamta.py",
            FLIGHT,
            "--kalla-dir",
            str(FAKE_PI),
            "--pi-mapp",
            "2026-11-17_120000",
        ]
    )
    data = flight_data_dir(FLIGHT)
    photos = list((data / "bilder").glob("insp_*.jpg"))
    if len(photos) != 6:
        errors.append(f"förväntade 6 bilder, fick {len(photos)}")
    sides = list((data / "bilder").glob("insp_*.json"))
    if len(sides) != 5:
        errors.append(f"förväntade 5 sidecar-json, fick {len(sides)}")
    leftover = data / "bilder" / "insp_20261116_100000_9999.jpg"
    if leftover.exists():
        errors.append("gammal platt fil följde med flygmappen, den ska lämnas kvar på Pi-källan")
    if not (data / "flight.json").is_file() and not (data / "bilder" / "flight.json").is_file():
        errors.append("flight.json saknas efter hämtning")

    run([PY, "pipeline/efterbehandla.py", FLIGHT, "--publicera"])
    import csv

    with (data / "images.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 6:
        errors.append(f"images.csv har {len(rows)} rader, förväntat 6")
    by = {r["filnamn"]: r for r in rows}

    # Bild utan EXIF och sidecar ska ha geotagg från loggen.
    logg = by.get("insp_20261117_120028_0004.jpg")
    if not logg or logg.get("geotag_kalla") != "drone_cam.log":
        errors.append(f"bild 0004 skulle geotaggas från loggen, fick {logg}")
    elif not logg.get("lat"):
        errors.append("bild 0004 saknar lat efter logg-geotagg")

    # Sidecar går före EXIF och ska ge kurs.
    first = by.get("insp_20261117_120000_0000.jpg")
    if not first or first.get("geotag_kalla") != "sidecar":
        errors.append(f"bild 0000 skulle ha sidecar, fick {first}")
    elif not first.get("kurs_deg"):
        errors.append("bild 0000 saknar kurs från sidecar")
    if first and first.get("flight_mode") != "LOITER":
        errors.append(f"bild 0000 skulle ha flygläge LOITER, fick {first}")

    # Ingen EXIF, men sidecar.
    only_sc = by.get("insp_20261117_120036_0005.jpg")
    if not only_sc or only_sc.get("geotag_kalla") != "sidecar":
        errors.append(f"bild 0005 skulle geotaggas från sidecar, fick {only_sc}")

    suddig = [r for r in rows if r.get("suddig") == "ja"]
    if len(suddig) < 1:
        errors.append("ingen bild markerades som suddig")
    dups = [r for r in rows if str(r.get("dubblett", "")).startswith("ja")]
    if len(dups) < 1:
        errors.append("ingen dubblett hittades")

    for name in ("images.csv", "images.geojson", "karta.html", "karta.png"):
        if not (data / name).is_file():
            errors.append(f"saknar {name}")

    # Syntetisk detektion så att rapporten visar fyndkolumnen.
    det = {
        "modell": "ingen (syntetisk stub)",
        "version": "testdata",
        "syntetisk": True,
        "conf": 0.25,
        "bilder": [
            {
                "fil": "insp_20261117_120000_0000.jpg",
                "detektioner": [
                    {"klass": "tower_lattice", "conf": 0.88, "xyxy": [40, 40, 120, 440]},
                    {"klass": "cable", "conf": 0.71, "xyxy": [120, 60, 600, 90]},
                ],
            }
        ],
    }
    det_path = data / "detektion" / "detections.json"
    det_path.parent.mkdir(parents=True, exist_ok=True)
    det_path.write_text(json.dumps(det, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    run([PY, "pipeline/rapport.py", FLIGHT, "--publicera"])
    if not (data / "rapport.html").is_file() or not (data / "rapport.pdf").is_file():
        errors.append("rapport.html eller rapport.pdf saknas")

    repo_dir = flight_repo_dir(FLIGHT)
    for name in ("manifest.json", "flight.json", "images.csv", "karta.png", "rapport.pdf", "detections.json"):
        if not (repo_dir / name).is_file():
            errors.append(f"publicera missade {name}")

    from pipeline.hamta import choose_flight_dirs
    src_bilder = FAKE_PI / "bilder"
    chosen = choose_flight_dirs(src_bilder, pi_mapp=None, since=None, until=None, alla_flygningar=False, flat_only=False)
    if not chosen or chosen[0].name != "2026-11-17_120000":
        errors.append(f"senaste flygmapp skulle väljas, fick {chosen}")
    if choose_flight_dirs(src_bilder, pi_mapp=None, since=None, until=None, alla_flygningar=False, flat_only=True):
        errors.append("--flat-only skulle hoppa över flygmappar")

    # Konvertering LabelMe -> YOLO på en minisynth.
    mini = DATA_ROOT / "testdata" / "ttpla-mini"
    (mini / "raw").mkdir(parents=True, exist_ok=True)
    from PIL import Image, ImageDraw

    im = Image.new("RGB", (200, 100), (30, 80, 30))
    ImageDraw.Draw(im).rectangle((20, 10, 60, 90), fill=(200, 200, 200))
    im.save(mini / "raw" / "1_00001.jpg", "JPEG")
    (mini / "raw" / "1_00001.json").write_text(
        json.dumps(
            {
                "imagePath": "1_00001.jpg",
                "imageWidth": 200,
                "imageHeight": 100,
                "shapes": [
                    {"label": "tower_lattice", "points": [[20, 10], [60, 10], [60, 90], [20, 90]]},
                    {"label": "cable", "points": [[60, 20], [180, 25], [180, 30], [60, 25]]},
                    {"label": "void", "points": [[0, 0], [10, 0], [10, 10], [0, 10]]},
                ],
            }
        ),
        encoding="utf-8",
    )
    (mini / "splits").mkdir(exist_ok=True)
    (mini / "splits" / "train.txt").write_text("1_00001.json\n", encoding="utf-8")
    (mini / "splits" / "val.txt").write_text("", encoding="utf-8")
    (mini / "splits" / "test.txt").write_text("", encoding="utf-8")
    run(
        [
            PY,
            "colab/convert_ttpla.py",
            "--src",
            str(mini / "raw"),
            "--dst",
            str(mini / "yolo"),
            "--splits",
            str(mini / "splits"),
        ]
    )
    label = mini / "yolo" / "labels" / "train" / "1_00001.txt"
    if not label.is_file():
        errors.append("YOLO-etikett skrevs inte")
    else:
        lines = [ln for ln in label.read_text().splitlines() if ln.strip()]
        classes = {int(ln.split()[0]) for ln in lines}
        if 0 not in classes or 1 not in classes:
            errors.append(f"förväntade klass 0 och 1, fick {classes}")
        if any(int(ln.split()[0]) not in (0, 1, 2, 3) for ln in lines):
            errors.append("void skulle hoppas över")

    # detect.py utan ultralytics ska ge tydligt fel, inte krascha otydligt.
    rc = subprocess.run(
        [PY, "colab/detect.py", "--help"],
        cwd=str(ROOT),
        check=False,
        capture_output=True,
        text=True,
    )
    if rc.returncode != 0:
        errors.append("colab/detect.py --help misslyckades")

    rc = subprocess.run(
        ["colab", "--help"],
        check=False,
        capture_output=True,
        text=True,
    )
    if rc.returncode != 0 or "run" not in rc.stdout:
        errors.append("colab --help saknas eller saknar kommandot run")

    if errors:
        print("TEST MISSLYCKADES:")
        for e in errors:
            print(" -", e)
        return 1
    print("Lokal röktest OK: hamta (lokal källa + sidecar), efterbehandla, rapport, konvertering, CLI-hjälp.")
    print(f"Resultat i {data} och {repo_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
