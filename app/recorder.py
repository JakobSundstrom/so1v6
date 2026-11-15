"""Spara varje SITL-simulering från ruttplaneraren och pusha till GitHub.

Kedja: Simulera -> spåra telemetri ca 1 Hz -> när flygningen tar slut (landad,
RTL, avbruten eller fel) skriv mappen simuleringar/<datum>_<namn>/ -> git add
+ commit + push i en bakgrundstråd. Ett fel i git får aldrig fälla appen.
"""
from __future__ import annotations

import csv
import json
import logging
import re
import subprocess
import threading
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from core.geo import distance_m
from core.mission import to_qgc_plan, validate_qgc_plan
from core.plan import Plan, Preflight, plan_for_api

log = logging.getLogger("so1v6.app.recorder")

TZ = ZoneInfo("Europe/Stockholm")
REPO = Path(__file__).resolve().parent.parent
SIM_DIR = REPO / "simuleringar"

TRACK_FIELDS = [
    "time",
    "lat",
    "lon",
    "alt_rel",
    "groundspeed",
    "heading",
    "mode",
    "armed",
    "battery_v",
    "current_a",
    "mah_used",
    "battery_pct",
]

UTFALL_SV = {
    "landed": "landad",
    "RTL": "RTL",
    "aborted": "avbruten",
    "error": "fel",
}

_GIT_LOCK = threading.Lock()


def now_tz() -> datetime:
    return datetime.now(TZ)


def format_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ)
    return dt.astimezone(TZ).isoformat(timespec="seconds")


def safe_slug(name: str) -> str:
    name = (name or "rutt").strip()
    name = re.sub(r"[^A-Za-z0-9ÅÄÖåäö_-]+", "_", name).strip("_")
    return (name or "rutt")[:60]


def run_folder_name(started: datetime, name: str) -> str:
    stamp = started.astimezone(TZ).strftime("%Y-%m-%d_%H%M")
    return f"{stamp}_{safe_slug(name)}"


def unique_run_dir(base: Path, started: datetime, name: str) -> Path:
    """Välj en ledig mapp; lägg till _2, _3 … vid krock."""
    base.mkdir(parents=True, exist_ok=True)
    stem = run_folder_name(started, name)
    candidate = base / stem
    n = 2
    while candidate.exists():
        candidate = base / f"{stem}_{n}"
        n += 1
    return candidate


def _num(v):
    if v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if f != f:  # nan
        return None
    return f


def sample_from_telemetry(tel: dict, when: datetime | None = None) -> dict:
    """Ett CSV-vänligt sampel ur telemetri-/state-dict."""
    when = when or now_tz()
    armed = tel.get("armed")
    return {
        "time": format_iso(when),
        "lat": _num(tel.get("lat")),
        "lon": _num(tel.get("lon")),
        "alt_rel": _num(tel.get("alt_m") if tel.get("alt_m") is not None else tel.get("alt_rel")),
        "groundspeed": _num(tel.get("groundspeed")),
        "heading": _num(tel.get("heading")),
        "mode": tel.get("mode"),
        "armed": bool(armed) if armed is not None else None,
        "battery_v": _num(tel.get("voltage_v") if tel.get("voltage_v") is not None else tel.get("battery_v")),
        "current_a": _num(tel.get("current_a")),
        "mah_used": _num(tel.get("consumed_mah") if tel.get("consumed_mah") is not None else tel.get("mah_used")),
        "battery_pct": _num(tel.get("battery_pct")),
        "_epoch": when.timestamp(),
    }


class TrackSampler:
    """Samla spår med ungefär 1 Hz, plus alltid första och sista punkten."""

    def __init__(self, interval_s: float = 1.0) -> None:
        self.interval_s = interval_s
        self.rows: list[dict] = []
        self._last_keep: float | None = None

    def maybe_add(self, tel: dict, when: datetime | None = None, force: bool = False) -> None:
        row = sample_from_telemetry(tel, when)
        t = row["_epoch"]
        if not force and self._last_keep is not None and (t - self._last_keep) < self.interval_s:
            # Behåll som "senaste osparade" så finish() kan lägga in den.
            self._pending = row
            return
        self.rows.append(row)
        self._last_keep = t
        self._pending = None

    def finish(self, tel: dict | None = None, when: datetime | None = None) -> list[dict]:
        if tel is not None:
            self.maybe_add(tel, when=when, force=True)
        elif getattr(self, "_pending", None) is not None:
            pending = self._pending
            if not self.rows or self.rows[-1]["_epoch"] != pending["_epoch"]:
                self.rows.append(pending)
            self._pending = None
        return self.rows


def track_distance_m(rows: list[dict]) -> float:
    total = 0.0
    prev = None
    for row in rows:
        lat, lon = _num(row.get("lat")), _num(row.get("lon"))
        if lat is None or lon is None:
            continue
        if prev is not None:
            total += distance_m(prev[0], prev[1], lat, lon)
        prev = (lat, lon)
    return total


def _first_last(rows: list[dict], key: str, *, start_armed: bool = False):
    """Start: första värdet (helst efter arming). Slut: sista värdet, även efter landning."""
    start_seq = [r for r in rows if (not start_armed or r.get("armed")) and _num(r.get(key)) is not None]
    end_seq = [r for r in rows if _num(r.get(key)) is not None]
    if not start_seq:
        start_seq = end_seq
    if not start_seq:
        return None, None
    return _num(start_seq[0].get(key)), _num(end_seq[-1].get(key))


def parse_row_time(row: dict) -> datetime | None:
    raw = row.get("time")
    if not raw:
        if row.get("_epoch") is not None:
            return datetime.fromtimestamp(float(row["_epoch"]), TZ)
        return None
    try:
        dt = datetime.fromisoformat(str(raw))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ)
    return dt.astimezone(TZ)


def build_summary(
    *,
    name: str,
    rows: list[dict],
    outcome: str,
    error: str | None = None,
    mah_estimate: float | None = None,
    kalla: str = "ruttplanerare",
    extra: dict | None = None,
) -> dict:
    if outcome not in UTFALL_SV:
        raise ValueError(f"Okänt utfall {outcome!r}; tillåtna: {sorted(UTFALL_SV)}")
    times = [parse_row_time(r) for r in rows]
    times = [t for t in times if t is not None]
    start = times[0] if times else None
    end = times[-1] if times else None
    duration_s = (end - start).total_seconds() if start and end else 0.0
    alts = [_num(r.get("alt_rel")) for r in rows]
    alts = [a for a in alts if a is not None]
    batt_s, batt_e = _first_last(rows, "battery_pct", start_armed=True)
    mah_s, mah_e = _first_last(rows, "mah_used", start_armed=True)
    mah_used = None
    if mah_e is not None and mah_s is not None:
        mah_used = max(0.0, mah_e - mah_s)
    elif mah_e is not None:
        mah_used = mah_e
    summary = {
        "namn": name,
        "start_tid": format_iso(start),
        "slut_tid": format_iso(end),
        "tidzon": "Europe/Stockholm",
        "duration_s": round(duration_s, 1),
        "distance_m": round(track_distance_m(rows), 1),
        "max_alt_m": round(max(alts), 2) if alts else None,
        "battery_start_pct": batt_s,
        "battery_end_pct": batt_e,
        "mah_used": None if mah_used is None else round(mah_used, 1),
        "mah_estimate": None if mah_estimate is None else round(float(mah_estimate), 1),
        "outcome": outcome,
        "error": error,
        "kalla": kalla,
    }
    if extra:
        summary.update(extra)
    return summary


def write_track_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=TRACK_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            out = {k: row.get(k) for k in TRACK_FIELDS}
            if out.get("armed") is not None:
                out["armed"] = int(bool(out["armed"]))
            writer.writerow(out)


def read_track_csv(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8", newline="") as fh:
        for raw in csv.DictReader(fh):
            row = dict(raw)
            for key in ("lat", "lon", "alt_rel", "groundspeed", "heading", "battery_v", "current_a", "mah_used", "battery_pct"):
                row[key] = _num(row.get(key))
            armed = row.get("armed")
            if armed in ("", None):
                row["armed"] = None
            else:
                row["armed"] = str(armed).strip() in ("1", "true", "True")
            rows.append(row)
    return rows


def _to_jsonable(obj):
    if is_dataclass(obj):
        return asdict(obj)
    if isinstance(obj, Path):
        return str(obj)
    return obj


def plan_payload(plan: Plan | dict | None, name: str, preflight: Preflight | dict | None = None, route: dict | None = None) -> dict:
    payload: dict = {"name": name, "saved_at": format_iso(now_tz())}
    if route:
        payload["route"] = route
    if isinstance(plan, Plan):
        if isinstance(preflight, Preflight):
            payload["plan"] = plan_for_api(plan, preflight)
        else:
            payload["plan"] = plan.to_dict()
            if preflight is not None:
                payload["plan"]["preflight"] = _to_jsonable(preflight)
    elif isinstance(plan, dict):
        payload["plan"] = plan
        if preflight is not None:
            payload["plan"].setdefault("preflight", _to_jsonable(preflight))
    elif preflight is not None:
        payload["preflight"] = _to_jsonable(preflight)
    return payload


def qgc_plan_doc(plan: Plan | dict | None, name: str) -> dict | None:
    if isinstance(plan, Plan):
        doc = to_qgc_plan(plan, name=name)
        errs = validate_qgc_plan(doc)
        if errs:
            raise RuntimeError("Intern .plan-validering misslyckades: " + "; ".join(errs))
        return doc
    if isinstance(plan, dict) and plan.get("fileType") == "Plan":
        return plan
    return None


def write_readme(path: Path, summary: dict) -> None:
    utfall = UTFALL_SV.get(summary.get("outcome") or "", summary.get("outcome") or "?")
    duration_s = summary.get("duration_s") or 0
    minutes = duration_s / 60.0
    mah = summary.get("mah_used")
    est = summary.get("mah_estimate")
    batt = ""
    if summary.get("battery_start_pct") is not None and summary.get("battery_end_pct") is not None:
        batt = f"{summary['battery_start_pct']:.0f} % → {summary['battery_end_pct']:.0f} %"
        if mah is not None:
            batt += f" ({mah:.0f} mAh"
            if est is not None:
                batt += f", kalkyl {est:.0f} mAh"
            batt += ")"
    lines = [
        f"# Simulering: {summary.get('namn') or 'rutt'}",
        "",
        f"- Start: {summary.get('start_tid') or 'okänd'} (Europe/Stockholm)",
        f"- Slut: {summary.get('slut_tid') or 'okänd'} (Europe/Stockholm)",
        f"- Utfall: {utfall}",
        f"- Tid: {minutes:.1f} min ({duration_s:.0f} s)",
        f"- Sträcka: {summary.get('distance_m') if summary.get('distance_m') is not None else 'okänd'} m",
        f"- Högsta höjd: {summary.get('max_alt_m') if summary.get('max_alt_m') is not None else 'okänd'} m",
    ]
    if batt:
        lines.append(f"- Batteri: {batt}")
    if summary.get("error"):
        lines.append(f"- Fel: {summary['error']}")
    if summary.get("kalla"):
        lines.append(f"- Källa: {summary['kalla']}")
    lines.append("")
    lines.append("Filer i mappen: `plan.json` (hem och parametrar), exporterad `.plan`,")
    lines.append("`track.csv` (ca 1 Hz), `summary.json` och den här sammanfattningen.")
    lines.append("")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def commit_message(name: str, outcome: str, mah_used: float | None) -> str:
    utfall = UTFALL_SV.get(outcome, outcome)
    if mah_used is None:
        mah_txt = "mAh okänd"
    else:
        mah_txt = f"{int(round(mah_used))} mAh"
    return f"Simulering: {name} ({utfall}, {mah_txt})"


def write_run(
    *,
    name: str,
    rows: list[dict],
    outcome: str,
    plan: Plan | dict | None = None,
    preflight: Preflight | dict | None = None,
    route: dict | None = None,
    qgc_plan: dict | None = None,
    error: str | None = None,
    mah_estimate: float | None = None,
    kalla: str = "ruttplanerare",
    started: datetime | None = None,
    base: Path | None = None,
    extra_summary: dict | None = None,
) -> Path:
    """Skriv en komplett simuleringsmapp och returnera sökvägen."""
    if started is None:
        started = parse_row_time(rows[0]) if rows else now_tz()
        started = started or now_tz()
    if mah_estimate is None and isinstance(preflight, Preflight):
        mah_estimate = preflight.battery.total_mah
    elif mah_estimate is None and isinstance(preflight, dict):
        batt = preflight.get("battery") or preflight
        if isinstance(batt, dict) and batt.get("total_mah") is not None:
            mah_estimate = batt.get("total_mah")
    dest = unique_run_dir(base or SIM_DIR, started, name)
    dest.mkdir(parents=True, exist_ok=False)

    payload = plan_payload(plan, name, preflight=preflight, route=route)
    (dest / "plan.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    doc = qgc_plan or qgc_plan_doc(plan, name)
    if doc is None and isinstance(payload.get("plan"), dict) and payload["plan"].get("fileType") == "Plan":
        doc = payload["plan"]
    if doc is not None:
        (dest / f"{safe_slug(name)}.plan").write_text(
            json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    write_track_csv(dest / "track.csv", rows)
    summary = build_summary(
        name=name,
        rows=rows,
        outcome=outcome,
        error=error,
        mah_estimate=mah_estimate,
        kalla=kalla,
        extra=extra_summary,
    )
    summary["mapp"] = dest.name
    (dest / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_readme(dest / "README.md", summary)
    log.info(
        "Sparade simulering %s utfall=%s sträcka=%.0f m mAh=%s",
        dest.name,
        outcome,
        summary.get("distance_m") or 0,
        summary.get("mah_used"),
    )
    return dest


def _git(args: list[str], cwd: Path, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        check=True,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def push_run(run_dir: Path, message: str, repo: Path | None = None) -> None:
    """git add + commit + push bara den här mappen. Kastar vid fel (anroparen loggar)."""
    repo = repo or REPO
    rel = run_dir if run_dir.is_absolute() else (repo / run_dir)
    rel = rel.resolve()
    try:
        rel_to_repo = rel.relative_to(repo.resolve())
    except ValueError as exc:
        raise RuntimeError(f"Simuleringsmappen {rel} ligger inte i repot {repo}") from exc
    with _GIT_LOCK:
        # Lägg även till simuleringar/README.md om den är ny/ändrad, men
        # committar bara sökvägar under simuleringar/.
        _git(["add", "--", str(rel_to_repo)], cwd=repo)
        readme = (repo / "simuleringar" / "README.md")
        if readme.is_file():
            _git(["add", "--", "simuleringar/README.md"], cwd=repo)
        status = subprocess.run(
            ["git", "status", "--porcelain", "--", str(rel_to_repo), "simuleringar/README.md"],
            cwd=str(repo),
            capture_output=True,
            text=True,
            check=True,
        )
        if not status.stdout.strip():
            log.info("Inget nytt att committa för %s", rel_to_repo)
            return
        _git(["commit", "--only", "-m", message, "--", str(rel_to_repo), "simuleringar/README.md"], cwd=repo)
        log.info("Committade %s: %s", rel_to_repo, message)
        _git(["push"], cwd=repo, timeout=120)
        log.info("Pushade %s", rel_to_repo)


def push_run_background(run_dir: Path, message: str, repo: Path | None = None) -> threading.Thread:
    def _worker() -> None:
        try:
            push_run(run_dir, message, repo=repo)
        except Exception:
            log.exception("Kunde inte pusha simulering %s (appen kör vidare)", run_dir)

    thread = threading.Thread(target=_worker, name="sim-git-push", daemon=True)
    thread.start()
    return thread


def record_and_push(
    *,
    name: str,
    rows: list[dict],
    outcome: str,
    plan: Plan | dict | None = None,
    preflight: Preflight | dict | None = None,
    route: dict | None = None,
    qgc_plan: dict | None = None,
    error: str | None = None,
    mah_estimate: float | None = None,
    kalla: str = "ruttplanerare",
    started: datetime | None = None,
    extra_summary: dict | None = None,
    push: bool = True,
    background: bool = True,
    repo: Path | None = None,
    base: Path | None = None,
) -> Path:
    dest = write_run(
        name=name,
        rows=rows,
        outcome=outcome,
        plan=plan,
        preflight=preflight,
        route=route,
        qgc_plan=qgc_plan,
        error=error,
        mah_estimate=mah_estimate,
        kalla=kalla,
        started=started,
        base=base,
        extra_summary=extra_summary,
    )
    if push:
        msg = commit_message(name, outcome, build_summary(
            name=name, rows=rows, outcome=outcome, error=error,
            mah_estimate=mah_estimate, kalla=kalla,
        ).get("mah_used"))
        if background:
            push_run_background(dest, msg, repo=repo)
        else:
            try:
                push_run(dest, msg, repo=repo)
            except Exception:
                log.exception("Kunde inte pusha simulering %s (appen kör vidare)", dest)
    return dest
