#!/usr/bin/env python3
"""Konvertera TTPLA (LabelMe-JSON + JPEG) till YOLO-detektionsformat.

Officiell källa: https://github.com/R3ab/ttpla_dataset
Bilderna ligger i en Google Drive-fil (id 1Yz59yXCiPKS0_X4K3x9mW22NLnxjvrr0),
uppdaterad mars 2021. Varje bild har en JSON med fältet shapes (polygoner).
Klasser: cable, tower_lattice, tower_wooden, tower_tucohy. Etiketten void hoppas över.

Nedladdning är ofta manuell eftersom Drive kan kräva bekräftelse. Se docs/PIPELINE.md.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Klassordning är låst. Ändra inte index om en träning redan är gjord.
KLASSER = ["cable", "tower_lattice", "tower_wooden", "tower_tucohy"]
HOPPA = {"void"}


def polygon_to_yolo(points: list, width: int, height: int) -> tuple[float, float, float, float] | None:
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    if not xs or not ys or width <= 0 or height <= 0:
        return None
    x1, x2 = min(xs), max(xs)
    y1, y2 = min(ys), max(ys)
    bw = x2 - x1
    bh = y2 - y1
    if bw <= 0 or bh <= 0:
        return None
    xc = (x1 + x2) / 2.0 / width
    yc = (y1 + y2) / 2.0 / height
    return (
        max(0.0, min(1.0, xc)),
        max(0.0, min(1.0, yc)),
        max(0.0, min(1.0, bw / width)),
        max(0.0, min(1.0, bh / height)),
    )


def load_split_names(splits_dir: Path, which: str) -> set[str]:
    path = splits_dir / f"{which}.txt"
    if not path.is_file():
        # officiella namn: train.txt, val.txt / validate.txt, test.txt
        alt = splits_dir / ("validate.txt" if which == "val" else f"{which}.txt")
        path = alt if alt.is_file() else path
    if not path.is_file():
        return set()
    names = set()
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        stem = Path(line).stem
        names.add(stem)
    return names


def find_pairs(src: Path) -> list[tuple[Path, Path]]:
    pairs = []
    for json_path in sorted(src.rglob("*.json")):
        jpg = json_path.with_suffix(".jpg")
        if not jpg.is_file():
            jpg = json_path.with_suffix(".JPG")
        if jpg.is_file():
            pairs.append((jpg, json_path))
    return pairs


def convert(src: Path, dst: Path, splits_dir: Path | None) -> int:
    pairs = find_pairs(src)
    if not pairs:
        print(f"Inga jpg+json-par i {src}", file=sys.stderr)
        return 2
    splits = {}
    if splits_dir:
        for name in ("train", "val", "test"):
            splits[name] = load_split_names(splits_dir, name)
    if not any(splits.values()):
        splits = {"train": set(), "val": set(), "test": set()}
        print("Ingen split-fil hittades. Alla bilder läggs i train.", flush=True)

    counts = {k: 0 for k in ("train", "val", "test")}
    skipped_void = 0
    unknown = set()
    for img_path, json_path in pairs:
        data = json.loads(json_path.read_text(encoding="utf-8"))
        width = int(data.get("imageWidth") or 0)
        height = int(data.get("imageHeight") or 0)
        if not width or not height:
            # Läs storlek från filen om JSON saknar den.
            try:
                from PIL import Image

                with Image.open(img_path) as im:
                    width, height = im.size
            except Exception:
                print(f"Hoppar {json_path.name}: okänd bildstorlek", flush=True)
                continue
        lines = []
        for shape in data.get("shapes") or []:
            label = str(shape.get("label", "")).strip()
            if label in HOPPA:
                skipped_void += 1
                continue
            if label not in KLASSER:
                unknown.add(label)
                continue
            box = polygon_to_yolo(shape.get("points") or [], width, height)
            if box is None:
                continue
            cid = KLASSER.index(label)
            xc, yc, bw, bh = box
            lines.append(f"{cid} {xc:.6f} {yc:.6f} {bw:.6f} {bh:.6f}")
        stem = img_path.stem
        split = "train"
        if stem in splits.get("val", set()) or f"{stem}" in splits.get("val", set()):
            split = "val"
        elif stem in splits.get("test", set()):
            split = "test"
        elif stem in splits.get("train", set()):
            split = "train"
        elif any(splits.values()):
            # Finns split-filer men den här bilden saknas i dem.
            split = "train"
        img_dest = dst / "images" / split / img_path.name
        lbl_dest = dst / "labels" / split / f"{stem}.txt"
        img_dest.parent.mkdir(parents=True, exist_ok=True)
        lbl_dest.parent.mkdir(parents=True, exist_ok=True)
        if not img_dest.exists():
            img_dest.write_bytes(img_path.read_bytes())
        lbl_dest.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        counts[split] += 1

    yaml_path = dst / "ttpla.yaml"
    yaml_path.write_text(
        "path: {path}\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n".format(
            path=str(dst.resolve())
        )
        + "".join(f"  {i}: {n}\n" for i, n in enumerate(KLASSER)),
        encoding="utf-8",
    )
    print(
        f"Konverterade {sum(counts.values())} bilder till {dst} "
        f"(train={counts['train']}, val={counts['val']}, test={counts['test']}). "
        f"Hoppade över {skipped_void} void-polygoner.",
        flush=True,
    )
    if unknown:
        print(f"Okända etiketter som hoppades över: {sorted(unknown)}", flush=True)
    print(f"YOLO-yaml: {yaml_path}", flush=True)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Konvertera TTPLA LabelMe till YOLO.")
    ap.add_argument("--src", type=Path, required=True, help="Mapp med jpg+json (rå TTPLA)")
    ap.add_argument("--dst", type=Path, required=True, help="Utmapp i YOLO-layout")
    ap.add_argument(
        "--splits",
        type=Path,
        help="Mapp med train.txt, val.txt/validate.txt och test.txt (från ttpla_dataset)",
    )
    args = ap.parse_args()
    return convert(args.src, args.dst, args.splits)


if __name__ == "__main__":
    raise SystemExit(main())
