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
from pipeline.flygmapp import list_flight_dirs, parse_flight_dir_utc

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



def flight_in_window(path: Path, since, until) -> bool:
    ts = parse_flight_dir_utc(path.name)
    if ts is None:
        return False
    if since and ts < since:
        return False
    if until and ts > until:
        return False
    return True


def choose_flight_dirs(
    root: Path,
    *,
    pi_mapp: str | None,
    since,
    until,
    alla_flygningar: bool,
    flat_only: bool,
) -> list[Path]:
    if flat_only:
        return []
    dirs = list_flight_dirs(root)
    if pi_mapp:
        chosen = root / pi_mapp
        if not chosen.is_dir():
            raise SystemExit(f"Pi-mapp saknas: {chosen}")
        return [chosen]
    if since or until:
        dirs = [d for d in dirs if flight_in_window(d, since, until)]
    if not dirs:
        return []
    if alla_flygningar:
        return dirs
    latest = dirs[-1]
    if len(dirs) > 1:
        others = ", ".join(d.name for d in dirs[:-1])
        print(f"Valde senaste flygmappen {latest.name}. Andra: {others}. Använd --pi-mapp eller --alla-flygningar.", flush=True)
    return [latest]


def copy_flight_contents(src: Path, dest: Path, want, dry_run: bool) -> list[str]:
    dest.mkdir(parents=True, exist_ok=True)
    copied = []
    if (src / "flight.json").is_file():
        print(f"+ kopia {src / 'flight.json'} -> {dest / 'flight.json'}", flush=True)
        if not dry_run:
            import shutil
            shutil.copy2(src / "flight.json", dest / "flight.json")
    copied.extend(copy_local(src, dest, want, dry_run))
    return copied


def ssh_ls(host: str, remote_path: str) -> list[str]:
    import shlex
    cmd = [
        "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8",
        host, f"ls -1 {shlex.quote(remote_path)}",
    ]
    print("+", " ".join(cmd), flush=True)
    proc = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        raise SystemExit(f"Kunde inte lista {remote_path} på {host}: {err}")
    return [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]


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
        help="Hämta utan tidsfilter (senaste flygmappen, eller platta filer om mappar saknas)",
    )
    ap.add_argument("--pi-mapp", help="Hämta en namngiven underkatalog i ~/bilder, t.ex. 2026-11-17_120000")
    ap.add_argument(
        "--alla-flygningar",
        action="store_true",
        help="Hämta varje matchande flygmapp till en egen dest (namnet blir flight_id)",
    )
    ap.add_argument(
        "--flat-only",
        action="store_true",
        help="Hoppa över flygmappar och hämta bara platta insp_*-filer i ~/bilder (äldre layout)",
    )
    args = ap.parse_args()

    since = parse_when(args.since)
    until = parse_when(args.until)
    if (
        since is None
        and until is None
        and not args.alla_bilder
        and not args.pi_mapp
        and not args.alla_flygningar
        and args.kalla_dir is None
    ):
        print(
            "Ange --since/--until, --pi-mapp, --alla-bilder eller --alla-flygningar så att inte hela arkivet hämtas av misstag.",
            file=sys.stderr,
        )
        return 2


    def want(name: str) -> bool:
        if not INSP_RE.match(name):
            return False
        if args.alla_bilder or args.pi_mapp or (since is None and until is None):
            return True
        return in_window(name, since, until)

    def copy_logs_from(kalla: Path | None, dest: Path, logs_acc: list) -> None:
        if kalla is None:
            return
        src_logs = kalla / "logs" if (kalla / "logs").is_dir() else kalla / "loggar"
        if not src_logs.is_dir():
            return
        for pth in sorted(src_logs.iterdir()):
            if not pth.is_file():
                continue
            if pth.name == "drone_cam.log" or pth.name.startswith("batteri_") or pth.suffix.lower() in {".bin", ".tlog", ".log", ".csv"}:
                print(f"+ kopia {pth} -> {dest / pth.name}", flush=True)
                if not args.dry_run:
                    shutil.copy2(pth, dest / pth.name)
                if pth.name not in logs_acc:
                    logs_acc.append(pth.name)

    def pull_remote_logs(dest: Path, logs_acc: list) -> None:
        remote_log = f"{args.host}:{PI_DRONE_CAM_LOG}"
        rc = run(
            ["rsync", "-av", "--partial"]
            + (["--dry-run"] if args.dry_run else [])
            + [remote_log, str(dest) + "/"],
            dry_run=False,
        )
        if rc == 0 and not args.dry_run and (dest / "drone_cam.log").exists():
            if "drone_cam.log" not in logs_acc:
                logs_acc.append("drone_cam.log")
        elif rc != 0:
            print("Varning: kunde inte hämta drone_cam.log (fortsätter).", flush=True)
        remote_logs = f"{args.host}:{PI_LOGGAR}/"
        extra_logs = [
            "--include=batteri_*.csv",
            "--include=*.BIN",
            "--include=*.bin",
            "--include=*.tlog",
            "--exclude=*",
        ]
        rc = rsync_pull(remote_logs, dest, args.dry_run, extra=extra_logs)
        if rc != 0:
            print("Varning: extra loggar från Pi:n kunde inte hämtas.", flush=True)
        if not args.dry_run:
            for pth in sorted(dest.iterdir()):
                if pth.is_file() and pth.name not in logs_acc:
                    logs_acc.append(pth.name)

    def hamta_one(flight_id: str, folder: Path | None, include_flat, src_bilder: Path | None, kalla, kalla_beskr: str) -> int:
        data_dir = flight_data_dir(flight_id)
        bilder_dest = data_dir / "bilder"
        loggar_dest = data_dir / "loggar"
        bilder_dest.mkdir(parents=True, exist_ok=True)
        loggar_dest.mkdir(parents=True, exist_ok=True)
        copied_photos: list[str] = []
        logs_found: list[str] = []
        pi_mapp = folder.name if folder is not None else None
        typ = "flygmapp" if folder is not None else "platta"

        if folder is not None:
            if kalla is not None:
                copied_all = copy_flight_contents(folder, bilder_dest, want, args.dry_run)
            else:
                rc = rsync_pull(f"{args.host}:{PI_BILDER}/{folder.name}/", bilder_dest, args.dry_run)
                if rc != 0:
                    print(f"rsync flygmapp misslyckades med kod {rc}", file=sys.stderr)
                    return rc
                copied_all = [p.name for p in bilder_dest.iterdir() if p.is_file() and want(p.name)] if not args.dry_run else []
            copied_photos = [n for n in copied_all if n.lower().endswith((".jpg", ".jpeg"))]
            # Spegla flight.json i flygningsroten.
            src_fj = bilder_dest / "flight.json"
            if src_fj.is_file() and not args.dry_run:
                shutil.copy2(src_fj, data_dir / "flight.json")
        if include_flat and src_bilder is not None:
            if kalla is not None:
                copied_all = copy_local(src_bilder, bilder_dest, want, args.dry_run)
            else:
                extra = ["--include=insp_*.jpg", "--include=insp_*.JPG", "--include=insp_*.json", "--exclude=*"]
                rc = rsync_pull(f"{args.host}:{PI_BILDER}/", bilder_dest, args.dry_run, extra=extra)
                if rc != 0:
                    print(f"rsync bilder misslyckades med kod {rc}", file=sys.stderr)
                    return rc
                copied_all = []
                if not args.dry_run:
                    keep = []
                    for pth in sorted(bilder_dest.glob("insp_*.jpg")) + sorted(bilder_dest.glob("insp_*.JPG")):
                        if want(pth.name):
                            keep.append(pth.name)
                        else:
                            pth.unlink()
                            side = pth.with_suffix(".json")
                            if side.exists():
                                side.unlink()
                    for side in list(bilder_dest.glob("insp_*.json")):
                        if side.stem + ".jpg" not in keep:
                            side.unlink()
                    copied_all = keep
            copied_photos.extend(n for n in copied_all if n.lower().endswith((".jpg", ".jpeg")))

        if kalla is not None:
            copy_logs_from(kalla, loggar_dest, logs_found)
        else:
            pull_remote_logs(loggar_dest, logs_found)

        photos_sorted = sorted(set(copied_photos))
        manifest = {
            "flight_id": flight_id,
            "skapad": now_iso(),
            "tidszon": "Europe/Stockholm",
            "kalla": kalla_beskr,
            "host": None if kalla is not None else args.host,
            "bilder_pi": f"~/{PI_BILDER}/{pi_mapp}" if pi_mapp else f"~/{PI_BILDER}",
            "pi_mapp": pi_mapp,
            "layout": typ,
            "data_dir": str(data_dir),
            "antal_bilder": len(photos_sorted),
            "forsta_bild": photos_sorted[0] if photos_sorted else None,
            "sista_bild": photos_sorted[-1] if photos_sorted else None,
            "loggar": sorted(logs_found),
            "filter": {
                "since": since.isoformat() if since else None,
                "until": until.isoformat() if until else None,
                "alla_bilder": bool(args.alla_bilder),
                "pi_mapp": args.pi_mapp,
                "alla_flygningar": bool(args.alla_flygningar),
                "flat_only": bool(args.flat_only),
            },
            "status": "hamtad",
            "anteckning": "Bilder och råloggar ligger utanför git under SO1V6_DATA.",
        }
        write_json(data_dir / "manifest.json", manifest, args.dry_run)
        write_json(flight_repo_dir(flight_id) / "manifest.json", manifest, args.dry_run)
        print(f"Hämtade {len(photos_sorted)} bilder till {data_dir} (layout={typ})", flush=True)
        return 0

    if args.kalla_dir is not None:
        kalla = args.kalla_dir.expanduser().resolve()
        src_bilder = kalla / PI_BILDER if (kalla / PI_BILDER).is_dir() else kalla
        kalla_beskr = f"lokal:{kalla}"
        folders = choose_flight_dirs(
            src_bilder,
            pi_mapp=args.pi_mapp,
            since=since,
            until=until,
            alla_flygningar=args.alla_flygningar,
            flat_only=args.flat_only,
        )
        if folders:
            jobs = [(d.name if args.alla_flygningar else args.flight_id, d, False) for d in folders]
            # om inte --alla-flygningar är jobs en rad med user flight_id
            if not args.alla_flygningar and len(folders) == 1:
                jobs = [(args.flight_id, folders[0], False)]
        else:
            print("Inga flygmappar hittades, faller tillbaka på platta filer i bilder/.", flush=True)
            jobs = [(args.flight_id, None, True)]
            if args.pi_mapp:
                return 2
        rc = 0
        for fid, folder, flat in jobs:
            r = hamta_one(fid, folder, flat, src_bilder, kalla, kalla_beskr)
            if r:
                rc = r
        return rc

    # Fjärr: lista endast (läsning) och rsync-pull. Inget skrivs på Pi:n.
    names = ssh_ls(args.host, PI_BILDER)
    remote_root = Path("/tmp") / "_so1v6_remote_names"  # bara för att återanvända choose? bättre filtrera här
    # Filtrera namn som ser ut som flygmappar.
    from pipeline.flygmapp import parse_flight_dir_utc as _pdir
    folder_names = [n.rstrip("/") for n in names if _pdir(n.rstrip("/"))]
    # Bygg tillfälliga Path-objekt utan att de behöver finnas: choose_flight_dirs kräver is_dir.
    # Välj därför här.
    if args.flat_only:
        chosen_names: list[str] = []
    elif args.pi_mapp:
        if args.pi_mapp not in folder_names:
            print(f"Pi-mapp saknas på {args.host}: {args.pi_mapp}", file=sys.stderr)
            return 2
        chosen_names = [args.pi_mapp]
    else:
        paths = []
        for n in folder_names:
            ts = _pdir(n)
            if since or until:
                if since and ts < since:
                    continue
                if until and ts > until:
                    continue
            paths.append(n)
        folder_names_f = sorted(paths)
        if args.alla_flygningar:
            chosen_names = folder_names_f
        elif folder_names_f:
            chosen_names = [folder_names_f[-1]]
            if len(folder_names_f) > 1:
                print(
                    f"Valde senaste flygmappen {chosen_names[0]}. Andra: {', '.join(folder_names_f[:-1])}. "
                    "Använd --pi-mapp eller --alla-flygningar.",
                    flush=True,
                )
        else:
            chosen_names = []

    kalla_beskr = f"pi:{args.host}"
    if chosen_names:
        jobs = []
        for n in chosen_names:
            fid = n if args.alla_flygningar else args.flight_id
            # Path används bara för .name i hamta_one när kalla is None; rsync använder folder.name
            jobs.append((fid, Path(n), False))
        if not args.alla_flygningar:
            jobs = [(args.flight_id, Path(chosen_names[0]), False)]
        rc = 0
        for fid, folder, flat in jobs:
            r = hamta_one(fid, folder, False, None, None, kalla_beskr)
            if r:
                rc = r
        return rc

    print("Inga flygmappar hittades på Pi:n, faller tillbaka på platta filer.", flush=True)
    return hamta_one(args.flight_id, None, True, Path("."), None, kalla_beskr)



if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
