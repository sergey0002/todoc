"""Resolve progressive help from the bundled catalog."""

from functools import lru_cache
from importlib.resources import files
import json
from typing import Any


@lru_cache(maxsize=1)
def _catalog() -> dict[str, str | dict[str, Any]]:
    source = files("todoc").joinpath("data", "guidance", "ru.json")
    return json.loads(source.read_text(encoding="utf-8"))


def guidance_for(diagnostics: list[dict[str, Any]], *, codes: tuple[str, ...] = ()) -> dict[str, Any]:
    """Resolve errors or explicit successful situations without inventing diagnostics."""
    errors = [d["code"] for d in diagnostics if d["severity"] == "error"]
    requested = list(dict.fromkeys([*errors, *codes]))
    if not requested:
        return {"profile": "ru", "mode": "compact", "items": []}
    catalog = _catalog()
    items = []
    for code in requested:
        guidance = catalog.get(code, catalog["usage.error"])
        if isinstance(guidance, str):
            guidance = {"hint": guidance, "skills": [], "docs": []}
        items.append({"code": code, **guidance})
    return {"profile": "ru", "mode": "on_error" if errors else "compact", "items": items}
