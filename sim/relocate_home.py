"""Flytta SITL-hemmet genom att starta om bara arducopter med nytt --home.

MAVProxy lämnas igång (UDP 14550 och TCP 5770) så QGC:s relä kan återansluta.
SIM_OPOS + MAVLink-reboot fungerar inte här: processen startades med --home,
och SITL-reboot gör execv med samma argv och skriver över OPOS.
"""
from __future__ import annotations

import logging
import os
import signal
import subprocess
import time
from pathlib import Path

log = logging.getLogger("so1v6.sitl.relocate")

REPO = Path(__file__).resolve().parent.parent
SITL_BIN = Path(os.environ.get("SITL_BIN", "/workspace/ardupilot/build/sitl/bin/arducopter"))
LOG_DIR = REPO / "logs" / "sim"
PID_FILE = REPO / "sim" / "sitl.pid"
FRAME_REL = "../../sim/frames/so1v6.json"
DEFAULTS = (
    "/workspace/ardupilot/Tools/autotest/default_params/copter.parm,"
    f"{REPO}/sim/params/so1v6_tattu2200.parm"
)
SITL_TCP = 5760
SITL_TCP2 = 5762


def _listening(port: int) -> bool:
    try:
        out = subprocess.check_output(["ss", "-lnt"], text=True)
    except (OSError, subprocess.CalledProcessError):
        return False
    return any(line.split()[3].endswith(f":{port}") for line in out.splitlines()[1:] if len(line.split()) >= 4)


def _pid_is_arducopter(pid: int) -> bool:
    try:
        cmd = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")
    except OSError:
        return False
    return "arducopter" in cmd


def parse_home_from_pid(pid: int) -> tuple[float, float, float, float] | None:
    try:
        parts = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
        args = [p.decode("utf-8", "replace") for p in parts if p]
    except OSError:
        return None
    for i, a in enumerate(args):
        if a == "--home" and i + 1 < len(args):
            raw = args[i + 1]
        elif a.startswith("--home="):
            raw = a.split("=", 1)[1]
        else:
            continue
        bits = raw.split(",")
        if len(bits) >= 3:
            hdg = float(bits[3]) if len(bits) > 3 else 0.0
            return float(bits[0]), float(bits[1]), float(bits[2]), hdg
    return None


def current_sitl_pid() -> int | None:
    if PID_FILE.is_file():
        try:
            pid = int(PID_FILE.read_text().strip())
        except ValueError:
            pid = None
        else:
            if pid and _pid_is_arducopter(pid):
                return pid
    # Fallback: process that owns 5760
    try:
        out = subprocess.check_output(["ss", "-ltnp"], text=True, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        return None
    for line in out.splitlines():
        if ":5760" in line and "pid=" in line:
            try:
                return int(line.split("pid=")[1].split(",")[0])
            except (IndexError, ValueError):
                return None
    return None


def _stop_sitl_only(pid: int, timeout: float = 6.0) -> None:
    log.info("Stoppar bara SITL (PID %s), lämnar MAVProxy och port 5770", pid)
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        time.sleep(0.1)
    try:
        os.kill(pid, signal.SIGKILL)
    except ProcessLookupError:
        return
    time.sleep(0.2)


def sitl_detach_command(
    *,
    bin_path: str,
    model: str,
    speedup: float,
    home: str,
    defaults: str,
    log_path: str,
) -> tuple[list[str], str]:
    """Bash-rad som startar arducopter helt fristående (setsid + nohup).

    Returnerar (argv till subprocess.run, skalsträngen). Argumenten skickas
    som "$1".."$6" så sökvägar inte interpoleras i skalet. echo $! ger PID.
    """
    shell = (
        'setsid nohup "$1" --model "$2" --speedup "$3" --home "$4" '
        '--serial0 tcp:0 -I0 --defaults "$5" >>"$6" 2>&1 < /dev/null & '
        'echo $!'
    )
    argv = ["bash", "-c", shell, "--", str(bin_path), str(model), str(speedup), str(home), str(defaults), str(log_path)]
    return argv, shell


def _pid_from_port(port: int) -> int | None:
    try:
        out = subprocess.check_output(["ss", "-ltnp"], text=True, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        return None
    for line in out.splitlines():
        if f":{port}" in line and "pid=" in line:
            try:
                return int(line.split("pid=")[1].split(",")[0])
            except (IndexError, ValueError):
                return None
    return None


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _start_sitl(lat: float, lon: float, alt: float, hdg: float, speedup: float = 1.0) -> int:
    """Startar arducopter fristående så den överlever att ruttplaneraren startas om."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    if not SITL_BIN.is_file():
        raise RuntimeError(f"Hittar inte SITL-binären: {SITL_BIN}")
    home = f"{lat:.8f},{lon:.8f},{alt:.1f},{hdg:.1f}"
    log_path = LOG_DIR / "sitl.log"
    argv, _shell = sitl_detach_command(
        bin_path=str(SITL_BIN),
        model=f"bfx:{FRAME_REL}",
        speedup=speedup,
        home=home,
        defaults=DEFAULTS,
        log_path=str(log_path),
    )
    log.info("Startar SITL fristående (setsid nohup) med hem %s", home)
    result = subprocess.run(
        argv,
        cwd=str(LOG_DIR),
        check=True,
        capture_output=True,
        text=True,
    )
    lines = [ln.strip() for ln in result.stdout.splitlines() if ln.strip()]
    if not lines:
        raise RuntimeError(f"SITL-start gav ingen PID. stderr={result.stderr!r}. Se logs/sim/sitl.log")
    try:
        pid = int(lines[-1])
    except ValueError as exc:
        raise RuntimeError(f"Kunde inte tolka SITL-PID ur {result.stdout!r}") from exc
    PID_FILE.write_text(str(pid) + "\n", encoding="utf-8")
    t0 = time.time()
    while time.time() - t0 < 15:
        if _listening(SITL_TCP) and _listening(SITL_TCP2):
            real = _pid_from_port(SITL_TCP) or pid
            if real != pid:
                log.info("setsid-PID %s, faktisk arducopter-PID %s", pid, real)
                PID_FILE.write_text(str(real) + "\n", encoding="utf-8")
                pid = real
            log.info("SITL lyssnar på %s och %s (PID %s)", SITL_TCP, SITL_TCP2, pid)
            return pid
        # setsid kan ha forkat; ursprungs-PID kan vara död medan barnet lever.
        if not _pid_alive(pid) and not _pid_from_port(SITL_TCP):
            raise RuntimeError("SITL dog under omstart. Se logs/sim/sitl.log")
        time.sleep(0.2)
    raise RuntimeError("SITL lyssnade inte på 5760/5762 efter omstart. Se logs/sim/sitl.log")


def relocate_sitl_home(lat: float, lon: float, alt_m: float = 20.0, hdg_deg: float = 0.0, speedup: float = 1.0) -> dict:
    """Startar om arducopter med nytt --home. Rör inte MAVProxy/5770/tailscale."""
    old_pid = current_sitl_pid()
    previous = parse_home_from_pid(old_pid) if old_pid else None
    if old_pid:
        _stop_sitl_only(old_pid)
        t0 = time.time()
        while time.time() - t0 < 5 and (_listening(SITL_TCP) or _listening(SITL_TCP2)):
            time.sleep(0.1)
    try:
        pid = _start_sitl(lat, lon, alt_m, hdg_deg, speedup=speedup)
    except Exception:
        if previous:
            log.warning("Omstart misslyckades, försöker återställa tidigare hem %s", previous)
            try:
                _start_sitl(*previous, speedup=speedup)
            except Exception:
                log.exception("Kunde inte återställa tidigare SITL-hem")
        raise
    return {
        "pid": pid,
        "home": {"lat": lat, "lon": lon, "alt_m": alt_m, "hdg_deg": hdg_deg},
        "previous": (
            {"lat": previous[0], "lon": previous[1], "alt_m": previous[2], "hdg_deg": previous[3]}
            if previous
            else None
        ),
    }
