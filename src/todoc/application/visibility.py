"""Disabled items in todoc selections (plan toggleable-rules §4).

An item is disabled by one of the existing marks — todoc stores none of them itself:

- ``mute`` — a ``!``-segment anywhere in its path (the skills-vault mute);
- ``folder`` — ``"enabled": false`` in the ``.config.json`` of the folder or a folder above;
- ``profile`` — the skill-manager profile disables the skill without role/target narrowing;
- ``field`` — the record type names a ``toggle_field`` and the record sets it to ``false``.

Selections hide disabled items by default (``hide``), show them marked with
``--include-disabled`` (``include``) or show only them with ``--disabled-only``
(``only``). Direct reads are not filtered; they report the mark. The module is pure:
callers gather the marks, it answers "disabled, and why".
"""
from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any, Callable, Iterable, Mapping

DISABLED_MODES = ("hide", "include", "only")
TOGGLE_FIELD = "toggle_field"


def disabled_mode(include_disabled: bool, disabled_only: bool) -> str:
    """Mode of the two selection flags (the caller rejects both together)."""
    return "only" if disabled_only else "include" if include_disabled else "hide"


def _inside(rel_path: str, folders: Iterable[str]) -> bool:
    return any(rel_path == folder or rel_path.startswith(folder + "/") for folder in folders)


def disabled_reason_for_path(rel_path: str, *, disabled_folders: Iterable[str] = (),
                             disabled_skill_dirs: Iterable[str] = ()) -> str | None:
    """``mute``, ``folder``, ``profile`` or ``None`` for a DATA_ROOT-relative path."""
    if any(part.startswith("!") for part in PurePosixPath(rel_path).parts):
        return "mute"
    if _inside(rel_path, disabled_folders):
        return "folder"
    if _inside(rel_path, disabled_skill_dirs):
        return "profile"
    return None


def disabled_reason_for_record(record: Mapping[str, Any], descriptor: Mapping[str, Any] | None,
                               **path_args: Iterable[str]) -> str | None:
    """Path marks first, then ``field`` when the type's ``toggle_field`` is ``false``."""
    reason = disabled_reason_for_path(str(record.get("path", "")), **path_args)
    if reason is not None:
        return reason
    name = (descriptor or {}).get(TOGGLE_FIELD)
    data = record.get("data")
    if isinstance(name, str) and isinstance(data, Mapping) and data.get(name) is False:
        return "field"
    return None


def disabled_folders(folder_configs: Mapping[str, Any]) -> set[str]:
    """Folders whose passport says ``"enabled": false``."""
    return {path for path, config in folder_configs.items() if config.enabled is False}


def select(items: Iterable[dict[str, Any]], mode: str,
           reason_of: Callable[[dict[str, Any]], str | None]) -> tuple[list[dict[str, Any]], int]:
    """Items kept by ``mode`` and the number ``hide`` left out.

    Kept disabled items get ``disabled: true`` and ``disabled_by``; enabled items are
    returned unchanged, so their output does not move.
    """
    kept: list[dict[str, Any]] = []
    hidden = 0
    for item in items:
        reason = reason_of(item)
        if reason is None:
            if mode != "only":
                kept.append(item)
        elif mode == "hide":
            hidden += 1
        else:
            kept.append({**item, "disabled": True, "disabled_by": reason})
    return kept, hidden
