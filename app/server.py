#!/usr/bin/env python3
"""Lokal ruttplanerare för SO1V6. Lyssnar bara på 127.0.0.1 (öppnas via Tailscale serve)."""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from app.sim_runner import SITL_CONN, SimRunner  # noqa: E402
from core.battery import SITL_INSPECT_CORRECTION  # noqa: E402
from core.mission import to_qgc_plan, to_waypoints, validate_qgc_plan  # noqa: E402
from core.plan import (  # noqa: E402
    DEFAULT_HOME_LAT,
    DEFAULT_HOME_LON,
    plan_for_api,
    plan_from_route,
    preflight,
)

TZ = ZoneInfo("Europe/Stockholm")
APP_DIR = Path(__file__).resolve().parent
STATIC = APP_DIR / "static"
MISSIONS = REPO / "missions"
LOG_DIR = REPO / "logs" / "app"
HOST_DEFAULT = "127.0.0.1"
PORT_DEFAULT = 8080

log = logging.getLogger("so1v6.app")
RUNNER = SimRunner()
IO_LOCK = threading.Lock()


def setup_logging(level: str = "INFO") -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s", "%Y-%m-%d %H:%M:%S")
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    if not root.handlers:
        fh = logging.FileHandler(LOG_DIR / "planner.log", encoding="utf-8")
        fh.setFormatter(fmt)
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(fmt)
        root.addHandler(fh)
        root.addHandler(sh)


def now_stamp() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%d_%H%M")


def safe_name(name: str) -> str:
    name = (name or "rutt").strip()
    name = re.sub(r"[^A-Za-z0-9ÅÄÖåäö_-]+", "_", name).strip("_")
    return (name or "rutt")[:60]


def compile_route(route: dict, correction: float | None = None) -> tuple:
    plan = plan_from_route(route)
    corr = SITL_INSPECT_CORRECTION if correction is None else float(correction)
    pf = preflight(plan, correction=corr)
    return plan, pf, plan_for_api(plan, pf)


def save_route_json(route: dict, name: str) -> Path:
    MISSIONS.mkdir(parents=True, exist_ok=True)
    path = MISSIONS / f"{now_stamp()}_{safe_name(name)}.json"
    payload = dict(route)
    payload.setdefault("name", name)
    payload["saved_at"] = datetime.now(TZ).isoformat(timespec="seconds")
    with IO_LOCK:
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def export_files(plan, name: str) -> dict:
    MISSIONS.mkdir(parents=True, exist_ok=True)
    stem = f"{now_stamp()}_{safe_name(name)}"
    plan_doc = to_qgc_plan(plan, name=name)
    errs = validate_qgc_plan(plan_doc)
    if errs:
        raise RuntimeError("Intern .plan-validering misslyckades: " + "; ".join(errs))
    wpl = to_waypoints(plan)
    plan_path = MISSIONS / f"{stem}.plan"
    wp_path = MISSIONS / f"{stem}.waypoints"
    with IO_LOCK:
        plan_path.write_text(json.dumps(plan_doc, indent=2) + "\n", encoding="utf-8")
        wp_path.write_text(wpl, encoding="utf-8")
    log.info("Exporterade %s och %s", plan_path.name, wp_path.name)
    return {
        "name": name,
        "plan_path": str(plan_path.relative_to(REPO)),
        "waypoints_path": str(wp_path.relative_to(REPO)),
        "plan": plan_doc,
        "waypoints": wpl,
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "SO1V6Planner/1.0"

    def log_message(self, fmt: str, *args) -> None:
        log.info("%s %s", self.address_string(), fmt % args)

    def _json(self, code: int, body: dict) -> None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _bytes(self, code: int, data: bytes, content_type: str, filename: str | None = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length > 2_000_000:
            raise ValueError("För stor begäran.")
        raw = self.rfile.read(length) if length else b"{}"
        if not raw:
            return {}
        try:
            doc = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Ogiltig JSON: {exc}") from exc
        if not isinstance(doc, dict):
            raise ValueError("JSON-roten måste vara ett objekt.")
        return doc

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        try:
            if path in ("/", "/index.html"):
                data = (STATIC / "index.html").read_bytes()
                return self._bytes(200, data, "text/html; charset=utf-8")
            if path.startswith("/static/"):
                return self._static(path[len("/static/") :])
            if path == "/api/health":
                return self._json(200, {"ok": True, "service": "so1v6-planner"})
            if path == "/api/status":
                snap = RUNNER.snapshot()
                return self._json(
                    200,
                    {
                        "ok": True,
                        "sitl_conn": SITL_CONN,
                        "connected": bool(snap.get("connected")),
                        "telemetry": snap,
                        "correction": SITL_INSPECT_CORRECTION,
                        "home": {"lat": DEFAULT_HOME_LAT, "lon": DEFAULT_HOME_LON},
                    },
                )
            if path == "/api/telemetry":
                return self._json(200, {"ok": True, "telemetry": RUNNER.snapshot()})
            if path == "/api/routes":
                return self._json(200, {"ok": True, "routes": list_routes()})
            if path.startswith("/api/routes/"):
                name = path[len("/api/routes/") :]
                doc = read_route(name)
                if doc is None:
                    return self._json(404, {"ok": False, "error": f"Hittade inte {name}"})
                return self._json(200, {"ok": True, "name": name, "route": doc})
            self._json(404, {"ok": False, "error": "Okänd sökväg."})
        except Exception as exc:
            log.exception("GET %s misslyckades", path)
            self._json(500, {"ok": False, "error": str(exc)})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        try:
            body = self._read_json()
        except ValueError as exc:
            return self._json(400, {"ok": False, "error": str(exc)})
        try:
            if path == "/api/plan":
                route = body.get("route") or body
                plan, pf, payload = compile_route(route)
                payload["preflight_ok"] = pf.ok
                return self._json(200, payload)
            if path == "/api/simulate":
                route = body.get("route") or body
                plan, pf, payload = compile_route(route)
                if not pf.ok:
                    payload["ok"] = False
                    payload["preflight_ok"] = False
                    payload["error"] = "Preflight underkänd: " + "; ".join(pf.reasons)
                    return self._json(400, payload)
                wait = float(body.get("wait_qgc", 5))
                name = str(body.get("name") or route.get("name") or "rutt")
                RUNNER.request_simulate(
                    plan,
                    wait_qgc=wait,
                    reset_battery=True,
                    name=name,
                    preflight=pf,
                    route=route if isinstance(route, dict) else None,
                )
                return self._json(
                    200,
                    {"ok": True, "message": "Simulering startad mot lokal SITL.", "preflight": payload["preflight"]},
                )
            if path == "/api/rtl":
                RUNNER.request_rtl()
                return self._json(200, {"ok": True, "message": "RTL begärt i SITL."})
            if path == "/api/export":
                route = body.get("route") or body
                name = str(body.get("name") or route.get("name") or "rutt")
                plan, pf, payload = compile_route(route)
                if not pf.ok:
                    return self._json(
                        400,
                        {
                            "ok": False,
                            "preflight_ok": False,
                            "error": "Preflight underkänd: " + "; ".join(pf.reasons),
                            "preflight": payload["preflight"],
                        },
                    )
                exported = export_files(plan, name)
                return self._json(200, {"ok": True, **exported})
            if path == "/api/routes":
                route = body.get("route") or body
                name = str(body.get("name") or route.get("name") or "rutt")
                # Validera så vi inte sparar skräp, men tillåt underkänd preflight
                # (användaren kan spara en skiss).
                try:
                    compile_route(route)
                except ValueError as exc:
                    return self._json(400, {"ok": False, "error": str(exc)})
                path_saved = save_route_json(route, name)
                return self._json(
                    200,
                    {"ok": True, "path": str(path_saved.relative_to(REPO)), "name": path_saved.name},
                )
            self._json(404, {"ok": False, "error": "Okänd sökväg."})
        except ValueError as exc:
            return self._json(400, {"ok": False, "error": str(exc)})
        except Exception as exc:
            log.exception("POST %s misslyckades", path)
            self._json(500, {"ok": False, "error": str(exc)})

    def _static(self, rel: str) -> None:
        candidate = (STATIC / rel).resolve()
        if not str(candidate).startswith(str(STATIC.resolve()) + "/") and candidate != STATIC.resolve():
            return self._json(403, {"ok": False, "error": "Ogiltig sökväg."})
        if not candidate.is_file():
            return self._json(404, {"ok": False, "error": "Filen finns inte."})
        suffix = candidate.suffix.lower()
        types = {".js": "application/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
                 ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon"}
        self._bytes(200, candidate.read_bytes(), types.get(suffix, "application/octet-stream"))


def list_routes() -> list[dict]:
    MISSIONS.mkdir(parents=True, exist_ok=True)
    rows = []
    for p in sorted(MISSIONS.glob("*.json"), reverse=True):
        rows.append({"name": p.name, "path": str(p.relative_to(REPO)), "mtime": p.stat().st_mtime})
    return rows


def read_route(name: str) -> dict | None:
    name = Path(name).name
    if not name.endswith(".json"):
        name += ".json"
    path = (MISSIONS / name).resolve()
    if not str(path).startswith(str(MISSIONS.resolve()) + "/") or not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SO1V6 ruttplanerare")
    parser.add_argument("--bind", default=HOST_DEFAULT, help="Bindningsadress (standard 127.0.0.1)")
    parser.add_argument("--port", type=int, default=PORT_DEFAULT)
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args(argv)
    if args.bind not in ("127.0.0.1", "localhost"):
        log.warning("Bindning utanför loopback avråds; Tailscale serve ska peka mot 127.0.0.1:%s", args.port)
    setup_logging(args.log_level)
    MISSIONS.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    RUNNER.start()
    httpd = ThreadingHTTPServer((args.bind, args.port), Handler)
    log.info("Ruttplanerare på http://%s:%s  (SITL %s)", args.bind, args.port, SITL_CONN)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        log.info("Stoppar.")
    finally:
        RUNNER.stop()
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
