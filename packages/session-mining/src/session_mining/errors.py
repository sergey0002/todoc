"""Machine-readable failures with stable codes and exit statuses."""

from __future__ import annotations

from typing import Literal

Kind = Literal["operation", "usage", "validation", "access", "conflict"]

EXIT_CODES: dict[str, int] = {
    "operation": 1,
    "usage": 2,
    "validation": 3,
    "access": 4,
    "conflict": 5,
}


class MiningError(Exception):
    """A failed operation; ``code`` is stable API (see README, «Codes»)."""

    def __init__(self, code: str, message: str, *, kind: Kind = "operation", hint: str = "",
                 details: dict[str, object] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.kind = kind
        self.hint = hint
        self.details = details or {}

    @property
    def exit_code(self) -> int:
        return EXIT_CODES[self.kind]

    def diagnostic(self) -> dict[str, object]:
        diag: dict[str, object] = {"code": self.code, "severity": "error", "message": self.message}
        if self.hint:
            diag["hint"] = self.hint
        if self.details:
            diag["details"] = self.details
        return diag
