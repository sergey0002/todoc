"""Тестовые стабы: подменяют php и CLI todoc без реальных бинарников.

Используются только тестами лаунчера (packages/panel/tests/python).
"""
from __future__ import annotations

import os
import stat
import textwrap
from pathlib import Path

PHP_STUB = textwrap.dedent("""\
    #!/usr/bin/env python3
    import os, socket, sys, time
    args = sys.argv[1:]
    if "-r" in args:
        print(os.environ.get("STUB_PHP_VERSION", "8.5.99"))
        sys.exit(0)
    mode = os.environ.get("STUB_PHP_MODE", "serve")
    host, port_s = "127.0.0.1", None
    for i, arg in enumerate(args):
        if arg == "-S":
            host, _, port_s = args[i + 1].partition(":")
    if mode == "dies":
        sys.exit(3)
    if mode == "silent":
        time.sleep(60)
        sys.exit(0)
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((host, int(port_s)))
    srv.listen(5)
    if mode == "serve-once":
        conn, _ = srv.accept()
        data = conn.recv(65536)
        body = b'{"ok":true,"data":{"meta":{"command":"stub"}}}'
        conn.sendall(b"HTTP/1.1 200 OK\\r\\nContent-Type: application/json\\r\\n"
                     b"Content-Length: " + str(len(body)).encode() + b"\\r\\n\\r\\n" + body)
        conn.close()
        srv.close()
        sys.exit(0)
    while True:
        conn, _ = srv.accept()
        data = conn.recv(65536)
        body = b'{"ok":true,"data":{"meta":{"command":"stub"}}}'
        conn.sendall(b"HTTP/1.1 200 OK\\r\\nContent-Type: application/json\\r\\n"
                     b"Content-Length: " + str(len(body)).encode() + b"\\r\\n\\r\\n" + body)
        conn.close()
""")

CLI_STUB = textwrap.dedent("""\
    #!/usr/bin/env python3
    import json, os, sys
    mode = os.environ.get("STUB_CLI_MODE", "ok")
    if mode == "nonjson":
        print("это не JSON")
        sys.exit(0)
    if mode == "fail":
        print(json.dumps({"ok": False, "diagnostics": [{"code": "stub.no"}]}))
        sys.exit(3)
    if mode == "crash":
        sys.exit("boom")
    if mode == "okfalse":
        print(json.dumps({"ok": False, "diagnostics": []}))
        sys.exit(4)
    print(json.dumps({"ok": True, "data": {"meta": {"command": "status"}}}))
""")


def write_executable(path: Path, body: str) -> Path:
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def make_php_stub(directory: Path) -> Path:
    return write_executable(directory / "php-stub", PHP_STUB)


def make_cli_stub(directory: Path) -> Path:
    return write_executable(directory / "todoc-stub", CLI_STUB)


def stub_env(tmp: Path, **overrides) -> dict:
    """Базовое окружение теста: стаб-PHP без влияния внешних PANEL_*."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PANEL_")}
    env.update(overrides)
    return env
