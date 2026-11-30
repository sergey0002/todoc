"""Errors of the package: a stable situation ``code`` plus a ``kind`` mapped to an exit code.

Codes match the host CLI codes (``skills.not_found``, ``skills.path_exists``, ...),
so a consumer re-raises them without a translation table.
"""

from __future__ import annotations

from typing import Literal

Kind = Literal["operation", "usage", "validation", "access", "conflict", "incomplete"]

EXIT_CODES: dict[str, int] = {
    "operation": 1,
    "usage": 2,
    "validation": 3,
    "access": 4,
    "conflict": 5,
    "incomplete": 6,
}


class SkillError(Exception):
    """A failed operation with a machine-readable ``code``."""

    def __init__(self, message: str, code: str, kind: Kind = "operation") -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.kind: Kind = kind

    @property
    def exit_code(self) -> int:
        return EXIT_CODES[self.kind]
