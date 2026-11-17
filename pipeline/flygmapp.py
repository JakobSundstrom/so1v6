"""Flygningsmappar på formen YYYY-MM-DD_HHMMSS (UTC) under ~/bilder."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

FLIGHT_DIR_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_(\d{6})(?:_\d+)?$")


def parse_flight_dir_utc(name: str) -> datetime | None:
    m = FLIGHT_DIR_RE.match(name)
    if not m:
        return None
    return datetime.strptime(m.group(1) + m.group(2), "%Y-%m-%d%H%M%S").replace(tzinfo=timezone.utc)


def is_flight_dir(path: Path) -> bool:
    return path.is_dir() and parse_flight_dir_utc(path.name) is not None


def list_flight_dirs(bilder: Path) -> list[Path]:
    if not bilder.is_dir():
        return []
    found = [p for p in bilder.iterdir() if is_flight_dir(p)]
    return sorted(found, key=lambda p: p.name)


def load_flight_json(*candidates: Path) -> dict | None:
    for path in candidates:
        if path is None:
            continue
        for cand in (path if path.name == "flight.json" else path / "flight.json", path):
            if cand.is_file() and cand.name == "flight.json":
                try:
                    data = json.loads(cand.read_text(encoding="utf-8"))
                except Exception:
                    return None
                return data if isinstance(data, dict) else None
    return None


def find_flight_json(data_dir: Path) -> dict | None:
    return load_flight_json(
        data_dir / "flight.json",
        data_dir / "bilder" / "flight.json",
    )


def iter_jpegs(bilder: Path) -> list[Path]:
    """JPEG i bilder/ och i ev. underkataloger YYYY-MM-DD_HHMMSS."""
    if not bilder.is_dir():
        return []
    out: list[Path] = []
    seen: set[Path] = set()

    def add(path: Path) -> None:
        if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg"}:
            key = path.resolve() if path.exists() else path
            if key not in seen:
                seen.add(key)
                out.append(path)

    for p in sorted(bilder.iterdir(), key=lambda x: x.name):
        if p.is_file():
            add(p)
        elif is_flight_dir(p):
            for q in sorted(p.iterdir(), key=lambda x: x.name):
                add(q)
    return out
