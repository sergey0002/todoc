"""MCP streamable-HTTP клиент: initialize -> tools/list -> tools/call.

Используется verify.sh для проверки remote-серверов (CBM 9131, CodePrism 9202).
"""
import json
import sys
import urllib.error
import urllib.request


class McpHttp:
    def __init__(self, url, timeout=120):
        self.url = url
        self.timeout = timeout
        self.session = None
        self.next_id = 1

    def _post(self, payload):
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        req = urllib.request.Request(
            self.url, data=json.dumps(payload).encode(), headers=headers
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                sid = r.headers.get("Mcp-Session-Id")
                if sid:
                    self.session = sid
                body = r.read().decode()
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"HTTP {e.code}: {e.read().decode()[:300]}")
        return self._parse(body)

    @staticmethod
    def _parse(body):
        body = body.strip()
        if not body:
            return None
        if body.startswith("{"):
            return json.loads(body)
        result = None
        for line in body.splitlines():
            if line.startswith("data:"):
                chunk = line[5:].strip()
                if chunk and chunk != "[DONE]":
                    try:
                        result = json.loads(chunk)
                    except json.JSONDecodeError:
                        pass
        return result

    def request(self, method, params=None):
        rid = self.next_id
        self.next_id += 1
        payload = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params is not None:
            payload["params"] = params
        msg = self._post(payload)
        if msg is None:
            raise RuntimeError(f"пустой ответ на {method}")
        if "error" in msg:
            raise RuntimeError(f"{method}: {msg['error']}")
        return msg.get("result")

    def notify(self, method, params=None):
        payload = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            payload["params"] = params
        self._post(payload)

    def init(self):
        res = self.request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "sefw-mcp-verify", "version": "1"},
            },
        )
        self.notify("notifications/initialized")
        return res


def main():
    url = sys.argv[1]
    tool = sys.argv[2] if len(sys.argv) > 2 else None
    args = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
    client = McpHttp(url)
    info = client.init()
    print("INIT OK:", (info or {}).get("serverInfo"))
    tools = client.request("tools/list", {})
    names = [t["name"] for t in (tools or {}).get("tools", [])]
    print(f"TOOLS ({len(names)}): {', '.join(names[:10])}")
    if tool:
        res = client.request("tools/call", {"name": tool, "arguments": args})
        print("CALL", json.dumps(res)[:600])
    print("SMOKE PASS")


if __name__ == "__main__":
    main()