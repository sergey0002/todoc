"""Lock file of installed skills: ``<vault>/.skill-manager/lock.json``.

The lock is committed together with the vault. Each entry records where a
skill came from and the hash of every file at install or update time; those
hashes are the base of the three-way update (base, local, upstream).

Format::

    {"schema_version": 1,
     "skills": {"<skill folder relative to the vault>":
                {"source": {"kind": "local", "uri": "...", "subpath": "..."},
                 "files": {"<file relative to the skill>": "sha256:..."}}},
     "mounts": {"<target>": {...}}}

``mounts`` (optional) belongs to :mod:`skill_manager.project`: what was
projected into each harness, with the hash of every written file. Both
writers keep the other section untouched.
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
    #: scanner summaries of the recorded files (``scanner``, ``version``, ``verdict``, ``max_severity``, ``findings``)
    scans: tuple[dict[str, Any], ...] = ()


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
            scans = raw.get("scans", [])
            if not isinstance(scans, list) or not all(isinstance(scan, dict) for scan in scans):
                raise ValueError("scans must be a list of objects")
            entries[key] = LockEntry(path=key, source=_strings(raw.get("source")), files=_strings(raw.get("files")),
                                     scans=tuple(scans))
        except ValueError as exc:
            raise _invalid(path, f"entry {key!r}: {exc}") from exc
    return entries


def _raw(vault_root: Path) -> dict[str, Any]:
    path = lock_path(vault_root)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise _invalid(path, "not readable JSON") from exc
    if not isinstance(data, dict):
        raise _invalid(path, "expected an object")
    return data


def _write_raw(vault_root: Path, data: Mapping[str, Any]) -> None:
    payload = {"schema_version": SCHEMA_VERSION, "skills": data.get("skills", {})}
    if data.get("mounts"):
        payload["mounts"] = data["mounts"]
    text = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    atomic_write(lock_path(vault_root), text.encode("utf-8"))


def write_lock(vault_root: Path, entries: Mapping[str, LockEntry]) -> None:
    """Write the skills section atomically with sorted keys (a stable, reviewable diff); mounts are kept."""
    data = _raw(vault_root)
    data["skills"] = {key: {"source": entry.source, "files": entry.files,
                            **({"scans": list(entry.scans)} if entry.scans else {})} for key, entry in entries.items()}
    _write_raw(vault_root, data)


def read_mounts(vault_root: Path) -> dict[str, Any]:
    """The ``mounts`` section (``{}`` when absent); the project module validates its shape."""
    read_lock(vault_root)  # the whole file must be a valid lock
    mounts = _raw(vault_root).get("mounts", {})
    if not isinstance(mounts, dict):
        raise _invalid(lock_path(vault_root), "mounts is not an object")
    return mounts


def write_mounts(vault_root: Path, mounts: Mapping[str, Any]) -> None:
    """Replace the ``mounts`` section; the skills section is kept."""
    data = _raw(vault_root)
    data["mounts"] = dict(mounts)
    _write_raw(vault_root, data)
