"""Sökvägar för pipeline: repo i git, tunga filer utanför git."""
from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = Path(os.environ.get("SO1V6_DATA", "/home/box/so1v6-data")).expanduser()

# Standardvärden på Pi:n (drone_cam.py: OUT_DIR = Path.home() / "bilder")
PI_HOST_DEFAULT = "jakobpi-ts"
PI_BILDER = "bilder"
PI_LOGGAR = "logs"
PI_DRONE_CAM_LOG = "logs/drone_cam.log"

PUBLICERA_FILER = (
    "manifest.json",
    "flight.json",
    "images.csv",
    "images.geojson",
    "karta.html",
    "karta.png",
    "detections.json",
    "rapport.html",
    "rapport.pdf",
    "README.md",
)


def flight_data_dir(flight_id: str) -> Path:
    return DATA_ROOT / "flygningar" / flight_id


def flight_repo_dir(flight_id: str) -> Path:
    return REPO_ROOT / "flygningar" / flight_id


def dataset_dir() -> Path:
    return DATA_ROOT / "dataset"


def modeller_data_dir() -> Path:
    return DATA_ROOT / "modeller"


def modeller_repo_dir() -> Path:
    return REPO_ROOT / "modeller"
