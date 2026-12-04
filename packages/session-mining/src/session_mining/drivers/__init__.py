"""Session drivers: each reads one harness store into the raw session shape of :mod:`.base`."""

from __future__ import annotations

from typing import Any

from session_mining.drivers.base import RawSession, SessionDriver, SessionRef
from session_mining.drivers.file import FileDriver, parse_text
from session_mining.drivers.kilo import KiloDriver
from session_mining.drivers.stdin import StdinDriver
from session_mining.errors import MiningError

__all__ = ["DRIVERS", "FileDriver", "KiloDriver", "RawSession", "SessionDriver", "SessionRef", "StdinDriver",
           "get_driver", "parse_text"]

DRIVERS = ("kilo", "file", "stdin")


def get_driver(name: str, config: dict[str, Any]) -> SessionDriver:
    if name == "kilo":
        return KiloDriver(config)
    if name == "file":
        return FileDriver()
    if name == "stdin":
        return StdinDriver()
    raise MiningError("driver.unknown", f"Unknown driver {name!r}.", kind="usage",
                      hint=f"Known drivers: {', '.join(DRIVERS)}.")
