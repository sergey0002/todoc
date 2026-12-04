"""Transcripts pasted on standard input: the formats of :mod:`.file`."""

from __future__ import annotations

import sys

from session_mining.drivers.base import RawSession, SessionRef
from session_mining.drivers.file import parse_text
from session_mining.errors import MiningError


class StdinDriver:
    name = "stdin"

    def location(self) -> str:
        return "-"

    def available(self) -> bool:
        return True

    def store_version(self) -> str | None:
        return None

    def count(self) -> int | None:
        return None

    def find_ids(self, needle: str, *, limit: int = 50, cwd: str | None = None) -> list[SessionRef]:
        raise MiningError("driver.find_unsupported", "The stdin driver has no store to search.", kind="usage",
                          hint="Search a harness store, e.g. --driver kilo.")

    def read(self, session_id: str = "-", *, with_children: bool = False) -> RawSession:
        return parse_text(sys.stdin.read(), driver="stdin")
