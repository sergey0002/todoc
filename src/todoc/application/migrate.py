"""``todoc project migrate-flat``: one transactional move of a flat dataset into ``projects/``.

Plan multi-project-workspace, task 17 (§4.1 A, G, L, decision P 2026-11-30).
The migration is a **batch**, never a loop of single ``docs move`` calls:

* one old→new map of every scanned file, nested ``.config.json`` and folder;
* one rewrite pass over the corpus against that map, from the original bytes
  (a link is rewritten at most once);
* one preflight: target conflicts and virtual validation of the whole
  post-migration corpus before the first write;
* one ``commit_sources`` event with shared rollback, one index publication;
* preview and apply bound by ``plan_hash`` over the full read-set (every
  path with its before/after digest), so apply needs ``--if-hash``.

Rewrites are forced edits (§4.1 G) and stay minimal:

* relative Markdown links whose relative form changes (links inside one
  project keep their bytes; only links across a ``core``/``<into>`` split or
  into a relocated vault change);
* string metadata values equal to a moved path or ``doc:<path>`` (front
  matter, JSON records, delta ``target``, folder configs) — JSON is
  re-serialized only when such a value changes; owned records (work queues)
  keep their bytes and are reported;
* ``derived_from`` anchors follow the map; a hash fresh before is
  re-anchored to the rewritten target, a stale one stays stale.

Wikilinks keep their text: they resolve by basename and task 16 narrowing
never turns a unique short link into a broken one. Record ids are kept
(namespacing applies to new records only). ``.todoc/``, the root
``.config.json`` and ``.todocignore`` stay at the root; files excluded by
``.todocignore`` are not data and are reported as ``skipped``.
"""
from __future__ import annotations

import hashlib
import json
import os
import posixpath
import re
import uuid
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from todoc.application.placement import blocking_errors
from todoc.adapters.filesystem.ignore import IgnoreMatcher, _parse_ignore_file
from todoc.adapters.filesystem.locks import directory_lock
from todoc.adapters.filesystem.scanner import FORMAT_BY_SUFFIX, HARD_EXCLUDE_DIRS, ScannedFile, ScannedFolder
from todoc.adapters.formats.markdown import editable_link_spans, parse_markdown, resolve_link_target
from todoc.application.move_rewrite import write_attributes
from todoc.application.paging import selection_key
from todoc.application.project_admin import _home_markdown
from todoc.application.project_scope import dataset_layout
from todoc.application.source_commit import SourceChange, commit_sources, publish_sources
from todoc.application.staleness import format_anchor, fragment_hash_text, parse_anchor
from todoc.application.write import bump_front_matter_updated
from todoc.application.write_guard import guard_source_changes, semantic_entity_type
from todoc.domain.projects import CORE_PROJECT, PROJECTS_DIR, is_valid_slug
from todoc.errors import AccessError, ConflictError, ValidationError

if TYPE_CHECKING:
    from todoc.service import DatasetContext

#: Shared sections that ``--extract-core`` moves to ``projects/core/`` (decision P).
CORE_SECTIONS: tuple[str, ...] = ("harness", "guides", "glossary", "constitution")
#: Flat agent-facing folders relocated into the project ``harness/`` layer (task 15 vault).
HARNESS_SECTIONS: dict[str, str] = {"skills": "harness/skills", "skill": "harness/skill"}
CONFIG_NAMES: tuple[str, ...] = (".config.json", ".todoc.json")
ROOT_CONFIG = ".config.json"
ROOT_IGNORE = ".todocignore"
#: DATA_ROOT entries that never move: the engine state and root control files.
ROOT_KEEP = frozenset({".todoc", ".git", ROOT_CONFIG, ROOT_IGNORE, ".todoc.json"})
MOVES_SHOWN = 100
_DELTA_RE = re.compile(r"^(?P<change>(?:.*/)?changes/(?:archive/)?[^/]+)/deltas/[^/]+\.md$")
_CLOSED_CHANGE = frozenset({"applied", "archived"})


@dataclass(frozen=True)
class MigrationPlan:
    into: str
    extract_core: bool
    moves: tuple[tuple[str, str], ...]
    created: tuple[str, ...]
    changes: tuple[SourceChange, ...]
    old_dirs: tuple[str, ...]
    counts: dict[str, int]
    skipped: tuple[dict[str, Any], ...]
    warnings: tuple[dict[str, Any], ...]
    plan_hash: str

    def report(self) -> dict[str, Any]:
        sections = {top: target_path(top, self.into, self.extract_core)
                    for top in sorted({old.split("/", 1)[0] for old, _new in self.moves if "/" in old})}
        report: dict[str, Any] = {
            "into": self.into, "extract_core": self.extract_core, "moves_total": len(self.moves),
            "moves": [{"from": old, "to": new} for old, new in self.moves[:MOVES_SHOWN]],
            "moves_truncated": len(self.moves) > MOVES_SHOWN, "sections": sections,
            "created": list(self.created), "rewritten_links": self.counts["links"],
            "rewritten": dict(self.counts), "skipped": list(self.skipped), "warnings": list(self.warnings),
            "plan_hash": self.plan_hash,
        }
        if self.extract_core:
            report["core_convention"] = (
                "projects/core/ holds only shared harness/, guides/, glossary/, constitution/; "
                "it is visible to every project. Keep application and engine work in its own project "
                f"(here projects/{self.into}/).")
        return report


def target_path(rel: str, into: str, extract_core: bool) -> str:
    """Where ``rel`` lands: shared sections → ``core`` (with ``--extract-core``), the rest → ``into``."""
    top, _, rest = rel.partition("/")
    shared = top in CORE_SECTIONS or top in HARNESS_SECTIONS
    owner = CORE_PROJECT if extract_core and shared else into
    base = HARNESS_SECTIONS.get(top, top)
    return f"{PROJECTS_DIR}/{owner}/{base}" + (f"/{rest}" if rest else "")


def _digest(data: bytes | None) -> str | None:
    return None if data is None else hashlib.sha256(data).hexdigest()


def _replace_values(value: Any, mapping: dict[str, str]) -> Any:
    """Exact string values naming a moved path or ``doc:<path>`` follow the map."""
    if isinstance(value, str):
        if value in mapping:
            return mapping[value]
        if value.startswith("doc:") and value[4:] in mapping:
            return "doc:" + mapping[value[4:]]
        return value
    if isinstance(value, list):
        return [_replace_values(item, mapping) for item in value]
    if isinstance(value, dict):
        return {key: _replace_values(item, mapping) for key, item in value.items()}
    return value


def _rewrite_links(text: str, old_path: str, new_path: str, mapping: dict[str, str],
                   record_ids: set[str], stays: set[str]) -> tuple[str, int]:
    """Relative links re-relativized from ``new_path``: to moved files and to files that stay put."""
    edits = []
    for span in editable_link_spans(text):
        link = span.link
        if link.is_wikilink or link.target in record_ids:
            continue
        resolved = resolve_link_target(old_path, link.target, parsed=True)
        target = mapping.get(resolved) or (resolved if resolved in stays else None)
        if target is None:
            continue  # external or broken: keep the author's text
        old_rel = posixpath.relpath(resolved, posixpath.dirname(old_path) or ".")
        new_rel = posixpath.relpath(target, posixpath.dirname(new_path) or ".")
        if old_rel == new_rel:
            continue
        if span.destination_start is None:
            raise ValidationError(f"{old_path}: a link to {resolved} has no proven edit span.",
                                  "migration.link_unsupported")
        raw_path, hash_, raw_fragment = text[span.destination_start:span.destination_end].partition("#")
        # Keep the author's spelling: the fragment verbatim, percent-encoding only if it was used.
        replacement = (quote(new_rel, safe="/.-_~") if "%" in raw_path else new_rel) + hash_ + raw_fragment
        edits.append((span.destination_start, span.destination_end, replacement))
    for start, end, replacement in sorted(edits, reverse=True):
        text = text[:start] + replacement + text[end:]
    return text, len(edits)


def _rewrite_front(text: str, old_path: str, new_path: str, mapping: dict[str, str], file_map: dict[str, str],
                   record_ids: set[str], stays: set[str]) -> tuple[str, int, bool]:
    """Links in the body, then file-path values in front matter (``related`` holds wikilinks only)."""
    text, links = _rewrite_links(text, old_path, new_path, mapping, record_ids, stays)
    front = parse_markdown(text).front_matter
    replaced = {key: (value if key == "derived_from" else _replace_values(value, file_map))
                for key, value in front.items()}
    if replaced == front:
        return text, links, False
    return write_attributes(text, front, replaced), links, True


def _rehash_dependencies(texts: dict[str, str], current: dict[str, bytes], mapping: dict[str, str],
                         originals: dict[str, str]) -> int:
    """Map ``derived_from`` paths; re-anchor anchors that were fresh before the migration.

    Freshness is decided once, against the original bytes; hashes are then
    recomputed against the final texts until nothing changes, so a chain
    A → B → C ends with every fresh anchor matching the bytes actually written.
    """
    def target_text(new_path: str) -> str | None:
        if new_path in texts:
            return texts[new_path]
        try:
            return current[new_path].decode("utf-8") if new_path in current else None
        except UnicodeDecodeError:
            return None

    plans: dict[str, list[tuple[Any, dict[str, Any] | None, bool]]] = {}
    for path, text in texts.items():
        deps = parse_markdown(text).front_matter.get("derived_from")
        if not isinstance(deps, list):
            continue
        rows: list[tuple[Any, dict[str, Any] | None, bool]] = []
        for item in deps:
            dep = parse_anchor(item) if isinstance(item, str) else dict(item) if isinstance(item, dict) else None
            if not isinstance(dep, dict) or not isinstance(dep.get("path"), str):
                rows.append((item, None, False))
                continue
            old_text = originals.get(dep["path"])
            fresh = old_text is not None and dep.get("hash") == fragment_hash_text(old_text, dep)[0]
            rows.append((item, {**dep, "path": mapping.get(dep["path"], dep["path"])}, fresh))
        plans[path] = rows
    touched: set[str] = set()
    while True:  # fresh anchors form a DAG (a hash cycle can never be fresh), so this settles
        changed = False
        for path in sorted(plans):
            front = parse_markdown(texts[path]).front_matter
            rewritten = []
            for item, dep, fresh in plans[path]:
                if dep is None:
                    rewritten.append(item)
                    continue
                dep = dict(dep)
                text = target_text(dep["path"])
                if fresh and text is not None:  # an unresolved fragment keeps its old hash (stale)
                    dep["hash"] = fragment_hash_text(text, dep)[0] or dep["hash"]
                rewritten.append(format_anchor(dep) if isinstance(item, str) else dep)
            if rewritten == front.get("derived_from"):
                continue
            updated = bump_front_matter_updated(write_attributes(texts[path], front,
                                                                 {**front, "derived_from": rewritten}))[0]
            differs = updated != texts[path]
            touched.update({path} if differs else set())
            changed = changed or differs
            texts[path] = updated
        if not changed:
            return len(touched)


def _check_preconditions(ctx: DatasetContext, into: str) -> dict[str, Any]:
    if not is_valid_slug(into):
        raise ValidationError(f"Invalid project slug {into!r}: use [a-z0-9] joined by '-'.", "project.invalid_slug")
    if into == CORE_PROJECT:
        raise AccessError("core holds only shared harness/guides/glossary/constitution: migrate into an "
                          "application project and use --extract-core for the shared sections.",
                          "project.core_protected")
    if ctx.dataset.get("layout") == "legacy_flat":
        raise ValidationError("dataset.json declares layout legacy_flat: remove the key before migrating.",
                              "layout.explicit_flat")
    if dataset_layout(ctx.root, ctx.dataset) == "projects":
        raise ValidationError("The dataset already has the projects layout.", "layout.already_projects")
    payload = ctx.ensure_index()
    errors = blocking_errors(payload["diagnostics"])
    if errors:
        raise ValidationError(f"Fix {len(errors)} dataset error(s) before migrating (todoc validate --all).",
                              "migration.baseline_invalid")
    return payload


def rewrite_ignore_rules(text: str, tops: dict[str, str]) -> tuple[str, int, list[str]]:
    """Re-anchor root ``.todocignore`` rules of moved top-level entries (gitignore semantics).

    A rule is anchored when it starts with ``/`` or has a ``/`` before its last
    character; ``skills/**/scripts/`` becomes ``projects/core/harness/skills/**/scripts/``.
    Unanchored rules (``*.tmp``, ``build/``) match at any depth and stay. An
    anchored rule starting with a wildcard segment cannot be mapped and is
    returned for review.
    """
    lines, rewritten, review = [], 0, []
    for line in text.splitlines(keepends=True):
        rule = line.strip()
        negated = rule.startswith("!")
        body = rule[1:] if negated else rule
        lead = body.startswith("/")
        inner = body.lstrip("/")
        if not rule or rule.startswith("#") or not (lead or "/" in inner.rstrip("/")):
            lines.append(line)
            continue
        first = inner.split("/", 1)[0]
        if first in tops:
            mapped = ("!" if negated else "") + ("/" if lead else "") + tops[first] + inner[len(first):]
            lines.append(line.replace(rule, mapped, 1))
            rewritten += 1
            continue
        if any(char in first for char in "*?[") and first != "**":
            review.append(rule)
        lines.append(line)
    return "".join(lines), rewritten, review


def _change_status(raw: bytes | None) -> str | None:
    try:
        value = json.loads(raw) if raw is not None else None
    except (ValueError, UnicodeDecodeError):
        return None
    return str(value.get("status")) if isinstance(value, dict) else None


def _is_ignored(matcher: IgnoreMatcher, rel: str) -> bool:
    """Scanner semantics: a file is excluded when it or any ancestor folder is."""
    parts = rel.split("/")
    return any(matcher.is_ignored("/".join(parts[:index]), is_dir=True) for index in range(1, len(parts))) \
        or matcher.is_ignored(rel)


@dataclass
class _Tree:
    files: list[str]
    dirs: list[str]
    tops: list[str]
    skipped: list[dict[str, Any]]


def _collect(ctx: DatasetContext) -> _Tree:
    """Every regular file of each moved top-level entry, ignored ones included (they travel as bytes).

    Root-level ignored entries, system files and hard-excluded folders stay in
    place; symlinks are never followed or moved. All of them are ``skipped``.
    """
    tree = _Tree([], [], [], [])
    for entry in sorted(ctx.root.iterdir(), key=lambda item: item.name):
        name = entry.name
        if name in ROOT_KEEP:
            continue
        reason = ("symlink" if entry.is_symlink() else "hard_excluded" if name in HARD_EXCLUDE_DIRS
                  else "ignored" if ctx.ignore_matcher.is_ignored(name, is_dir=entry.is_dir()) else None)
        if reason:
            tree.skipped.append({"path": name, "reason": reason})
            continue
        tree.tops.append(name)
        if entry.is_file():
            tree.files.append(name)
            continue
        tree.dirs.append(name)
        for current, dirnames, filenames in os.walk(entry):
            rel_dir = Path(current).relative_to(ctx.root).as_posix()
            for dirname in sorted(dirnames):
                rel = f"{rel_dir}/{dirname}"
                if os.path.islink(os.path.join(current, dirname)) or dirname in HARD_EXCLUDE_DIRS:
                    tree.skipped.append({"path": rel, "reason": "symlink" if os.path.islink(
                        os.path.join(current, dirname)) else "hard_excluded"})
                    dirnames.remove(dirname)
                else:
                    tree.dirs.append(rel)
            for filename in sorted(filenames):
                rel = f"{rel_dir}/{filename}"
                if os.path.islink(os.path.join(current, filename)):
                    tree.skipped.append({"path": rel, "reason": "symlink"})
                else:
                    tree.files.append(rel)
    tree.files.sort()
    return tree


def _staying_files(ctx: DatasetContext, tree: _Tree) -> set[str]:
    """Files under skipped entries (root-level ignored, hard-excluded): links to them get re-based."""
    stays: set[str] = set()
    for row in tree.skipped:
        entry = ctx.root / row["path"]
        if row["reason"] == "symlink":
            continue
        stays.update(path.relative_to(ctx.root).as_posix() for path in [entry, *entry.rglob("*")]
                     if path.is_file() and not path.is_symlink())
    return stays


def plan_migration(ctx: DatasetContext, into: str, *, extract_core: bool = False) -> MigrationPlan:
    """Pure plan of the whole batch (no source writes); every conflict raises before apply."""
    payload = _check_preconditions(ctx, into)
    _folders, files = ctx.scan(strict=True)
    data = {scanned.rel_path for scanned in files}
    tree = _collect(ctx)
    mapping = {rel: target_path(rel, into, extract_core) for rel in [*tree.dirs, *tree.files]}
    moves = tuple((rel, mapping[rel]) for rel in tree.files)
    file_map = dict(moves)  # metadata values name files: a tag "plan" is not the folder plan/
    seen: dict[str, str] = {}
    for old, new in moves:
        if new in seen:
            raise ConflictError(f"{old} and {seen[new]} both migrate to {new}.", "migration.target_exists")
        seen[new] = old
        if (ctx.root / new).exists():
            raise ConflictError(f"Migration target already exists: {new}", "migration.target_exists")

    before = {rel: (ctx.root / rel).read_bytes() for rel in tree.files}
    for name in (ROOT_CONFIG, ROOT_IGNORE):
        if (ctx.root / name).is_file():
            before[name] = (ctx.root / name).read_bytes()
    originals: dict[str, str] = {}
    for rel, raw in before.items():
        try:
            originals[rel] = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
    record_ids = {record["record_id"] for record in payload["records"]}
    stays = _staying_files(ctx, tree)
    counts = {"links": 0, "metadata": 0, "json": 0, "derived_from": 0, "ignore_rules": 0}
    texts: dict[str, str] = {}
    after: dict[str, bytes] = {}
    warnings: list[dict[str, Any]] = []
    # Data files and folder configs are rewritten; ignored files travel byte for byte.
    rewritable = [rel for rel in tree.files if rel in data or PurePosixPath(rel).name in CONFIG_NAMES]
    for old in [*rewritable, *([ROOT_CONFIG] if ROOT_CONFIG in before else [])]:
        new = mapping.get(old, old)
        fmt = FORMAT_BY_SUFFIX.get(PurePosixPath(old).suffix.lower())
        if old not in originals:
            continue
        if fmt == "markdown":
            text, links, metadata = _rewrite_front(originals[old], old, new, mapping, file_map, record_ids, stays)
            counts["links"] += links
            counts["metadata"] += int(metadata)
            texts[new] = bump_front_matter_updated(text)[0] if text != originals[old] else text
        elif fmt == "json":
            try:
                value = json.loads(originals[old])
            except ValueError:
                continue
            replaced = _replace_values(value, file_map)
            if replaced == value:
                continue
            if semantic_entity_type(old, before[old]):
                warnings.append({"code": "migration.owned_record_paths_kept", "severity": "warning", "path": new,
                                 "message": "An owned record keeps its bytes: update its paths through its own "
                                            "commands (todoc queues ...)."})
                continue
            after[new] = (json.dumps(replaced, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
            counts["json"] += 1
    current = {mapping.get(rel, rel): raw for rel, raw in before.items()}
    counts["derived_from"] = _rehash_dependencies(texts, current, mapping, originals)
    for new, text in texts.items():
        after[new] = text.encode("utf-8")
    if ROOT_IGNORE in originals:
        tops = {top: target_path(top, into, extract_core) for top in tree.tops}
        text, counts["ignore_rules"], review = rewrite_ignore_rules(originals[ROOT_IGNORE], tops)
        if text != originals[ROOT_IGNORE]:
            after[ROOT_IGNORE] = text.encode("utf-8")
        if review:
            warnings.append({"code": "migration.ignore_rules_kept", "severity": "warning", "path": ROOT_IGNORE,
                             "rules": review, "message": "Anchored rules with a wildcard first segment stay as "
                                                         "they are: review them for the new projects/ paths."})
    final = {new: after.get(new, before[old]) for old, new in moves}
    _check_active_changes(moves, before, final, mapping)

    created: list[str] = []
    passports: list[SourceChange] = []
    owners = sorted({new.split("/")[1] for _old, new in moves} | {into})
    for owner in owners:
        config = (json.dumps({"schema_version": 1, "title": owner}, ensure_ascii=False, indent=2) + "\n").encode()
        for name, raw in ((ROOT_CONFIG, config), ("HOME.md", _home_markdown(owner, owner).encode("utf-8"))):
            path = f"{PROJECTS_DIR}/{owner}/{name}"
            if path in seen:
                continue
            if (ctx.root / path).exists():
                raise ConflictError(f"Migration target already exists: {path}", "migration.target_exists")
            created.append(path)
            passports.append(SourceChange(path, None, raw))
    changes = [*(SourceChange(new, None, final[new]) for _old, new in moves), *passports]
    changes.extend(SourceChange(name, before[name], after[name]) for name in (ROOT_CONFIG, ROOT_IGNORE)
                   if name in after)
    changes.extend(SourceChange(old, before[old], None) for old, _new in moves)
    changes_t = tuple(changes)
    guard_source_changes(((c.path, c.before, c.after) for c in changes_t), route="project.migrate")
    data_after = _validate_virtual(ctx, changes_t, moves, data, files)
    flipped = sorted({new for old, new in moves if (old in data) != (new in data_after)})
    if flipped:
        warnings.append({"code": "migration.ignore_changed", "severity": "warning", "path": ROOT_IGNORE,
                         "count": len(flipped), "paths": flipped[:20],
                         "message": "These files change their ignore status after the migration."})
    plan_hash = selection_key([ctx.dataset_id, "project migrate-flat", into, extract_core,
                               [[c.path, _digest(c.before), _digest(c.after)] for c in changes_t]])
    old_dirs = tuple(sorted(tree.dirs, key=lambda rel: (-rel.count("/"), rel)))
    return MigrationPlan(into, extract_core, moves, tuple(created), changes_t, old_dirs, counts,
                         tuple(tree.skipped), tuple(warnings), plan_hash)


def _check_active_changes(moves: tuple[tuple[str, str], ...], before: dict[str, bytes],
                          final: dict[str, bytes], mapping: dict[str, str]) -> None:
    """An open change's delta may follow its target's path, never a rewrite of its bytes (base_hash)."""
    from todoc.application.changes import parse_delta

    for old, _new in moves:
        match = _DELTA_RE.match(old)
        if match is None:
            continue
        status = _change_status(before.get(f"{match['change']}/change.json"))
        if status in _CLOSED_CHANGE:
            continue
        try:
            target = parse_delta(before[old].decode("utf-8"))["target"]
        except UnicodeDecodeError:
            continue
        if target in before and final.get(mapping[target]) != before[target]:
            raise ConflictError(f"{old}: the open change targets {target}, whose bytes the migration rewrites; "
                                "apply or archive the change first.", "migration.active_change_conflict")


def _virtual_matcher(changes: tuple[SourceChange, ...], ctx: DatasetContext) -> IgnoreMatcher:
    """The ``.todocignore`` layers of the post-migration tree, parsed from planned bytes."""
    layers = {change.path: change.after for change in changes
              if PurePosixPath(change.path).name == ROOT_IGNORE and change.after is not None}
    if ROOT_IGNORE not in layers and (ctx.root / ROOT_IGNORE).is_file():
        layers[ROOT_IGNORE] = (ctx.root / ROOT_IGNORE).read_bytes()
    parsed = sorted((_parse_ignore_file(path, raw) for path, raw in layers.items()), key=lambda layer: layer.base_dir)
    return IgnoreMatcher(tuple(parsed))


def _validate_virtual(ctx: DatasetContext, changes: tuple[SourceChange, ...], moves: tuple[tuple[str, str], ...],
                      data: set[str], files: list[ScannedFile]) -> set[str]:
    """Validate the post-migration corpus from memory before the first write; returns its data set."""
    created = {change.path: change.after for change in changes if change.after is not None}
    deleted = {change.path for change in changes if change.after is None}
    matcher = _virtual_matcher(changes, ctx)
    original = ctx.ignore_matcher
    data_after = {new for old, new in moves if PurePosixPath(new).name not in (*CONFIG_NAMES, ROOT_IGNORE)
                  and ((old in data) if _is_ignored(original, old) == _is_ignored(matcher, new)
                       else not _is_ignored(matcher, new))}
    data_after.update(path for path in created if path.endswith("/HOME.md") and path not in deleted
                      and path.count("/") == 2)
    status = {scanned.rel_path: scanned.status for scanned in files}
    reverse = {new: old for old, new in moves}
    virtual_dirs: set[str] = set()
    for path in data_after:
        parent = posixpath.dirname(path)
        while parent:
            virtual_dirs.add(parent)
            parent = posixpath.dirname(parent)
    folders = [ScannedFolder(".", ctx.root), *(ScannedFolder(rel, ctx.root / rel) for rel in sorted(virtual_dirs))]
    scanned = [ScannedFile(path, ctx.root / path, FORMAT_BY_SUFFIX.get(PurePosixPath(path).suffix.lower(), "opaque"),
                           len(created[path]), f"sha256:{_digest(created[path])}",
                           status.get(reverse.get(path, ""), "ok"))
               for path in sorted(data_after)]
    ctx.ignore_matcher = matcher
    try:
        diagnostics = ctx.scan_and_validate((folders, scanned), write_cache=False, verify_sources=True,
                                            overlay=created, deleted=deleted)[4]
    finally:
        ctx.ignore_matcher = original
    errors = blocking_errors(diagnostics)
    if errors:
        raise ValidationError(f"The migrated corpus would have {len(errors)} error(s): "
                              + "; ".join(f"{d['code']}:{d['path']}" for d in errors[:10]),
                              "migration.validation_failed")
    return data_after


def _prune_empty(folder: Path) -> None:
    """Remove empty folders under ``folder`` (and itself), bottom-up; files are never touched."""
    for current, _dirs, _files in os.walk(folder, topdown=False):
        try:
            os.rmdir(current)
        except OSError:
            continue  # not empty: rollback kept files a third party owns


def apply_migration(ctx: DatasetContext, plan: MigrationPlan, *, if_hash: str) -> dict[str, Any]:
    """Re-plan under the lock, compare hashes, commit once, publish once, drop emptied folders."""
    with directory_lock(ctx.root / ".todoc" / "locks" / "projects.lock"):
        live = plan_migration(ctx, plan.into, extract_core=plan.extract_core)
        if live.plan_hash != if_hash:
            raise ConflictError("The migration plan is stale: request a new preview.", "write.hash_mismatch")
        try:
            result = commit_sources(ctx, live.changes, kind="project.migrate",
                                    change_id=f"project-migrate:{live.into}:{uuid.uuid4().hex}",
                                    metadata={"project": live.into, "extract_core": live.extract_core,
                                              "moves": len(live.moves)})
        except Exception:
            # Rolled back (or recovery reported): an empty projects/ left behind would flip the layout.
            _prune_empty(ctx.root / PROJECTS_DIR)
            raise
        removed, kept = 0, []
        for rel in live.old_dirs:  # deepest first; only folders the batch emptied
            folder = ctx.root / rel
            try:
                if not any(folder.iterdir()):
                    folder.rmdir()
                    removed += 1
                    continue
            except OSError:
                pass  # committed already: a leftover folder is reported, never fatal
            kept.append(rel)
        result = {**result, **publish_sources(ctx, live.changes), "removed_dirs": removed, "kept_dirs": kept}
    result.pop("index", None)
    return {**live.report(), **result}
