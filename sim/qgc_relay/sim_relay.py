#!/usr/bin/env python3
"""Relay MAVLink from the box Tailscale TCP port to local QGroundControl.

Run this on the Mac (or any machine where QGC listens). It connects to
the box's `tailscale serve --tcp 5770` and forwards MAVLink datagrams
to QGroundControl on UDP 127.0.0.1:14550. Replies from QGC go back on
the same TCP connection. If the TCP link drops, the script reconnects.

Chain:
  SITL (tcp 5760) → MAVProxy (--out tcpin:0.0.0.0:5770)
                  → box: tailscale serve --tcp 5770
                  → this relay (TCP client)
                  → QGC (UDP 127.0.0.1:14550)
"""
from __future__ import annotations

import argparse
import select
import socket
import sys
import time

DEFAULT_HOST = "<app-tailscale-ip>"
DEFAULT_PORT = 5770
DEFAULT_QGC_HOST = "127.0.0.1"
DEFAULT_QGC_PORT = 14550
RECONNECT_S = 2.0
BUF = 65535


def relay(host: str, port: int, qgc_host: str, qgc_port: int) -> None:
    qgc_addr = (qgc_host, qgc_port)
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.bind((qgc_host, 0))
    udp.setblocking(False)
    print(f"QGC-mål: udp:{qgc_host}:{qgc_port} (lokal källport {udp.getsockname()[1]})", flush=True)

    try:
        while True:
            print(f"Ansluter till {host}:{port} …", flush=True)
            tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            try:
                tcp.settimeout(10)
                tcp.connect((host, port))
                tcp.settimeout(None)
                tcp.setblocking(False)
                print("Ansluten. Vidarebefordrar MAVLink. Avbryt med Ctrl-C.", flush=True)
                while True:
                    readable, _, _ = select.select([tcp, udp], [], [], 1.0)
                    if tcp in readable:
                        data = tcp.recv(BUF)
                        if not data:
                            raise ConnectionError("TCP stängd av motparten")
                        udp.sendto(data, qgc_addr)
                    if udp in readable:
                        data, _addr = udp.recvfrom(BUF)
                        if data:
                            tcp.sendall(data)
            except (OSError, ConnectionError) as exc:
                print(f"Länk bruten ({exc}). Ny försök om {RECONNECT_S:.0f} s.", flush=True)
            finally:
                try:
                    tcp.close()
                except OSError:
                    pass
            time.sleep(RECONNECT_S)
    except KeyboardInterrupt:
        print("\nStoppad.", flush=True)
    finally:
        udp.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=DEFAULT_HOST, help="Boxens Tailscale-IP")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="tailscale serve TCP-port")
    parser.add_argument("--qgc-host", default=DEFAULT_QGC_HOST, help="QGC UDP-värd")
    parser.add_argument("--qgc-port", type=int, default=DEFAULT_QGC_PORT, help="QGC UDP-port")
    args = parser.parse_args(argv)
    relay(args.host, args.port, args.qgc_host, args.qgc_port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
