"""Install a dispatcher package into a platform skills directory.

``attach`` copies exactly the package a consumer hands over (for todoc: its
dispatcher skill) into ``<to_dir>/<name>``; vault skills are never mounted
into a platform. Substitutions (e.g. ``{ROOT}`` → data root) apply to
``SKILL.md`` files only, which are read as text with newlines normalized to
LF; every other file is copied byte for byte.

The plan is pure. ``apply_attach`` re-checks every target: an existing file
must still have the planned hash (``write.hash_mismatch``), a new file is
created exclusively (a file that appeared meanwhile is ``attach.exists``).
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from skill_manager.errors import SkillError
from skill_manager.fsio import atomic_write
from skill_manager.hashing import canonical_hash, file_hash
from skill_manager.paths import within


@dataclass(frozen=True)
class AttachPlan:
    dest: Path
    #: rel → (bytes to write, hash of the target before writing or None for a new file)
    files: dict[str, tuple[bytes, str | None]]
    #: [{"path", "source_hash", "expected_hash"}] in path order
    manifest: list[dict[str, Any]]
    plan_hash: str


def _outside(rel: str) -> SkillError:
    return SkillError(f"Target is outside the dispatcher directory: {rel}", "access.outside_data_root", "access")


def _content(source: Path, substitutions: Mapping[str, str]) -> bytes:
    if source.name != "SKILL.md":
        return source.read_bytes()
    try:
        text = source.read_bytes().decode("utf-8")
    except UnicodeError as exc:
        raise SkillError(f"Could not read source: {source}", "file.unreadable", "incomplete") from exc
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    for marker, value in substitutions.items():
        text = text.replace(marker, value)
    return text.encode("utf-8")


def plan_attach(package_dir: Path, to_dir: Path, *, name: str,
                substitutions: Mapping[str, str] | None = None, force: bool = False) -> AttachPlan:
    """Plan the install of ``package_dir`` as ``to_dir/name`` (nothing is written)."""
    if not (package_dir / "SKILL.md").is_file():
        raise SkillError(f"Пакет не найден: {package_dir}/SKILL.md", "skills.not_found")
    if name in ("", ".", "..") or "/" in name or "\\" in name:
        raise _outside(name)
    dest = Path(to_dir).resolve() / name
    if dest.is_symlink() or (dest.exists() and not force):
        raise SkillError(f"{dest} уже существует; обновление — с --force.", "attach.exists", "conflict")
    files: dict[str, tuple[bytes, str | None]] = {}
    manifest: list[dict[str, Any]] = []
    for source in sorted(package_dir.rglob("*")):
        rel = source.relative_to(package_dir).as_posix()
        if source.is_symlink():
            raise SkillError(f"Package contains a symlink: {source}", "access.outside_data_root", "access")
        if not source.is_file():
            continue
        target = dest / rel
        if target.is_symlink() or not within(dest, target):
            raise _outside(rel)
        content = _content(source, substitutions or {})
        before = file_hash(target) if target.is_file() else None
        files[rel] = (content, before)
        manifest.append({"path": rel, "source_hash": "sha256:" + hashlib.sha256(content).hexdigest(),
                         "expected_hash": before})
    return AttachPlan(dest=dest, files=files, manifest=manifest,
                      plan_hash=canonical_hash([str(dest), manifest]))


def apply_attach(plan: AttachPlan, *, force: bool = False) -> None:
    """Write by the plan; targets must not have changed since planning."""
    dest = plan.dest
    try:
        dest.mkdir(parents=True, exist_ok=force)
    except FileExistsError as exc:
        raise SkillError(f"{dest} уже существует; обновление — с --force.", "attach.exists", "conflict") from exc
    for rel, (content, expected) in plan.files.items():
        target = dest / rel
        if target.is_symlink() or not within(dest, target):
            raise _outside(rel)
        if expected is not None and (not target.is_file() or file_hash(target) != expected):
            raise SkillError(f"Dispatcher target changed: {target}", "write.hash_mismatch", "conflict")
        try:
            atomic_write(target, content, exclusive=expected is None)
        except FileExistsError as exc:
            raise SkillError(f"Dispatcher target already exists: {target}", "attach.exists", "conflict") from exc
