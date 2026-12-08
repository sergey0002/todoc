"""``todoc folderize``: a document or record becomes a same-named folder (plan folderize-implementation).

The folder self-description: ``build_folder_config`` derives ``.config.json``
deterministically from the entity's own metadata (front matter or record fields)
and ``render_folder_config`` checks the future file with the very function
``validate`` uses (``check_config_text``), before anything is written.

The plan: ``plan_folderize`` is ``docs move`` to ``<parent>/<stem>/<stem>.<ext>``
through the shared relocation planner, allowed to create exactly that folder
and to add its ``.config.json`` as a control file of the same change set.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from todoc.application.placement import blocking_errors
from todoc.application.folder_config import (
    _DESCRIPTION_MAX, _LANG_MAX, _TAG_MAX, _TITLE_MAX, check_config_text,
)
from todoc.application.move import MoveFile, MovePlan, checked_path, digest, fresh_context, plan_relocation
from todoc.application.paging import selection_key
from todoc.errors import ConflictError, TodocError, ValidationError

_LINK = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
_WIKILINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
_EMPHASIS = re.compile(r"(?<![\w*])\*(?=\S)([^*]+?)(?<=\S)\*(?![\w*])")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_SKIP_BLOCK = ("#", "- ", "* ", "> ", ">", "|", "```", "~~~", "<!--")
_SUMMARY_TITLES = ("суть", "summary")


def _shorten(text: str, limit: int) -> str:
    """Cut at a word boundary so the result with ``…`` fits ``limit``."""
    if len(text) <= limit:
        return text
    cut = text[:limit - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:.—-") + "…"


def _plain(text: str) -> str:
    text = _LINK.sub(lambda m: m.group(1), text)
    text = _WIKILINK.sub(lambda m: m.group(2) or m.group(1), text)
    text = text.replace("**", "").replace("__", "").replace("`", "")
    text = _EMPHASIS.sub(lambda m: m.group(1), text)
    return " ".join(text.split())


def _strip_front_matter(text: str) -> str:
    text = text.removeprefix("\ufeff")
    if text.startswith("---\n") or text.startswith("---\r\n"):
        lines = text.splitlines(keepends=True)
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                return "".join(lines[index + 1:])
    return text


def _paragraphs(lines: list[str]) -> list[str]:
    blocks: list[list[str]] = []
    current: list[str] = []
    fence = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            fence = not fence
            current = []
            continue
        if fence:
            continue
        if not stripped:
            if current:
                blocks.append(current)
            current = []
            continue
        current.append(stripped)
    if current:
        blocks.append(current)
    return [" ".join(block) for block in blocks if not block[0].startswith(_SKIP_BLOCK)]


def _first_heading(body: str) -> str | None:
    fence = False
    for line in body.splitlines():
        if line.strip().startswith(("```", "~~~")):
            fence = not fence
            continue
        match = None if fence else _HEADING.match(line)
        if match and len(match.group(1)) == 1:
            return _plain(match.group(2)) or None
    return None


def _summary(body: str) -> str | None:
    """First paragraph of the «Суть» section, else of the whole body."""
    lines = body.splitlines()
    for index, line in enumerate(lines):
        match = _HEADING.match(line)
        if match and _plain(match.group(2)).casefold() in _SUMMARY_TITLES:
            level = len(match.group(1))
            section = []
            for following in lines[index + 1:]:
                nested = _HEADING.match(following)
                if nested and len(nested.group(1)) <= level:
                    break
                section.append(following)
            found = _paragraphs(section)
            if found:
                return _plain(found[0]) or None
    found = _paragraphs(lines)
    return _plain(found[0]) if found else None


def _invalid(message: str) -> ValidationError:
    return ValidationError(message, "folderize.config_invalid")


def build_folder_config(meta: dict[str, Any], body: str | None, stem: str, *, title: str | None = None,
                        description: str | None = None, aliases: str | None = None,
                        order: int | None = None) -> dict[str, Any]:
    """Derive ``.config.json`` for the new folder from the entity itself (§4.2 of the plan).

    ``meta`` is the front matter of a Markdown document or the fields of a JSON
    record; ``body`` is the Markdown text (``None`` for a record). Explicit
    values win and are never shortened: an over-long one is refused.
    """
    text = _strip_front_matter(body) if body is not None else ""
    if title is not None:
        if not 1 <= len(title.strip()) <= _TITLE_MAX:
            raise _invalid(f"--title: непустая строка ≤{_TITLE_MAX} симв.")
        chosen = title.strip()
    else:
        candidates = [meta.get("title"), meta.get("name"), _first_heading(text), stem]
        chosen = next(" ".join(c.split()) for c in candidates if isinstance(c, str) and c.strip())
        chosen = _shorten(chosen, _TITLE_MAX)
    config: dict[str, Any] = {"schema_version": 1, "title": chosen}
    if description is not None:
        if len(description) > _DESCRIPTION_MAX:
            raise _invalid(f"--description: строка ≤{_DESCRIPTION_MAX} симв.")
        summary: str | None = description.strip()
    else:
        declared = next((v for v in (meta.get("description"), meta.get("summary"))
                         if isinstance(v, str) and v.strip()), None)
        summary = _plain(declared) if declared is not None else (_summary(text) if text else None)
        summary = _shorten(summary, _DESCRIPTION_MAX) if summary else None
    if summary:
        config["description"] = summary
    lang = meta.get("lang")
    if isinstance(lang, str) and 1 <= len(lang) <= _LANG_MAX:
        config["lang"] = lang
    tags = meta.get("tags")
    if isinstance(tags, list):
        kept = list(dict.fromkeys(t for t in tags if isinstance(t, str) and 1 <= len(t) <= _TAG_MAX))
        if kept:
            config["tags"] = kept
    if aliases is not None:
        config["aliases"] = aliases
    if order is not None:
        config["order"] = order
    return config


def render_folder_config(rel_cfg: str, config: dict[str, Any]) -> bytes:
    """Serialize and check the future ``.config.json`` with the ``validate`` code path."""
    text = json.dumps(config, ensure_ascii=False, indent=2) + "\n"
    _parsed, diagnostics = check_config_text(rel_cfg, text)
    errors = [d for d in diagnostics if d["severity"] == "error"]
    if errors:
        raise _invalid("; ".join(f"{d['code']}: {d['message']}" for d in errors))
    return text.encode("utf-8")


CONFIG_NAME = ".config.json"


@dataclass(frozen=True)
class FolderizePlan:
    move: MovePlan
    kind: str
    folder: str
    config_path: str
    config: dict[str, Any]
    type_pinned: bool
    record_id: str | None
    options: dict[str, Any]

    @property
    def plan_hash(self) -> str:
        return selection_key([1, "folderize", self.move.plan_hash, self.kind, self.config_path])


def _unsupported(message: str) -> ValidationError:
    return ValidationError(message, "folderize.source_unsupported")


def _resolve(payload: dict, root, path: str | None, entity_id: str | None) -> tuple[dict, dict | None]:
    if (path is None) == (entity_id is None):
        raise TodocError("Choose exactly one of --id and --path.", 2, "usage.error")
    if path is not None:
        checked_path(root, path)
        docs = [d for d in payload["documents"] if d["path"] == path]
    else:
        owner = next((r["path"] for r in payload["records"] if r["record_id"] == entity_id), None)
        docs = [d for d in payload["documents"] if d["document_id"] == entity_id or d["path"] == owner]
    if not docs:
        raise ValidationError("Nothing to folderize at this path or id.", "folderize.source_not_found")
    if len(docs) > 1:   # a document may declare an id equal to some record_id
        raise ValidationError(f"--id {entity_id} names several files: "
                              + ", ".join(sorted(d["path"] for d in docs)) + "; choose one with --path.",
                              "folderize.source_ambiguous")
    doc = docs[0]
    name = PurePosixPath(doc["path"]).name
    if name == "SKILL.md":
        raise _unsupported("A skill folder is already its own unit; SKILL.md cannot be folderized.")
    if doc["format"] not in ("markdown", "json"):
        raise _unsupported("Only Markdown documents and single-record JSON files can be folderized.")
    if doc["status"] != "ok":
        raise ValidationError("Source is not readable.", "move.source_unreadable")
    record = None
    if doc["format"] == "json":
        owned = [r for r in payload["records"] if r["path"] == doc["path"]]
        if len(owned) != 1:
            raise _unsupported("A JSON file is folderized only when it holds exactly one record.")
        record = owned[0]
    return doc, record


def plan_folderize(ctx, *, path: str | None = None, entity_id: str | None = None, title: str | None = None,
                   description: str | None = None, aliases: str | None = None, order: int | None = None,
                   keep_id: bool = False) -> FolderizePlan:
    """Plan turning one document or record into a same-named folder (read-only)."""
    from todoc.adapters.filesystem.ignore import load_ignore_matcher
    from todoc.adapters.formats.markdown import parse_markdown
    from todoc.application.folder_config import load_folder_configs
    from todoc.application.write_guard import guard_source_changes
    ctx = fresh_context(ctx)
    payload = ctx.read_index()
    doc, record = _resolve(payload, ctx.root, path, entity_id)
    record_id = record["record_id"] if record is not None else None
    if blocking_errors(payload["diagnostics"]):
        raise ValidationError("Fix dataset errors before folderizing.", "move.baseline_invalid")
    if record_id is not None and keep_id:
        raise TodocError("--keep-id applies to Markdown documents only: a record keeps its record_id anyway.",
                         2, "usage.error")
    source = PurePosixPath(doc["path"])
    parent = source.parent.as_posix()
    folder = source.stem if parent == "." else f"{parent}/{source.stem}"
    if source.parent.name == source.stem:
        raise ConflictError(f"{source} already lives in its own folder.", "folderize.already_folderized")
    target = f"{folder}/{source.name}"
    config_path = f"{folder}/{CONFIG_NAME}"
    checked_path(ctx.root, target, portable=True)
    if (ctx.root / folder).exists() or (ctx.root / folder).is_symlink():
        raise ConflictError(f"{folder} already exists.", "folderize.target_exists")
    matcher = load_ignore_matcher(ctx.root)[0]
    if (matcher.is_ignored(folder, is_dir=True) or matcher.is_ignored(target)
            or matcher.is_ignored(config_path)):
        raise ValidationError(f"{folder} is excluded by .todocignore: the entity would leave the index.",
                              "folderize.target_ignored")
    if record is None:
        text = (ctx.root / doc["path"]).read_bytes().decode("utf-8")
        meta, body = parse_markdown(text).front_matter, text
    else:
        meta, body = record.get("data") or {}, None
    config = build_folder_config(meta, body, source.stem, title=title, description=description,
                                 aliases=aliases, order=order)
    data = render_folder_config(config_path, config)
    wanted = {alias.casefold() for alias in (aliases or "").split("|") if alias}
    if wanted:
        configs = load_folder_configs(ctx.root, ignore_matcher=matcher)[0]
        for other in sorted(configs):
            clash = sorted(a for a in configs[other].aliases if a.casefold() in wanted)
            if clash:
                raise ValidationError(f"alias «{clash[0]}» already names folder {other}.", "folderize.alias_collision")
    control = (MoveFile(config_path, None, data),)
    pinnable = doc["format"] == "markdown" and doc["doc_type"] != "unknown" and "doc_type" not in meta

    def relocation(pin: bool) -> MovePlan:
        return plan_relocation(ctx, payload, doc, target, keep_id=keep_id, pin_type=pin,
                               create_dir=folder, control=control)
    try:
        move = relocation(False)
        pin = move.new_type != move.old_type
    except ValidationError as exc:
        if exc.code != "move.validation_failed" or not pinnable:
            raise
        pin = True  # the unpinned type change itself broke validation
    if pin and pinnable:
        move = relocation(True)
    if move.new_type != move.old_type:
        raise ValidationError(f"{source}: type {move.old_type} would become {move.new_type} in the folder.",
                              "folderize.type_changed")
    primary = tuple(f.path for f in move.files if f.before is None or f.after is None)
    guard_source_changes(((f.path, f.before, f.after) for f in move.files), route="move", primary=primary)
    return FolderizePlan(move, "record" if record_id else "document", folder, config_path, config,
                         pin and pinnable, record_id,
                         {"title": title, "description": description, "aliases": aliases, "order": order,
                          "keep_id": keep_id})


def plan_summary(plan: FolderizePlan, *, limit: int = 20) -> dict[str, Any]:
    """The ``data.result`` fields of a folderize preview (§4.1 of the plan)."""
    move = plan.move
    return {"plan_hash": plan.plan_hash, "kind": plan.kind, "source": move.source, "target": move.target,
            "folder": plan.folder, "config_path": plan.config_path, "config": plan.config,
            "old_id": move.old_id, "new_id": move.new_id, "record_id": plan.record_id,
            "old_type": move.old_type, "new_type": move.new_type, "type_pinned": plan.type_pinned,
            "rewrites": move.rewrites, "files_total": len(move.files),
            "files_returned": min(limit, len(move.files)), "files_truncated": len(move.files) > limit,
            "files": [{"path": f.path, "before_hash": digest(f.before), "after_hash": digest(f.after)}
                      for f in move.files[:limit]],
            "new_stale": list(move.new_stale)}


def remove_empty_folder(root, folder: str | None) -> bool:
    """Remove ``folder`` if it is a real directory with nothing left in it."""
    if not folder:
        return False
    path = root / folder
    try:
        if path.is_symlink() or not path.is_dir() or any(path.iterdir()):
            return False
        path.rmdir()
    except OSError:
        return False
    return True


def apply_folderize(ctx, plan: FolderizePlan, *, if_plan_hash: str) -> dict[str, Any]:
    """Recompute on the live corpus under ``move.lock`` and commit one ``doc.folderize`` event."""
    from uuid import uuid4
    from todoc.adapters.filesystem.locks import directory_lock
    from todoc.application.move import commit_files, today
    if not if_plan_hash:
        raise TodocError("Apply requires --if-hash from preview.", 2, "usage.error")
    with directory_lock(ctx.root / ".todoc/locks/move.lock"):
        live = fresh_context(ctx)
        payload = live.read_index()
        if (plan.move.dataset_id != live.dataset_id or plan.move.corpus_digest != payload["corpus_digest"]
                or plan.move.planned_on != today() or plan.plan_hash != if_plan_hash):
            raise ConflictError("Preview is stale; request a new preview.", "folderize.plan_stale")
        candidate = plan_folderize(live, path=plan.move.source, **plan.options)
        if candidate.plan_hash != if_plan_hash:
            raise ConflictError("Plan differs from live computation.", "folderize.plan_stale")
        try:
            result = commit_files(live, candidate.move.files, kind="doc.folderize",
                                  change_id="folderize:" + uuid4().hex)
        except TodocError as exc:
            if not getattr(exc, "result", {}).get("committed"):
                remove_empty_folder(live.root, candidate.folder)   # rollback leaves the new folder empty
            raise
    move = candidate.move
    return {**result, "plan_hash": if_plan_hash, "kind": candidate.kind, "source": move.source,
            "target": move.target, "folder": candidate.folder, "config_path": candidate.config_path,
            "old_id": move.old_id, "new_id": move.new_id, "record_id": candidate.record_id,
            "rewrites": move.rewrites, "new_stale": list(move.new_stale)}
