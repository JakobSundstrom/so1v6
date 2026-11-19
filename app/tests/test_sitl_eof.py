#!/usr/bin/env python3
"""Regression: stängd SITL-socket ska kasta, inte spinna och spamma stdout.

Kör: python3 app/tests/test_sitl_eof.py   (rör inte SITL)
"""
from __future__ import annotations

import contextlib
import io
import socket
import sys
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "sim"))

from pymavlink import mavutil  # noqa: E402

from app.sim_runner import _raise_on_eof  # noqa: E402


def main() -> int:
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    port = srv.getsockname()[1]

    def accept_and_close():
        c, _ = srv.accept()
        c.close()

    t = threading.Thread(target=accept_and_close)
    t.start()
    m = mavutil.mavlink_connection(f"tcp:127.0.0.1:{port}")
    t.join()
    _raise_on_eof(m)
    out = io.StringIO()
    raised = False
    with contextlib.redirect_stdout(out):
        try:
            m.recv_match(blocking=True, timeout=0.5)
        except ConnectionError:
            raised = True
    m.close()
    srv.close()
    ok = raised and "EOF on TCP socket" not in out.getvalue()
    print("OK: EOF kastar ConnectionError" if ok else f"FEL: raised={raised} out={out.getvalue()[:200]!r}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
