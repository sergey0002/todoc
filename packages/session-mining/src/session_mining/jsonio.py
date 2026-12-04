"""Deterministic JSON and text helpers: same input, same bytes."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from skill_manager import atomic_write, canonical_hash

__all__ = ["atomic_write", "canonical_hash", "digest", "dumps", "dumps_lines", "load_json", "load_lines"]


def dumps(value: Any) -> str:
    """Canonical pretty JSON with a trailing newline."""
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def dumps_lines(rows: Iterable[Mapping[str, Any]]) -> str:
    """JSON Lines with sorted keys."""
    return "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_lines(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def digest(text: str, size: int = 16) -> str:
    """Short sha256 hex prefix of ``text``."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:size]
