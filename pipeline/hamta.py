#!/usr/bin/env python3
"""Hämta bilder och loggar från Pi:n (endast läsning) till data-katalogen.

Källan på Pi:n är ~/bilder och ~/logs enligt pi/drone_cam.py och
drone-cam.service. Skriptet skriver aldrig till Pi:n: ingen rsync-push,
ingen --delete mot källan, inga fjärrkommandon som ändrar filer.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

# Tillåt att skriptet körs både som modul och som fil.
if __name__ == "__main__" and __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.paths import (
    PI_BILDER,
    PI_DRONE_CAM_LOG,
    PI_HOST_DEFAULT,
    PI_LOGGAR,
    flight_data_dir,
    flight_repo_dir,
)

TZ = ZoneInfo("Europe/Stockholm")
INSP_RE = re.compile(r"^insp_(\d{8})_(\d{6})_(\d{4})\.(jpe?g|json)$", re.IGNORECASE)


def parse_insp_utc(name: str) -> datetime | None:
    m = INSP_RE.match(name)
    if not m:
        return None
    return datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)


def parse_when(text: str | None) -> datetime | None:
    if not text:
        return None
    text = text.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(text, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=TZ)
            return dt
        except ValueError:
            continue
    raise SystemExit(f"Kunde inte tolka tid: {text}")


def in_window(name: str, since: datetime | None, until: datetime | None) -> bool:
    ts = parse_insp_utc(name)
    if ts is None:
        return False
    if since and ts < since:
        return False
    if until and ts > until:
        return False
    return True


def now_iso() -> str:
    return datetime.now(TZ).isoformat(timespec="seconds")


def run(cmd: list[str], dry_run: bool) -> int:
    print("+", " ".join(cmd), flush=True)
    if dry_run:
        return 0
    return subprocess.run(cmd, check=False).returncode


def rsync_pull(src: str, dest: Path, dry_run: bool, extra: list[str] | None = None) -> int:
    dest.mkdir(parents=True, exist_ok=True)
    cmd = ["rsync", "-av", "--partial"]
    if dry_run:
        cmd.append("--dry-run")
    if extra:
        cmd.extend(extra)
    cmd.extend([src, str(dest) + "/"])
    # Kör alltid rsync. Vid --dry-run skickas rsyncs egen -n/dry-run, så att
    # kommandot bara läser och inte skriver.
    return run(cmd, dry_run=False)


def copy_local(src_dir: Path, dest: Path, pattern_func, dry_run: bool) -> list[str]:
    dest.mkdir(parents=True, exist_ok=True)
    copied = []
    if not src_dir.is_dir():
        print(f"Varning: saknas {src_dir}", flush=True)
        return copied
    for p in sorted(src_dir.iterdir()):
        if not p.is_file():
            continue
        if not pattern_func(p.name):
            continue
        target = dest / p.name
        print(f"+ kopia {p} -> {target}", flush=True)
        if not dry_run:
            shutil.copy2(p, target)
        copied.append(p.name)
    return copied


def write_json(path: Path, data: dict, dry_run: bool) -> None:
    if dry_run:
        print(f"(dry-run) skulle skriva {path}", flush=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Hämta en flygnings bilder och loggar från Pi:n (endast läsning)."
    )
    ap.add_argument("flight_id", help="t.ex. 2026-11-22_rutt-10")
    ap.add_argument("--host", default=PI_HOST_DEFAULT, help="SSH-värd, standard jakobpi-ts")
    ap.add_argument(
        "--kalla-dir",
        type=Path,
        help="Lokal källa som ersätter Pi:n (en hemkatalog med bilder/ och logs/). För tester och USB-kopia.",
    )
    ap.add_argument("--since", help="Hämta bilder från och med denna tid (Europe/Stockholm om zon saknas)")
    ap.add_argument("--until", help="Hämta bilder till och med denna tid")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument(
        "--alla-bilder",
        action="store_true",
        help="Hämta alla insp_*.jpg utan tidsfilter (använd bara om katalogen är liten)",
    )
    args = ap.parse_args()

    since = parse_when(args.since)
    until = parse_when(args.until)
    if since is None and until is None and not args.alla_bilder and args.kalla_dir is None:
        print(
            "Ange --since/--until eller --alla-bilder så att inte hela bildarkivet hämtas av misstag.",
            file=sys.stderr,
        )
        return 2

    data_dir = flight_data_dir(args.flight_id)
    bilder_dest = data_dir / "bilder"
    loggar_dest = data_dir / "loggar"
    bilder_dest.mkdir(parents=True, exist_ok=True)
    loggar_dest.mkdir(parents=True, exist_ok=True)

    copied_photos: list[str] = []
    logs_found: list[str] = []

    if args.kalla_dir is not None:
        kalla = args.kalla_dir.expanduser().resolve()
        src_bilder = kalla / PI_BILDER if (kalla / PI_BILDER).is_dir() else kalla
        def want(name: str) -> bool:
            if not INSP_RE.match(name):
                return False
            if args.alla_bilder or (since is None and until is None):
                return True
            return in_window(name, since, until)
        copied_all = copy_local(src_bilder, bilder_dest, want, args.dry_run)
        copied_photos = [n for n in copied_all if n.lower().endswith((".jpg", ".jpeg"))]
        src_logs = kalla / "logs" if (kalla / "logs").is_dir() else kalla / "loggar"
        if src_logs.is_dir():
            for p in sorted(src_logs.iterdir()):
                if not p.is_file():
                    continue
                if p.name == "drone_cam.log" or p.name.startswith("batteri_") or p.suffix.lower() in {".bin", ".tlog", ".log", ".csv"}:
                    print(f"+ kopia {p} -> {loggar_dest / p.name}", flush=True)
                    if not args.dry_run:
                        shutil.copy2(p, loggar_dest / p.name)
                    logs_found.append(p.name)
        kalla_beskr = f"lokal:{kalla}"
    else:
        # rsync från Pi. Filter: hämta insp_*.jpg och gallra efteråt efter tid,
        # eller bygg include-filer. Vi hämtar bara insp_*.jpg, aldrig radera på Pi.
        remote_bilder = f"{args.host}:{PI_BILDER}/"
        extra = ["--include=insp_*.jpg", "--include=insp_*.JPG", "--include=insp_*.json", "--exclude=*"]
        rc = rsync_pull(remote_bilder, bilder_dest, args.dry_run, extra=extra)
        if rc != 0:
            print(f"rsync bilder misslyckades med kod {rc}", file=sys.stderr)
            return rc
        if not args.dry_run:
            keep = []
            for p in sorted(bilder_dest.glob("insp_*.jpg")) + sorted(bilder_dest.glob("insp_*.JPG")):
                if args.alla_bilder or (since is None and until is None) or in_window(p.name, since, until):
                    keep.append(p.name)
                else:
                    p.unlink()
                    side = p.with_suffix(".json")
                    if side.exists():
                        side.unlink()
            # Ta bort sidecars som inte längre har en JPEG i tidsfönstret.
            for side in list(bilder_dest.glob("insp_*.json")):
                if side.with_suffix(".jpg").name not in keep and side.with_suffix(".JPG").name not in keep:
                    # insp_..._0001.json -> insp_..._0001.jpg, already handled if we unlinked
                    stem_jpg = side.stem + ".jpg"
                    if stem_jpg not in keep:
                        side.unlink()
            copied_photos = keep
        remote_log = f"{args.host}:{PI_DRONE_CAM_LOG}"
        rc = run(
            ["rsync", "-av", "--partial"]
            + (["--dry-run"] if args.dry_run else [])
            + [remote_log, str(loggar_dest) + "/"],
            dry_run=False,
        )
        if rc == 0 and not args.dry_run and (loggar_dest / "drone_cam.log").exists():
            logs_found.append("drone_cam.log")
        elif rc != 0:
            print("Varning: kunde inte hämta drone_cam.log (fortsätter).", flush=True)
        # Valfria batteriloggar och ev. FC-loggar om någon kopierat dem till Pi:n.
        remote_logs = f"{args.host}:{PI_LOGGAR}/"
        extra_logs = [
            "--include=batteri_*.csv",
            "--include=*.BIN",
            "--include=*.bin",
            "--include=*.tlog",
            "--exclude=*",
        ]
        rc = rsync_pull(remote_logs, loggar_dest, args.dry_run, extra=extra_logs)
        if rc != 0:
            print("Varning: extra loggar från Pi:n kunde inte hämtas.", flush=True)
        if not args.dry_run:
            for p in sorted(loggar_dest.iterdir()):
                if p.is_file() and p.name not in logs_found:
                    logs_found.append(p.name)
        kalla_beskr = f"pi:{args.host}"

    photos_sorted = sorted(copied_photos)
    manifest = {
        "flight_id": args.flight_id,
        "skapad": now_iso(),
        "tidszon": "Europe/Stockholm",
        "kalla": kalla_beskr,
        "host": None if args.kalla_dir else args.host,
        "bilder_pi": f"~/{PI_BILDER}",
        "data_dir": str(data_dir),
        "antal_bilder": len(photos_sorted),
        "forsta_bild": photos_sorted[0] if photos_sorted else None,
        "sista_bild": photos_sorted[-1] if photos_sorted else None,
        "loggar": sorted(logs_found),
        "filter": {
            "since": since.isoformat() if since else None,
            "until": until.isoformat() if until else None,
            "alla_bilder": bool(args.alla_bilder),
        },
        "status": "hamtad",
        "anteckning": "Bilder och råloggar ligger utanför git under SO1V6_DATA.",
    }
    write_json(data_dir / "manifest.json", manifest, args.dry_run)
    write_json(flight_repo_dir(args.flight_id) / "manifest.json", manifest, args.dry_run)
    print(f"Hämtade {len(photos_sorted)} bilder till {data_dir}", flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
