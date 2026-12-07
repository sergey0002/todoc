#!/usr/bin/env python3
"""Простой stdio-смоук MCP-сервера: initialize -> tools/list -> tools/call.

Использование:
  mcp_smoke.py --command "bash .../codegraph-mcp.sh" [--tool NAME] [--args JSON]
"""
import argparse
import json
import shlex
import subprocess
import sys
import time


class StdioClient:
    def __init__(self, command, env=None):
        self.proc = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            env=env,
        )
        self.next_id = 1

    def send(self, obj):
        self.proc.stdin.write(json.dumps(obj) + "\n")
        self.proc.stdin.flush()

    def read_response(self, want_id, deadline=120):
        start = time.time()
        while time.time() - start < deadline:
            line = self.proc.stdout.readline()
            if not line:
                err = self.proc.stderr.read(2000)
                raise RuntimeError(f"server closed stdout; stderr: {err[:800]}")
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            if msg.get("id") == want_id:
                return msg
        raise TimeoutError(f"no response for id={want_id}")

    def request(self, method, params=None, deadline=120):
        rid = self.next_id
        self.next_id += 1
        payload = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params is not None:
            payload["params"] = params
        self.send(payload)
        return self.read_response(rid, deadline)

    def notify(self, method, params=None):
        payload = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            payload["params"] = params
        self.send(payload)

    def close(self):
        try:
            self.proc.stdin.close()
        except Exception:
            pass
        try:
            self.proc.terminate()
        except Exception:
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--command", required=True)
    ap.add_argument("--tool")
    ap.add_argument("--args", default="{}")
    ap.add_argument("--args-file")
    ap.add_argument("--env", action="append", default=[], help="KEY=VALUE, можно несколько")
    ap.add_argument("--timeout", type=int, default=180)
    ns = ap.parse_args()

    if ns.args_file:
        with open(ns.args_file, encoding="utf-8") as fh:
            ns.args = fh.read()

    import os
    env = dict(os.environ)
    for pair in ns.env:
        k, _, v = pair.partition("=")
        env[k] = v

    cmd = shlex.split(ns.command)
    client = StdioClient(cmd, env=env)
    try:
        init = client.request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "sefw-mcp-smoke", "version": "1"},
            },
            deadline=ns.timeout,
        )
        server = (init.get("result") or {}).get("serverInfo") or {}
        print(f"INIT OK: {server.get('name')} {server.get('version')}")
        client.notify("notifications/initialized")
        tools = client.request("tools/list", {}, deadline=ns.timeout)
        names = [t["name"] for t in (tools.get("result") or {}).get("tools", [])]
        print(f"TOOLS ({len(names)}): {', '.join(names[:20])}")
        if ns.tool:
            res = client.request(
                "tools/call",
                {"name": ns.tool, "arguments": json.loads(ns.args)},
                deadline=ns.timeout,
            )
            text = json.dumps(res)[:1500]
            print(f"CALL {ns.tool}: {text}")
        print("SMOKE PASS")
    finally:
        client.close()


if __name__ == "__main__":
    main()