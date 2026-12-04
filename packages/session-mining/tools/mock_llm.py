"""Scripted OpenAI-compatible model for field runs of a real harness (Kilo Code) without a paid model.

Usage::

    python tools/mock_llm.py 8765 tools/mock_llm_script.json [requests.log]

Each chat request with tools answers with the script step number «assistant messages so far»; a
step is ``{"text": "...", "tools": [{"name": "bash", "args": {...}}]}``. Requests without tools
(title generation) get a fixed title. Usage reports ``1200 + 100·n`` prompt and 40 completion
tokens so harness token counters are predictable. Point the harness at it with
``tools/kilo-mock.json`` (provider ``mock``, model ``m1``). Not part of the package.
"""

from __future__ import annotations

import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

PORT = int(sys.argv[1])
with open(sys.argv[2], encoding="utf-8") as handle:
    SCRIPT: list[dict[str, Any]] = json.load(handle)
LOG = open(sys.argv[3] if len(sys.argv) > 3 else "/dev/null", "a", encoding="utf-8")  # noqa: SIM115


def chunk(delta: dict[str, Any], finish: str | None = None) -> dict[str, Any]:
    return {"id": "c1", "object": "chat.completion.chunk", "created": int(time.time()), "model": "m1",
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args: Any) -> None:
        pass

    def do_GET(self) -> None:  # noqa: N802
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"data": [{"id": "m1", "object": "model"}]}).encode())

    def do_POST(self) -> None:  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        messages = body.get("messages", [])
        n = sum(1 for m in messages if m.get("role") == "assistant")
        tools = [t["function"]["name"] for t in body.get("tools", [])]
        LOG.write(json.dumps({"path": self.path, "n_assistant": n, "tools": tools}) + "\n")
        LOG.flush()
        step = SCRIPT[min(n, len(SCRIPT) - 1)] if tools else {"text": "Тестовая сессия разбора"}
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        out = []
        if step.get("text"):
            out.append(chunk({"role": "assistant", "content": step["text"]}))
        for i, call in enumerate(step.get("tools", [])):
            out.append(chunk({"role": "assistant", "tool_calls": [{
                "index": i, "id": f"call_{n}_{i}", "type": "function",
                "function": {"name": call["name"], "arguments": json.dumps(call["args"])}}]}))
        out.append(chunk({}, "tool_calls" if step.get("tools") else "stop"))
        out.append({"id": "c1", "object": "chat.completion.chunk", "created": 0, "model": "m1", "choices": [],
                    "usage": {"prompt_tokens": 1200 + 100 * n, "completion_tokens": 40,
                              "total_tokens": 1240 + 100 * n}})
        for item in out:
            self.wfile.write(b"data: " + json.dumps(item).encode() + b"\n\n")
        self.wfile.write(b"data: [DONE]\n\n")


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
