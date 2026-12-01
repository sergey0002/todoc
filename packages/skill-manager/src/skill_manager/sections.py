"""Section metadata of a standalone vault: a lenient subset of ``.config.json``.

Every folder under the vault root (the root itself excluded) may hold a
``.config.json`` object. The standalone reader takes ``title``,
``description``, ``order`` (an int), ``aliases`` (a ``|``-separated string or a
list of strings) and ``tags`` (a list of strings). It never fails: unreadable
or non-object JSON skips the folder, and a field of the wrong type is ignored.
Dot directories (``.skill-manager/`` included) are neither read nor walked,
and symlinked folders are not followed. A host with its own validation of
these files builds :class:`SectionMeta` itself.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from skill_manager.model import SectionMeta

CONFIG_NAME = ".config.json"


def _folders(root: Path) -> list[Path]:
    found: list[Path] = []
    stack = [root]
    while stack:
        current = stack.pop()
        for entry in sorted(os.scandir(current), key=lambda e: e.name):
            if entry.name.startswith(".") or not entry.is_dir(follow_symlinks=False):
                continue
            found.append(Path(entry.path))
            stack.append(Path(entry.path))
    return sorted(found, key=lambda p: p.relative_to(root).as_posix())


def _strings(value: Any) -> tuple[str, ...]:
    if isinstance(value, str):
        value = value.split("|")
    if not isinstance(value, list):
        return ()
    items = [item.strip() for item in value if isinstance(item, str) and item.strip()]
    return tuple(dict.fromkeys(items))


def _meta(rel: str, value: dict[str, Any]) -> SectionMeta:
    order = value.get("order")
    tags = value.get("tags")
    return SectionMeta(
        path=rel,
        title=value["title"] if isinstance(value.get("title"), str) else "",
        description=value["description"] if isinstance(value.get("description"), str) else "",
        order=order if isinstance(order, int) and not isinstance(order, bool) else None,
        aliases=_strings(value.get("aliases")),
        tags=_strings(tags) if isinstance(tags, list) else (),
    )


def load_section_meta(vault_root: Path) -> dict[str, SectionMeta]:
    """``{section path: SectionMeta}`` for every folder with a usable ``.config.json``."""
    if not vault_root.is_dir():
        return {}
    sections: dict[str, SectionMeta] = {}
    for folder in _folders(vault_root):
        config = folder / CONFIG_NAME
        if not config.is_file():
            continue
        try:
            value = json.loads(config.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            continue
        if isinstance(value, dict):
            rel = folder.relative_to(vault_root).as_posix()
            sections[rel] = _meta(rel, value)
    return sections
