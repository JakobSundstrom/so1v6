#!/usr/bin/env python3
"""Kopiera manifest och resultat (inte bilder eller vikter) till git-mappen."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

if __name__ == "__main__" and __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.paths import PUBLICERA_FILER, flight_data_dir, flight_repo_dir


def _kandidater(data_dir: Path, name: str) -> list[Path]:
    return [
        data_dir / name,
        data_dir / "efterbehandling" / name,
        data_dir / "detektion" / name,
        data_dir / "rapport" / name,
    ]


def publicera_flygning(flight_id: str, data_dir: Path | None = None) -> Path:
    data_dir = data_dir or flight_data_dir(flight_id)
    dest = flight_repo_dir(flight_id)
    dest.mkdir(parents=True, exist_ok=True)
    kopierade = []
    for name in PUBLICERA_FILER:
        src = next((p for p in _kandidater(data_dir, name) if p.is_file()), None)
        if src is None:
            continue
        shutil.copy2(src, dest / name)
        kopierade.append(name)
    readme = dest / "README.md"
    if not readme.exists():
        manifest = {}
        man_path = dest / "manifest.json"
        if man_path.is_file():
            manifest = json.loads(man_path.read_text(encoding="utf-8"))
        antal = manifest.get("antal_bilder", "?")
        readme.write_text(
            f"# {flight_id}\n\n"
            f"Resultat från efterbehandlingen. Själva bilderna ligger i "
            f"`$SO1V6_DATA/flygningar/{flight_id}/` (standard "
            f"/home/box/so1v6-data/flygningar/) och checkas inte in.\n\n"
            f"- Bilder hämtade: {antal}\n"
            f"- Källa: {manifest.get('kalla', '')}\n",
            encoding="utf-8",
        )
        kopierade.append("README.md")
    print(f"Publicerade {', '.join(kopierade) or 'inget'} till {dest}", flush=True)
    return dest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("flight_id")
    args = ap.parse_args()
    publicera_flygning(args.flight_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
