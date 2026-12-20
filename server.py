#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Простой сервер прототипа «Кабинет покупателя».

Запуск на вашем ПК:
    python server.py            # http://localhost:8080
    python server.py --port 9000

Сервер слушает 0.0.0.0 — приложение доступно другим устройствам
вашей локальной сети по адресу http://<ваш-IP>:8080 (см. README.md).
Зависимостей, кроме Python 3.8+, не требуется.
"""
import argparse
import ipaddress
import socket
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        # свежий прототип: без кэша у браузера
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("[кабинет] %s\n" % (fmt % args))


def local_ip():
    """IP, по которому ПК доступен в локальной сети (без реальных запросов)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))  # непубличный адрес — пакет не уходит
        ip = s.getsockname()[0]
        s.close()
        return ip if not ipaddress.ip_address(ip).is_loopback else None
    except OSError:
        return None


def main():
    ap = argparse.ArgumentParser(description="Сервер кабинета покупателя")
    ap.add_argument("--host", default="0.0.0.0", help="адрес (по умолчанию 0.0.0.0)")
    ap.add_argument("--port", type=int, default=8080, help="порт (по умолчанию 8080)")
    args = ap.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print("=" * 58)
    print("  Кабинет покупателя · ТехноСнаб Трейд (прототип)")
    print("=" * 58)
    print(f"  На этом ПК:      http://localhost:{args.port}")
    ip = local_ip()
    if ip:
        print(f"  В локальной сети: http://{ip}:{args.port}")
    print("  Остановить: Ctrl+C")
    print("=" * 58)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер остановлен.")
        server.server_close()


if __name__ == "__main__":
    main()
