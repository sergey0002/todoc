"""Secret redaction for everything that may leave ``out/``: feed, session.md, evidence."""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from session_mining.errors import MiningError

BUILTIN: tuple[tuple[str, str], ...] = (
    ("api-key", r"\bsk-[A-Za-z0-9_-]{16,}"),
    ("github-token", r"\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}"),
    ("aws-key", r"\bAKIA[0-9A-Z]{16}\b"),
    ("bearer", r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{8,}"),
    ("password", r"(?i)\b(?:password|passwd|pwd|secret|api_key|apikey|token)\s*[=:]\s*[^\s'\"]+"),
    ("email", r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    ("home", r"/home/[^/\s'\"]+|/Users/[^/\s'\"]+|[A-Za-z]:\\Users\\[^\\\s'\"]+"),
)


class Redactor:
    def __init__(self, extra: Sequence[Any] = ()) -> None:
        rules = list(BUILTIN)
        for index, item in enumerate(extra):
            name, pattern = (str(item.get("name", f"custom-{index}")), str(item.get("pattern", ""))) \
                if isinstance(item, dict) else (f"custom-{index}", str(item))
            rules.append((name, pattern))
        self.rules: list[tuple[str, re.Pattern[str]]] = []
        for name, pattern in rules:
            if not pattern:
                raise MiningError("config.invalid", f"redact pattern {name!r} is empty.", kind="validation",
                                  hint="Remove it or give a regular expression in config.json redact.patterns.")
            try:
                self.rules.append((name, re.compile(pattern)))
            except re.error as exc:
                raise MiningError("config.invalid", f"redact pattern {name!r}: {exc}.", kind="validation",
                                  hint="Fix the regular expression in config.json redact.patterns.") from exc

    def __call__(self, text: str) -> str:
        for name, pattern in self.rules:
            text = pattern.sub(f"[redacted:{name}]", text)
        return text

    def deep(self, value: Any) -> Any:
        """Redact every string inside JSON-compatible data (keys stay as they are)."""
        if isinstance(value, str):
            return self(value)
        if isinstance(value, list):
            return [self.deep(item) for item in value]
        if isinstance(value, dict):
            return {key: self.deep(item) for key, item in value.items()}
        return value
