"""Import skills into a vault section: preview first, never overwrite, adopt, update.

Without ``update`` the behaviour is the host ``skills import`` word for word:
only folders with ``SKILL.md`` are copied (package wrapping such as
``hooks/`` is left behind), an existing non-empty target is skipped, and when
every target exists the plan fails with ``skills.path_exists``.

``update=True`` patches installed skills instead of overwriting them. For
every file it compares three hashes: ``base`` (lock file), ``local`` (target)
and ``upstream`` (source):

* ``local == base`` and ``upstream != base`` → ``add`` / ``modify`` (or
  ``delete`` when the file left the source, only with ``prune``; otherwise the
  file stays and is reported as ``extra_file``);
* ``local != base`` and ``upstream == base`` → local edit, kept (``local_edit``);
* both changed and different → conflict, the file is never touched;
* a skill without a lock entry is skipped (``no_lock_entry``): adopt it first.

Every reported path (``imported``, ``skipped``, ``manifest``, lock keys) is
relative to the vault; a host prefixes it with its own root.

A plan is pure: it reads files and writes nothing. ``apply_install`` writes by
the plan, verifies every hash it relies on and records the lock.
"""

from __future__ import annotations

import shutil
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Literal

from skill_manager.errors import SkillError
from skill_manager.frontmatter import parse_front_matter as _parse_front_matter
from skill_manager.fsio import atomic_write
from skill_manager.hashing import canonical_hash, file_hash
from skill_manager.lock import LockEntry, read_lock, write_lock
from skill_manager.model import Diagnostic, FrontMatterParser, IgnorePredicate
from skill_manager.paths import within
from skill_manager.scan import check_duplicates, effective_name, scan_vault

Op = Literal["add", "modify", "delete"]


@dataclass(frozen=True)
class FileOp:
    op: Op
    path: str
    source_hash: str | None
    expected_hash: str | None


@dataclass(frozen=True)
class InstallPlan:
    src: Path
    section_root: Path
    vault_root: Path
    imported: list[dict[str, str]]
    adopted: list[str]
    skipped: list[dict[str, str]]
    targets: list[tuple[Path, Path]]
    manifest: list[dict[str, Any]]
    updates: dict[str, list[FileOp]]
    conflicts: dict[str, list[str]]
    plan_hash: str
    #: skill name → (source folder, target folder) of skills with updates or conflicts
    update_dirs: dict[str, tuple[Path, Path]] = field(default_factory=dict)
    #: lock entries to record on apply (imported, adopted and updated skills)
    lock_entries: dict[str, LockEntry] = field(default_factory=dict)
    #: lock key → folder whose files the entry records (the source; the vault folder for --adopt)
    scan_dirs: dict[str, Path] = field(default_factory=dict)
    #: lock key → scanner summaries to record on apply (attached by the caller after ``run_scanners``)
    scans: dict[str, list[dict[str, Any]]] = field(default_factory=dict)


def _rel(path: Path, base: Path) -> str:
    return path.relative_to(base).as_posix()


def _source_files(folder: Path) -> dict[str, Path]:
    """Regular files of a source skill folder; symlinks and special files are refused."""
    files: dict[str, Path] = {}
    for source in sorted(folder.rglob("*")):
        if source.is_symlink() or not within(folder, source):
            raise SkillError(f"Skill source contains a symlink: {source}", "access.outside_data_root", "access")
        if source.is_dir():
            continue
        if not source.is_file():
            raise SkillError(f"Unsupported skill source: {source}", "skills.unsupported_source", "access")
        files[_rel(source, folder)] = source
    return files


def _target_hashes(dest: Path) -> dict[str, str]:
    return {_rel(p, dest): file_hash(p) for p in sorted(dest.rglob("*")) if p.is_file() and not p.is_symlink()}


def git_rev(path: Path) -> str | None:
    """Commit of the git checkout that contains ``path``, read from ``.git`` without running git."""
    for folder in (path, *path.parents):
        git = folder / ".git"
        if git.is_file():  # a worktree or submodule: "gitdir: <path>"
            pointer = git.read_text(encoding="utf-8").strip()
            git = (folder / pointer.removeprefix("gitdir:").strip()).resolve()
        if not git.is_dir():
            continue
        try:
            head = (git / "HEAD").read_text(encoding="utf-8").strip()
            if not head.startswith("ref:"):
                return head or None
            ref = head.removeprefix("ref:").strip()
            loose = git / ref
            if loose.is_file():
                return loose.read_text(encoding="utf-8").strip()
            packed = git / "packed-refs"
            for line in packed.read_text(encoding="utf-8").splitlines() if packed.is_file() else []:
                sha, _, name = line.partition(" ")
                if name == ref:
                    return sha
        except (OSError, UnicodeError):
            return None
        return None
    return None


def _source_entry(src: Path, folder: Path) -> dict[str, str]:
    subpath = _rel(folder, src) if within(src, folder) else effective_name(folder.name)
    entry = {"kind": "local", "uri": str(src), "subpath": subpath}
    rev = git_rev(folder)
    if rev:
        entry["rev"] = rev
    return entry


def _three_way(name: str, rel: str, base: Mapping[str, str], local: Mapping[str, str],
               upstream: Mapping[str, str], *, prune: bool, skipped: list[dict[str, str]]
               ) -> tuple[list[FileOp], list[str], dict[str, str]]:
    """Operations, conflicting files and the new lock base of one installed skill."""
    ops: list[FileOp] = []
    conflicts: list[str] = []
    new_base = dict(base)
    for path in sorted(set(base) | set(local) | set(upstream)):
        b, here, up = base.get(path), local.get(path), upstream.get(path)
        if here == up:  # converged (or absent everywhere but in the base)
            if up is None:
                new_base.pop(path, None)
            else:
                new_base[path] = up
        elif here == b:
            if up is None:
                if prune:
                    ops.append(FileOp("delete", path, None, here))
                    new_base.pop(path, None)
                else:
                    skipped.append({"name": name, "path": rel, "reason": "extra_file", "file": path})
            else:
                ops.append(FileOp("add" if here is None else "modify", path, up, here))
                new_base[path] = up
        elif up == b:
            skipped.append({"name": name, "path": rel, "reason": "local_edit", "file": path})
        else:
            conflicts.append(path)
    return ops, conflicts, new_base


def plan_install(src: Path, section_root: Path, *, vault_root: Path | None = None, skill: str | None = None,
                 adopt: bool = False, update: bool = False, prune: bool = False) -> InstallPlan:
    """Plan an import of the skills under ``src`` into ``section_root`` (nothing is written).

    ``vault_root`` (default: ``section_root``) anchors the lock file, the
    manifest paths and the reported folders.
    """
    vault = vault_root if vault_root is not None else section_root
    src = src.resolve()
    if not src.is_dir():
        raise SkillError(f"Источник не найден: {src}", "skills.not_found")
    folders = [src] if (src / "SKILL.md").is_file() else sorted(p.parent for p in src.rglob("SKILL.md"))
    if skill:
        folders = [f for f in folders if effective_name(f.name) == skill]
        if adopt and not folders:
            folders = [section_root / skill]
    if not folders:
        raise SkillError(f"В {src} нет SKILL.md" + (f" (фильтр --skill {skill})" if skill else ""),
                         "skills.not_found")
    lock = read_lock(vault) if update or adopt else {}
    imported: list[dict[str, str]] = []
    adopted: list[str] = []
    skipped: list[dict[str, str]] = []
    targets: list[tuple[Path, Path]] = []
    manifest: list[dict[str, Any]] = []
    updates: dict[str, list[FileOp]] = {}
    conflicts: dict[str, list[str]] = {}
    update_dirs: dict[str, tuple[Path, Path]] = {}
    entries: dict[str, LockEntry] = {}
    scan_dirs: dict[str, Path] = {}
    for folder in folders:
        name = effective_name(folder.name)
        if adopt:
            dest = section_root / name
            if not within(section_root, dest):
                raise SkillError(f"Destination is outside the skill section: {dest}",
                                 "access.outside_data_root", "access")
            if not (dest / "SKILL.md").is_file():
                raise SkillError(f"Скил «{name}» не найден в vault: {_rel(dest, vault)}/SKILL.md. "
                                 f"Скопируй папку в vault и повтори --adopt.", "skills.not_found")
            adopted.append(name)
            entries[_rel(dest, vault)] = LockEntry(_rel(dest, vault), _source_entry(src, folder),
                                                   _target_hashes(dest))
            scan_dirs[_rel(dest, vault)] = dest
            continue
        dest = section_root / folder.name
        if dest.is_symlink() or not within(section_root, dest):
            raise SkillError(f"Destination is outside the skill section: {dest}", "access.outside_data_root", "access")
        rel = _rel(dest, vault)
        if (dest / "SKILL.md").exists() or (dest.exists() and any(dest.iterdir())):
            if not update:
                skipped.append({"name": name, "path": rel})
                continue
            entry = lock.get(rel)
            if entry is None:
                skipped.append({"name": name, "path": rel, "reason": "no_lock_entry"})
                continue
            upstream = {path: file_hash(source) for path, source in _source_files(folder).items()}
            ops, clashes, new_base = _three_way(name, rel, entry.files, _target_hashes(dest), upstream,
                                                prune=prune, skipped=skipped)
            if ops:
                updates[name] = ops
            if clashes:
                conflicts[name] = clashes
            if ops or clashes or new_base != entry.files:
                update_dirs[name] = (folder, dest)
                entries[rel] = LockEntry(rel, _source_entry(src, folder), new_base)
                scan_dirs[rel] = folder
            continue
        hashes = {path: file_hash(source) for path, source in _source_files(folder).items()}
        files = [{"path": path, "hash": digest, "mode": (folder / path).stat().st_mode}
                 for path, digest in hashes.items()]
        targets.append((folder, dest))
        manifest.append({"path": rel, "files": files})
        imported.append({"name": name, "path": rel})
        entries[rel] = LockEntry(rel, _source_entry(src, folder), hashes)
        scan_dirs[rel] = folder
    if skipped and not imported and not update:
        raise SkillError(f"Все цели существуют ({', '.join(s['name'] for s in skipped)}); "
                         f"перезапись запрещена (no-overwrite).", "skills.path_exists", "conflict")
    plan_hash = canonical_hash([str(src), manifest, adopted, skipped,
                                {name: [vars(op) for op in ops] for name, ops in updates.items()}, conflicts])
    return InstallPlan(src=src, section_root=section_root, vault_root=vault, imported=imported, adopted=adopted,
                       skipped=skipped, targets=targets, manifest=manifest, updates=updates, conflicts=conflicts,
                       plan_hash=plan_hash, update_dirs=update_dirs, lock_entries=entries, scan_dirs=scan_dirs)


def _current_hash(path: Path) -> str | None:
    return file_hash(path) if path.is_file() else None


def _verify_updates(plan: InstallPlan) -> None:
    """Every target still has the planned bytes and every source still matches the plan."""
    for name, ops in plan.updates.items():
        folder, dest = plan.update_dirs[name]
        for op in ops:
            if _current_hash(dest / op.path) != op.expected_hash:
                raise SkillError(f"Target changed after planning: {dest / op.path}", "write.hash_mismatch", "conflict")
            if op.source_hash is not None and _current_hash(folder / op.path) != op.source_hash:
                raise SkillError(f"Source changed after planning: {folder / op.path}",
                                 "write.hash_mismatch", "conflict")


def apply_install(plan: InstallPlan, *, force_conflicts: bool = False, record_lock: bool = True,
                  parse_front_matter: FrontMatterParser | None = None,
                  ignore: IgnorePredicate | None = None) -> list[Diagnostic]:
    """Write by the plan; return scanner findings of the installed and updated skills only.

    Conflicts stop the whole apply (``skills.update_conflict``) unless
    ``force_conflicts``; then the conflicting files are left untouched.
    ``record_lock=False`` writes no lock file (for hosts that keep it elsewhere).
    """
    if plan.conflicts and not force_conflicts:
        listed = "; ".join(f"{name}: {', '.join(files)}" for name, files in sorted(plan.conflicts.items()))
        raise SkillError(f"Изменено и локально, и в источнике — {listed}.", "skills.update_conflict", "conflict")
    _verify_updates(plan)
    for folder, dest in plan.targets:
        try:
            shutil.copytree(folder, dest)
        except FileExistsError as exc:
            raise SkillError(f"Skill already exists: {dest}", "skills.path_exists", "conflict") from exc
    for name, ops in plan.updates.items():
        folder, dest = plan.update_dirs[name]
        for op in ops:
            if op.op == "delete":
                (dest / op.path).unlink()
            else:
                atomic_write(dest / op.path, (folder / op.path).read_bytes())
    if record_lock and plan.lock_entries:
        recorded = {rel: replace(entry, scans=tuple(plan.scans[rel])) if rel in plan.scans else entry
                    for rel, entry in plan.lock_entries.items()}
        write_lock(plan.vault_root, {**read_lock(plan.vault_root), **recorded})
    return _installed_findings(plan, parse_front_matter=parse_front_matter, ignore=ignore)


def _installed_findings(plan: InstallPlan, *, parse_front_matter: FrontMatterParser | None,
                        ignore: IgnorePredicate | None) -> list[Diagnostic]:
    skills, diags = scan_vault(plan.vault_root, parse_front_matter=parse_front_matter, ignore=ignore)
    diags = [*diags, *check_duplicates(skills)]
    touched = {*(i["path"] for i in plan.imported),
               *(_rel(dest, plan.vault_root) for _folder, dest in plan.update_dirs.values())}
    return [d for d in diags if Path(str(d["path"])).parent.as_posix() in touched]


def _status(plan: InstallPlan, rel: str) -> tuple[str, list[str]]:
    if plan.conflicts:
        return "conflict", sorted({f for files in plan.conflicts.values() for f in files})
    pending = sorted({op.path for ops in plan.updates.values() for op in ops}
                     | {s["file"] for s in plan.skipped if s.get("reason") == "extra_file" and s["path"] == rel})
    if pending:
        return "update_available", pending
    edits = sorted(s["file"] for s in plan.skipped if s.get("reason") == "local_edit" and s["path"] == rel)
    if edits:
        return "local_edit", edits
    return "up_to_date", []


def check_updates(vault_root: Path, sources: Mapping[str, Path] | None = None) -> list[dict[str, Any]]:
    """Dry run of an update for every lock entry; writes nothing.

    ``sources`` overrides the source root per lock key. An unavailable source
    is reported as ``source_missing``, not raised.
    """
    report: list[dict[str, Any]] = []
    for rel, entry in sorted(read_lock(vault_root).items()):
        root = (sources or {}).get(rel) or Path(entry.source.get("uri", ""))
        folder = root / entry.source.get("subpath", ".")
        dest = vault_root / rel
        row: dict[str, Any] = {"skill": effective_name(dest.name), "path": rel, "version": _version(dest),
                               "rev": entry.source.get("rev")}
        if not (folder / "SKILL.md").is_file() or not dest.is_dir():
            report.append({**row, "status": "source_missing", "files": []})
            continue
        plan = _plan_one(folder, dest, vault_root, entry)
        status, files = _status(plan, rel)
        report.append({**row, "status": status, "files": files})
    return report


def _version(dest: Path) -> str | None:
    """``metadata.version`` of an installed skill (Agent Skills: a string), if readable."""
    try:
        front = _parse_front_matter((dest / "SKILL.md").read_bytes().decode("utf-8"))
    except (OSError, UnicodeError):
        return None
    metadata = front.get("metadata")
    version = metadata.get("version") if isinstance(metadata, dict) else None
    return version if isinstance(version, str) else None


def _plan_one(folder: Path, dest: Path, vault_root: Path, entry: LockEntry) -> InstallPlan:
    """Update plan of one installed skill whose source folder may be named differently."""
    upstream = {path: file_hash(source) for path, source in _source_files(folder).items()}
    rel = _rel(dest, vault_root)
    skipped: list[dict[str, str]] = []
    name = effective_name(dest.name)
    ops, clashes, new_base = _three_way(name, rel, entry.files, _target_hashes(dest), upstream,
                                        prune=False, skipped=skipped)
    return InstallPlan(src=folder, section_root=dest.parent, vault_root=vault_root, imported=[], adopted=[],
                       skipped=skipped, targets=[], manifest=[], updates={name: ops} if ops else {},
                       conflicts={name: clashes} if clashes else {}, plan_hash="",
                       update_dirs={name: (folder, dest)},
                       lock_entries={rel: LockEntry(rel, entry.source, new_base)})
