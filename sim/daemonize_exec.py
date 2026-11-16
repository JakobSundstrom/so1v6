#!/usr/bin/env python3
"""Starta ett program helt fristående (dubbelfork + setsid) och skriv PID.

Barnet adopteras av boxens tillsyn (sand-exit-watch) redan innan den här
processen avslutas, så det inte följer med ett agentskal eller appen ner.
Stdin går till /dev/null, stdout/stderr till den logg som ges med --log.
"""
from __future__ import annotations

import argparse
import os
import sys


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", required=True)
    parser.add_argument("--chdir", default=".")
    parser.add_argument("cmd", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    cmd = args.cmd[1:] if args.cmd and args.cmd[0] == "--" else args.cmd
    if not cmd:
        print("saknar kommando", file=sys.stderr)
        return 2

    r, w = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(r)
        os.setsid()
        pid2 = os.fork()
        if pid2 > 0:
            os.write(w, f"{pid2}\n".encode())
            os.close(w)
            os._exit(0)
        os.close(w)
        os.chdir(args.chdir)
        devnull = os.open(os.devnull, os.O_RDONLY)
        os.dup2(devnull, 0)
        if devnull > 2:
            os.close(devnull)
        logfd = os.open(args.log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        os.dup2(logfd, 1)
        os.dup2(logfd, 2)
        if logfd > 2:
            os.close(logfd)
        # Stäng ärvda fd:er (utom 0-2) så vi inte håller fast appen/skalet.
        os.closerange(3, 256)
        try:
            os.execvp(cmd[0], cmd)
        except OSError:
            os._exit(127)

    os.close(w)
    _, status = os.waitpid(pid, 0)
    if not os.WIFEXITED(status) or os.WEXITSTATUS(status) != 0:
        print("mellanprocessen avslutades oväntat", file=sys.stderr)
        return 1
    data = os.read(r, 64).decode().strip()
    os.close(r)
    if not data.isdigit():
        print(f"kunde inte läsa PID: {data!r}", file=sys.stderr)
        return 1
    sys.stdout.write(data + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
