"""Public Python Agent API types for :mod:`todoc.sdk` (Stage 17, PTC standard).

All types are plain dataclasses and typing constructs; nothing here imports the
CLI. This module is the stable contract agents compile against.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

T = TypeVar("T")


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def plan_digest(plan: "BatchPlan") -> str:
    """Deterministic digest of a plan: same operations in the same order → same hash."""
    payload = [
        {
            "op": op.op,
            "target": op.target,
            "payload": op.payload,
        }
        for op in plan.operations
    ]
    return "sha256:" + hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()


class TodocSDKError(Exception):
    """Structured error raised by the Python Agent API.

    ``code`` is a machine-readable slug (e.g. ``"record.duplicate_id"``),
    ``exit_code`` mirrors the CLI exit code so agents can map one rule to both,
    ``path`` is the offending corpus path when known, and ``suggested_fixes``
    mirrors the diagnostic convention used across todoc.
    """

    def __init__(
        self,
        code: str,
        message: str,
        *,
        exit_code: int = 1,
        path: str | None = None,
        fix_hint: str | None = None,
        suggested_fixes: list[str] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.exit_code = exit_code
        self.path = path
        self.fix_hint = fix_hint
        self.suggested_fixes = list(suggested_fixes or [])

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": str(self),
            "exit_code": self.exit_code,
            "path": self.path,
            "fix_hint": self.fix_hint,
            "suggested_fixes": self.suggested_fixes,
        }


@dataclass(frozen=True)
class Page(Generic[T]):
    """One page of results with cursor pagination.

    ``items`` is only the requested page; ``total`` describes the whole result
    set; ``next_cursor`` is ``None`` when no more pages follow.
    """

    items: list[T]
    total: int
    truncated: bool
    next_cursor: int | None

    def has_more(self) -> bool:
        return self.truncated and self.next_cursor is not None


@dataclass(frozen=True)
class DocDetail:
    """Document detail: the summary row plus parsed projection fields."""

    document: dict[str, Any]
    detail: dict[str, Any] = field(default_factory=dict)

    def field(self, key: str, default: Any = None) -> Any:
        return self.detail.get(key, default)


@dataclass(frozen=True)
class PlanOperation:
    """One operation in a batch plan.

    ``op``: ``"create_document"`` | ``"create_record"`` | ``"edit_document"`` |
    ``"move_document"`` | ``"patch_metadata"``. ``target`` is the corpus path or
    record id. ``payload`` is the full structured input (no temp files).
    """

    op: str
    target: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class BatchPlan:
    """Deterministic batch plan: preview → apply with CAS, one index rebuild."""

    operations: list[PlanOperation]

    @property
    def digest(self) -> str:
        return plan_digest(self)

    @property
    def is_empty(self) -> bool:
        return not self.operations

    def to_dict(self) -> dict[str, Any]:
        return {
            "operations": [
                {"op": op.op, "target": op.target, "payload": op.payload}
                for op in self.operations
            ],
            "digest": self.digest,
        }


@dataclass(frozen=True)
class ApplyResult:
    """Outcome of an applied batch plan."""

    plan_digest: str
    applied: int
    skipped: list[str]
    generation_id: str | None
    corpus_digest: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "plan_digest": self.plan_digest,
            "applied": self.applied,
            "skipped": list(self.skipped),
            "generation_id": self.generation_id,
            "corpus_digest": self.corpus_digest,
        }
