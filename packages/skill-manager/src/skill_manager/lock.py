"""Lock file of installed skills: ``<vault>/.skill-manager/lock.json``.

The lock is committed together with the vault. Each entry records where a
skill came from and the hash of every file at install or update time; those
hashes are the base of the three-way update (base, local, upstream).

Format::

    {"schema_version": 1,
     "skills": {"<skill folder relative to the vault>":
                {"source": {"kind": "local", "uri": "...", "subpath": "..."},
                 "files": {"<file relative to the skill>": "sha256:..."}}}}
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from skill_manager.errors import SkillError
from skill_manager.fsio import atomic_write
from skill_manager.scan import SERVICE_DIR

LOCK_NAME = "lock.json"
SCHEMA_VERSION = 1


@dataclass(frozen=True)
class LockEntry:
    path: str
    source: dict[str, str]
    files: dict[str, str]


def lock_path(vault_root: Path) -> Path:
    return vault_root / SERVICE_DIR / LOCK_NAME


def _invalid(path: Path, why: str) -> SkillError:
    return SkillError(f"Lock file is invalid ({why}): {path}", "skills.lock_invalid", "validation")


def _strings(value: Any) -> dict[str, str]:
    if not isinstance(value, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in value.items()):
        raise ValueError("expected a map of strings")
    return dict(value)


def read_lock(vault_root: Path) -> dict[str, LockEntry]:
    """Entries keyed by skill folder; a missing lock file is an empty lock."""
    path = lock_path(vault_root)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise _invalid(path, "not readable JSON") from exc
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION \
            or not isinstance(data.get("skills"), dict):
        raise _invalid(path, f"expected schema_version {SCHEMA_VERSION} and a skills map")
    entries: dict[str, LockEntry] = {}
    for key, raw in data["skills"].items():
        try:
            if not isinstance(raw, dict):
                raise ValueError("entry is not an object")
            entries[key] = LockEntry(path=key, source=_strings(raw.get("source")), files=_strings(raw.get("files")))
        except ValueError as exc:
            raise _invalid(path, f"entry {key!r}: {exc}") from exc
    return entries


def write_lock(vault_root: Path, entries: Mapping[str, LockEntry]) -> None:
    """Write the whole lock atomically with sorted keys (a stable, reviewable diff)."""
    payload = {"schema_version": SCHEMA_VERSION,
               "skills": {key: {"source": entry.source, "files": entry.files} for key, entry in entries.items()}}
    text = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    atomic_write(lock_path(vault_root), text.encode("utf-8"))
