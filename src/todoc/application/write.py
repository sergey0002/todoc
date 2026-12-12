"""Review-first writes: WritePlan, create record, fix, edit (E9)."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from todoc.application.project_scope import namespace_record_id, place_in_project
from todoc.application.write_guard import guard_source_changes, guard_text_write
from todoc.adapters.filesystem.scanner import atomic_write, file_hash
from todoc.adapters.formats.jsonfmt import parse_json, validate_against_schema
from todoc.adapters.formats.markdown import parse_markdown
from todoc.application.changes import TRANSLIT
from todoc.application.history import previous_relation_state
from todoc.application.metadata_patch import plan_metadata_patch, rewrite_markdown_attributes
from todoc.application.policy import within_root, resolve_output_within
from todoc.application.storage import HistoryStore, ParseCache
from todoc.composition import default_parse_cache
from todoc.domain.models import WritePlan
from todoc.errors import (EXIT_OPERATION, EXIT_USAGE, AccessError, ConflictError, IncompleteError, TodocError,
                     ValidationError)
from todoc.typing_system.descriptors import template_file
from todoc.typing_system.document_metadata import metadata_errors, normalize_markdown_attributes


def slugify(title: str) -> str:
    """File slug from a title (bug-cyrillic-slug-docs-new): Cyrillic translit, [a-z0-9-], latin."""
    lowered = title.strip().lower()
    translit = "".join(TRANSLIT.get(ch, ch) for ch in lowered)
    slug = re.sub(r"[^a-z0-9]+", "-", translit).strip("-")
    return slug or "untitled"


def utc_date() -> str:
    """UTC calendar date for the ``{date}`` template placeholder (per day)."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def rel_todoc(root: Path, path: Path) -> str:
    """Path as the user sees it: ``.todoc/...`` when inside DATA_ROOT, else absolute."""
    try:
        return f".todoc/{path.relative_to(root / '.todoc').as_posix()}"
    except ValueError:
        return str(path)


def load_patch_file(path: str) -> dict[str, Any]:
    """Load a patch JSON object from ``path`` (validation happens in the plan)."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise TodocError(f"Не удалось прочитать --patch-file {path}: {exc}",
                         EXIT_USAGE, "usage.error") from exc
    value, errors = parse_json(text)
    if errors or not isinstance(value, dict):
        raise ValidationError("Patch file must contain a valid JSON object.", "edit.invalid_patch")
    return value


def execute_metadata_patch(
    ctx_root: Path, dataset_id: str, entry: dict[str, Any], file_format: str,
    operations: Any, schemas: list[tuple[dict[str, Any], str]], history: Any,
    parse_cache: Any, output: str, if_hash: str | None, apply_: bool,
    *, record: bool = False, allowed_statuses: list[str] | None = None,
    schema_path: str = "", check_meta_fields=None, after_apply=None,
) -> None:
    """Preview or apply a metadata patch through the review-first write path.

    Use-case: plans the patch (with schema validation), checks CAS via
    ``--if-hash``, applies atomically when asked, and emits the unified
    result envelope. ``check_meta_fields`` is an optional callable
    ``(dataset_id, path, attributes) -> issues``. ``after_apply`` is an optional
    callable run after a write: ``() -> (extra_result, next_actions)`` (drift hints, D10).
    """
    import difflib
    import json

    from todoc.output.envelope import Envelope, emit

    plan, previous, attributes = plan_metadata_patch(
        ctx_root, dataset_id, entry, file_format, operations, schemas, record=record,
        allowed_statuses=allowed_statuses,
    )
    if not record and not any(source == schema_path for _schema, source in schemas):
        if check_meta_fields is not None:
            findings = check_meta_fields(dataset_id, entry["path"], attributes)
            if findings:
                raise ValidationError(findings[0].message, findings[0].code)
    if if_hash is not None and if_hash != plan.expected_hash:
        raise ConflictError("The metadata preview is stale.", "write.hash_mismatch")
    if apply_ and if_hash is None:
        raise TodocError("Pass the preview hash with --if-hash.", EXIT_USAGE, "usage.error")
    extra: dict[str, Any] = {}
    next_actions: list[dict[str, Any]] = []
    if apply_ and plan.expected_hash != plan.new_hash:
        apply_write_plan(ctx_root, plan, expected_hash=if_hash, history=history,
                         parse_cache=parse_cache)
        if after_apply is not None:
            extra, next_actions = after_apply()
    before = json.dumps(previous, ensure_ascii=False, indent=2).splitlines()
    after = json.dumps(attributes, ensure_ascii=False, indent=2).splitlines()
    meta = {"command": "records edit" if record else "docs edit",
            "scope": {"dataset_id": dataset_id, "path": entry["path"]}}
    result = {"preview": not apply_, "applied": apply_, "attributes": attributes,
              "expected_hash": plan.expected_hash, "new_hash": plan.new_hash,
              "diff": "\n".join(difflib.unified_diff(before, after, "before", "after", lineterm="")), **extra}
    envelope = Envelope.result(meta, result)
    envelope.next_actions = next_actions
    emit(envelope, output)


def resolve_document_template(ctx_root: Path, registry_types: Any, doc_type: str | None,
                              template: str | None, dataset: dict[str, Any]) -> tuple[str | None, str | None, str]:
    """Resolve (doc_type_id, template_text, source) for ``docs new``.

    ``--template`` accepts either a doc_type id (uses that type's ``template.<ext>``)
    or a path inside DATA_ROOT. A type that declares no template yields no text: the
    document starts as a bare title heading. A type that declares a template which is
    missing on disk is refused rather than silently degraded.
    """
    type_id = doc_type
    if template:
        if template in registry_types:
            type_id = template
        else:
            path = resolve_output_within(ctx_root, template)
            if not path.is_file():
                raise ValidationError(f"Template not found: {template}", "types.template_missing")
            return type_id, path.read_text(encoding="utf-8"), template
    if type_id is not None and type_id not in registry_types:
        raise ValidationError(f"Unknown doc_type: {type_id!r}", "types.unknown")
    if type_id is None:
        return None, None, "none"
    descriptor = registry_types[type_id]
    declared = template_file(ctx_root, dataset, "doc_type", descriptor)
    if declared is None:
        return type_id, None, "type-without-template"
    if not declared.is_file():
        raise ValidationError(
            f"doc_type {type_id!r} declares template {declared.name}, which is missing",
            "types.template_missing")
    return type_id, declared.read_text(encoding="utf-8"), rel_todoc(ctx_root, declared)


def plan_document_creation(
    *, dataset_id: str, dataset: dict[str, Any], registry_types: dict[str, Any],
    title: str, rel: str, is_json: bool, type_id: str | None, template_text: str | None,
    extra: dict[str, Any], schemas: list[tuple[dict[str, Any], str]],
    slug: str, today: str, template_is_path: bool,
) -> tuple[WritePlan, dict[str, Any]]:
    """Build a creation WritePlan and the normalized metadata for ``docs new``.

    Pure use-case: resolves templates, validates identity-protection, applies
    JSON or Markdown metadata handling, schema validation and status checks,
    and returns ``(plan, metadata)``. Raises ValidationError/ConflictError on
    refusal — the CLI handler only applies the plan.
    """
    statuses = registry_types.get(type_id, {}).get("allowed_statuses") or []
    if statuses and "status" not in extra:
        # bug-docs-new-omits-initial-status: a type with a status set starts its documents in the first allowed
        # status; without the field `docs status --set` and `plan bind --set-status`
        # refused the fresh document (`docs.no_status_field`).
        extra = {**extra, "status": statuses[0]}
    if is_json:
        metadata = {"id": f"doc:{rel}", "title": title, "lang": "ru", "created": today, "updated": today}
        if type_id is not None:
            metadata["doc_type"] = type_id
        metadata.update(extra)
        body: Any = {}
        if template_is_path:
            body, errors = parse_json(template_text or "")
            if errors:
                raise ValidationError("The JSON document template must contain valid JSON.",
                                      "types.template_invalid")
        content = json.dumps({"meta": metadata, "body": body}, indent=2, ensure_ascii=False,
                             allow_nan=False) + "\n"
        plan = WritePlan(dataset_id=dataset_id, target_path=rel, new_content=content,
                         expected_hash=None,
                         new_hash="sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest(),
                         basis="Create JSON document")
    else:
        values = {"title": title, "slug": slug, "date": today, "type_id": type_id or "",
                  "id": f"doc:{rel}", "format": "markdown"}
        plan = create_document_plan(dataset, registry_types, type_id, title, rel,
                                    template_text, values)
        original = parse_markdown(plan.new_content).front_matter
        metadata = normalize_markdown_attributes(original, schemas)
        if extra:
            metadata.update(extra)
            content = rewrite_markdown_attributes(plan.new_content, original, metadata)
            reread = normalize_markdown_attributes(parse_markdown(content).front_matter, schemas)
            if reread != metadata:
                # bug-docs-new-integer-attribute-rejected: name the keys that did not survive the round trip, so the
                # caller knows which value to pass as a string or declare in a schema.
                lost = sorted(key for key in set(metadata) | set(reread) if reread.get(key) != metadata.get(key))
                raise ValidationError("Some attributes cannot be represented in Markdown: "
                                      + ", ".join(lost) + " (declare the type in the doc type schema "
                                      "or pass the value as a string).", "metadata.invalid_patch")
            plan = replace(plan, new_content=content,
                           new_hash="sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest())
    if "status" in metadata and statuses and metadata["status"] not in statuses:
        raise ValidationError(f"status must be one of {statuses}.", "docs.status_not_allowed")
    findings = [f"{pointer}: {message}" for schema, _ in schemas
                for pointer, message in metadata_errors(metadata, schema, "/meta" if is_json else "")]
    if findings:
        raise ValidationError("; ".join(findings), "document.schema_violation")
    return plan, metadata


def _sha(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


#: Characters a Windows file name cannot contain, plus the two path separators:
#: a ``/`` coming from an identifier would silently create a directory (or
#: escape the dataset), and separators belong to the template, not to the value.
_UNSAFE_NAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

#: Device names Windows reserves regardless of extension.
_RESERVED_NAMES = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)


def portable_name(value: str) -> str:
    """Make a value substituted into a path template safe to create everywhere.

    ``record_id`` is an identifier, not a file name: ``workout:2026-11-25`` is a
    valid id, but ``:`` is illegal in a Windows file name, so the record could
    not be checked out there. Trailing dots and spaces are stripped for the same
    reason, and a reserved device name is prefixed rather than written as is.
    """
    cleaned = _UNSAFE_NAME_CHARS.sub("-", value).strip(" .")
    if cleaned.split(".")[0].upper() in _RESERVED_NAMES:
        cleaned = f"_{cleaned}"
    return cleaned or "_"


def _fill_path_template(template: str, record_id: str, slug: str) -> str:
    """Substitute ``{record_id}``/``{slug}`` in a single pass.

    One pass matters: substituting ``{record_id}`` first and ``{slug}`` second
    would expand a literal ``{slug}`` that happened to appear inside a record id.
    """
    values = {"record_id": portable_name(record_id), "slug": portable_name(slug)}
    return re.sub(r"\{(record_id|slug)\}", lambda m: values[m.group(1)], template)


def _check_new_record_relations(record: dict[str, Any], known_ids: set[str], relation_types: set[str],
                                project: str | None = None) -> None:
    """Refuse a new record whose relations ``validate`` would report (bug-records-create-skips-relation-targets).

    Malformed shapes (non-list ``relations``, non-object entries, no ``target.id``)
    are left to the schema and to ``validate``; this check covers what only the
    corpus can answer: the relation type and the target record exist.
    """
    relations = record.get("relations")
    if not isinstance(relations, list):
        return
    for index, rel in enumerate(relations):
        if not isinstance(rel, dict):
            continue
        type_id = str(rel.get("type_id", ""))
        if type_id not in relation_types:
            raise ValidationError(f"/relations/{index}/type_id: unknown relation type_id: {type_id or '<empty>'}",
                                  "relation.unknown_type")
        target = rel.get("target")
        target_id = target.get("id") if isinstance(target, dict) else None
        if isinstance(target_id, str) and target_id and target_id not in known_ids:
            hint = "a target must be an existing record_id; link documents by a path field"
            namespaced = namespace_record_id(target_id, project)
            if namespaced != target_id and namespaced in known_ids:
                # Аудит process-skills-limits, находка 1: id в проекте получают префикс проекта.
                hint = f"did you mean {namespaced}? record ids in project {project!r} carry the project prefix"
            raise ValidationError(f"/relations/{index}/target/id: relation target not found: {target_id} ({hint})",
                                  "relation.dangling_target")


GRAPH_TYPES = ("flow", "agent_flow")


def _check_graph(record: dict[str, Any]) -> None:
    """Refuse a flow whose ``tree`` ``validate`` would report as an error (аудит process-skills-limits, находки 5–6).

    The same structural checks as ``validate`` (``agent_flows.graph_findings``):
    duplicate nodes, dangling edges, dead ends, ``default_branch``, a reachable
    terminal. Warnings (quiz size) stay with ``validate``; cross-record checks
    (subflow targets, step skills) need the corpus and stay there too.
    """
    from todoc.application.agent_flows import graph_findings

    errors = [f for f in graph_findings(record) if f["severity"] == "error"]
    if errors:
        raise ValidationError("; ".join(f"{f['location']['pointer']}: {f['message'].rstrip('.')}" for f in errors),
                              errors[0]["code"])


def create_record_plan(dataset: dict[str, Any], entity_types: dict[str, Any], record: dict[str, Any],
                       existing_ids: set[str], existing_paths: set[str],
                       schema: dict[str, Any] | None = None, project: str | None = None,
                       target_path: str | None = None,
                       relation_types: set[str] | None = None) -> WritePlan:
    """Build a WritePlan for a new JSON record (create-only, no-overwrite).

    ``schema`` is the entity type's JSON Schema, when the dataset has one: it is
    enforced here so an invalid record cannot be written and only surface on the
    next ``validate``.

    ``project`` (multi-project §4.1 J) namespaces the id (``task:billing-0001``)
    and places the ``path_template`` result under ``projects/<project>/``.
    ``target_path`` (``flows clone --path``) replaces the template result as is:
    the caller has already checked it against the dataset and the project window.
    ``relation_types`` (bug-records-create-skips-relation-targets), when given, makes the declared ``relations``
    validation real: every ``type_id`` must be a known relation type and every
    ``target.id`` an existing record id (or the new record itself).
    """
    dataset_id = dataset["dataset_id"]
    entity_type = str(record.get("entity_type", ""))
    record_id = str(record.get("record_id", ""))
    if record_id and project is not None:
        record_id = namespace_record_id(record_id, project)
        record = {**record, "record_id": record_id}
    if entity_type not in entity_types:
        raise ValidationError(f"Unknown entity_type: {entity_type!r}", "record.unknown_entity_type")
    if not record_id:
        raise ValidationError("Record has no record_id", "record.missing_id")
    if record_id in existing_ids:
        raise ConflictError(f"record_id already exists: {record_id}", "record.duplicate_id")
    descriptor = entity_types[entity_type]
    # Schema first: it reports every violation at once with pointers, which is more
    # actionable than the coarse "field is absent" pre-check that follows it.
    if schema:
        violations = validate_against_schema(record, schema)
        if violations:
            raise ValidationError("; ".join(violations), "record.schema_violation")
    for field_name in descriptor.get("required_fields") or []:
        if field_name not in record:
            raise ValidationError(f"Missing required field: {field_name}", "record.missing_field")
    if entity_type in GRAPH_TYPES:
        _check_graph(record)
    if relation_types is not None:
        _check_new_record_relations(record, existing_ids | {record_id}, relation_types, project)
    path_template = str(descriptor.get("path_template") or f"records/{entity_type}/{{record_id}}.json")
    # "type:local-part" — split on the first colon only, so an id whose local
    # part itself contains one (``note:2026:11:25``) keeps all of it.
    slug = record_id.split(":", 1)[-1]
    target = target_path or place_in_project(_fill_path_template(path_template, record_id, slug), project)
    if target in existing_paths:
        raise ConflictError(f"Target already exists: {target}", "record.target_exists")
    if target.startswith("../") or "/../" in target or target.startswith("/"):
        raise ValidationError(f"Unsafe path_template result: {target}", "record.unsafe_path")
    content = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    return WritePlan(
        dataset_id=dataset_id,
        target_path=target,
        new_content=content,
        expected_hash=None,
        new_hash=_sha(content),
        basis=f"Create {entity_type} record {record_id}",
        validations=("schema", "relations", "no-overwrite"),
    )


def apply_write_plan(root: Path, plan: WritePlan, expected_hash: str | None = None,
                     history: Any | None = None, *, parse_cache: ParseCache | None = None,
                     event_kind: str | None = None, route: str | None = None) -> str:
    """Apply a WritePlan atomically. Returns new hash.

    ``history`` (a ``HistoryRecorder``) receives one journal event when given; passing None
    keeps the previous behaviour and is what tests that do not care about history use.
    """
    target = root / plan.target_path
    if target.is_symlink() or not within_root(root, target):
        raise AccessError(f"Target is outside the dataset or is a symlink: {plan.target_path}",
                          "access.outside_data_root")
    current_bytes = target.read_bytes() if target.is_file() else None
    guard_source_changes(((plan.target_path, current_bytes, plan.new_content.encode("utf-8")),),
                         route=route or ("create" if plan.expected_hash is None else "edit"))
    if plan.expected_hash is None:
        before = None
        try:
            atomic_write(target, plan.new_content, exclusive=True)
        except FileExistsError as exc:
            raise ConflictError(f"Target already exists: {plan.target_path}", "write.target_exists") from exc
        except OSError as exc:
            raise IncompleteError(f"Could not publish {plan.target_path}: {exc}", "write.create_failed") from exc
    else:
        if not target.is_file():
            raise ConflictError(f"Target does not exist: {plan.target_path}", "write.target_missing")
        before = target.read_bytes()
        current = "sha256:" + hashlib.sha256(before).hexdigest()
        if current != plan.expected_hash:
            raise ConflictError(f"Hash mismatch for {plan.target_path}: expected {plan.expected_hash}, got {current}",
                                "write.hash_mismatch")
        if expected_hash is not None and expected_hash != plan.expected_hash:
            raise ConflictError("Caller expected_hash does not match plan", "write.hash_mismatch")
        atomic_write(target, plan.new_content)
    cache = parse_cache if parse_cache is not None else default_parse_cache(root)
    cache.invalidate(plan.target_path)
    if history is not None:
        prefix = "doc" if target.suffix.lower() in (".md", ".markdown") else "record"
        operation = "create" if before is None else "edit"
        try:
            history.record(plan.target_path, before, plan.new_content.encode("utf-8"),
                           event_kind or f"{prefix}.{operation}", plan.basis or f"WritePlan {plan.target_path}")
        except (OSError, TodocError) as exc:
            raise IncompleteError(
                f"Saved {plan.target_path} with hash {plan.new_hash}. History recording failed: {exc}",
                "write.history_failed",
            ) from exc
    return plan.new_hash


def apply_fix(root: Path, rel_path: str, old_target: str, new_target: str, expected_hash: str | None = None,
              history: Any | None = None) -> str:
    """Replace one link target in a Markdown file (review-first fix)."""
    target = root / rel_path
    if not target.is_file():
        raise ValidationError(f"File not found: {rel_path}", "fix.file_missing")
    current_hash = file_hash(target)
    if expected_hash is not None and current_hash != expected_hash:
        raise ConflictError(f"Hash mismatch for {rel_path}", "write.hash_mismatch")
    text = target.read_text(encoding="utf-8")
    if old_target not in text:
        raise ValidationError(f"Target {old_target!r} not found in {rel_path}", "fix.target_not_found")
    new_text = text.replace(old_target, new_target, 1)
    before = target.read_bytes()
    guard_text_write(rel_path, before, new_text, route="fix")
    atomic_write(target, new_text)
    default_parse_cache(root).invalidate(rel_path)
    if history is not None:
        history.record(rel_path, before, new_text.encode("utf-8"), "doc.fix",
                       f"fix link {old_target!r} -> {new_target!r}")
    return _sha(new_text)


def bump_front_matter_updated(text: str, today: str | None = None) -> tuple[str, bool]:
    """Bump ``updated: YYYY-MM-DD`` inside closed YAML front matter when older than ``today``."""
    bom = "\ufeff" if text.startswith("\ufeff") else ""
    lines = text.removeprefix(bom).splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return text, False
    close_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if close_idx is None:
        return text, False
    stamp = today or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for i in range(1, close_idx):
        if lines[i].startswith("updated:"):
            if lines[i].partition(":")[2].strip().strip("\"'") < stamp:
                ending = lines[i][len(lines[i].rstrip("\r\n")):]
                lines[i] = f"updated: {stamp}" + ending
                return bom + "".join(lines), True
            return text, False
    return text, False


def plan_edit_ops(root: Path, rel_path: str, ops: list[dict[str, Any]], expected_hash: str | None = None,
                  *, bump_updated: bool = False, dataset_id: str = "") -> tuple[WritePlan, str, bool]:
    r"""Plan line-based edit ops (bug-docs-edit-line-ops: не только замена).

    Формы op (применяются последовательно; номера строк относятся к состоянию
    файла после предыдущих op):
    - ``{"line": N, "text": "..."}`` — replace строки N (обратная совместимость,
      отсутствие поля ``op`` = replace);
    - ``{"op": "insert_after", "line": N, "text": str | [str, ...]}`` — вставка
      после строки N (N=0 — в начало файла, N=len(lines) — в конец);
    - ``{"op": "delete", "line": N[, "to": M]}`` — удаление строки N или диапазона N–M;
    - ``{"op": "replace_section", "heading": "## Заголовок", "text": str | [str, ...]}`` —
      замена тела раздела (заголовок остаётся, подразделы входят в тело);
    - ``{"op": "append_section", "heading": "## Заголовок", "text": str | [str, ...]}`` —
      дописывание в конец раздела, перед хвостом пустых строк.

    Раздел ищется как в ``docs read --section`` (``section_bounds``): уровень + текст или
    только текст заголовка; конец — перед следующим заголовком того же или более
    высокого уровня.
    """
    target = root / rel_path
    if not within_root(root, target):
        raise ValidationError(f"Unsafe target path: {rel_path}", "docs.unsafe_path")
    if not target.is_file():
        raise ValidationError(f"File not found: {rel_path}", "edit.file_missing")
    try:
        before = target.read_bytes()
        original = before.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        raise ValidationError(f"Cannot read {rel_path}: {exc}", "edit.file_unreadable") from exc
    current_hash = "sha256:" + hashlib.sha256(before).hexdigest()
    if expected_hash is not None and current_hash != expected_hash:
        raise ConflictError(f"Hash mismatch for {rel_path}", "write.hash_mismatch")
    raw_text = original
    updated_bumped = False
    if bump_updated:
        raw_text, updated_bumped = bump_front_matter_updated(raw_text)
    lines = raw_text.splitlines()
    hint = ("line numbers refer to the state after previous ops; "
            f"the current text has {len(lines)} lines")
    for op in ops:
        kind = op.get("op", "replace")
        if kind in ("replace_section", "append_section"):
            lines = _section_op(lines, kind, op)
            continue
        try:
            line_no = int(op.get("line", 0))
            end = int(op.get("to", line_no)) if kind == "delete" else line_no
        except (TypeError, ValueError) as exc:
            raise ValidationError("Patch line numbers must be integers.", "edit.invalid_patch") from exc
        if kind in ("replace", None):
            if line_no < 1 or line_no > len(lines):
                raise ValidationError(f"Line out of range: {line_no} ({hint})", "edit.line_out_of_range")
            expected = op.get("expect")
            if expected is not None and lines[line_no - 1] != str(expected):
                raise ValidationError(
                    f"Line {line_no} does not match expect: {lines[line_no - 1]!r} != {str(expected)!r}",
                    "edit.expect_mismatch")
            lines[line_no - 1] = str(op.get("text", ""))
        elif kind == "insert_after":
            if line_no < 0 or line_no > len(lines):
                raise ValidationError(f"Line out of range: {line_no} ({hint})", "edit.line_out_of_range")
            texts = op.get("text", "")
            if isinstance(texts, str):
                texts = [texts]
            if not isinstance(texts, list):
                raise ValidationError("insert_after requires text or a list of lines.", "edit.invalid_patch")
            lines[line_no:line_no] = [str(x) for x in texts]
        elif kind == "delete":
            start = line_no
            if start < 1 or end < start or end > len(lines):
                raise ValidationError(f"Line out of range: {start}-{end} ({hint})", "edit.line_out_of_range")
            del lines[start - 1:end]
        else:
            raise ValidationError(f"Unknown edit op: {kind}", "edit.op_unknown")
    new_text = "\n".join(lines) + "\n"
    basis = f"docs edit {len(ops)} ops" + (" + bump updated" if updated_bumped else "")
    plan = WritePlan(dataset_id=dataset_id, target_path=rel_path, new_content=new_text, basis=basis,
                     expected_hash=current_hash, new_hash=_sha(new_text))
    return plan, original, updated_bumped


def _op_lines(op: dict[str, Any], kind: str) -> list[str]:
    texts = op.get("text", "")
    if isinstance(texts, str):
        texts = texts.splitlines() or [""]
    if not isinstance(texts, list):
        raise ValidationError(f"{kind} requires text or a list of lines.", "edit.invalid_patch")
    return [str(x) for x in texts]


def _section_op(lines: list[str], kind: str, op: dict[str, Any]) -> list[str]:
    """``replace_section`` / ``append_section`` on the current lines (see ``plan_edit_ops``)."""
    from todoc.adapters.formats.markdown import section_bounds

    heading = op.get("heading")
    if not isinstance(heading, str) or not heading.strip():
        raise ValidationError(f"{kind} requires a heading.", "edit.invalid_patch")
    texts = _op_lines(op, kind)
    bounds = section_bounds("\n".join(lines) + "\n", heading)
    if bounds is None:
        raise ValidationError(f"Section not found: {heading}", "edit.section_not_found")
    start, end = bounds  # 1-based, inclusive; ``start`` is the heading line
    if kind == "replace_section":
        while texts and not texts[0].strip():
            texts.pop(0)
        while texts and not texts[-1].strip():
            texts.pop()
        body = ["", *texts] if texts else []
        if end < len(lines):
            body.append("")
        return [*lines[:start], *body, *lines[end:]]
    last = end
    while last > start and not lines[last - 1].strip():
        last -= 1
    insert = ["", *texts] if last == start else texts
    return [*lines[:last], *insert, *lines[last:]]


def apply_edit_ops(root: Path, rel_path: str, ops: list[dict[str, Any]], expected_hash: str | None = None,
                   history: Any | None = None, bump_updated: bool = False) -> tuple[str, bool]:
    plan, _original, updated_bumped = plan_edit_ops(
        root, rel_path, ops, expected_hash, bump_updated=bump_updated,
    )
    return apply_write_plan(root, plan, expected_hash=expected_hash, history=history), updated_bumped


# --- undo-relation (план entity-catalog З4, T3) -------------------------------

_JSON_WS = re.compile(r"[ \t\r\n]*")


def _json_array_element_span(text: str, key: str, index: int) -> tuple[int, int, int, int] | None:
    """Спаны (elem_start, elem_end, arr_start, arr_end) элемента ``key[index]``.

    Мини-сканер поверх json.JSONDecoder.raw_decode: позиция элемента нужна,
    чтобы сплайсить текст точечно, сохраняя остальной JSON байт-в-байт.
    None — ключа/массива/индекса нет.
    """
    decoder = json.JSONDecoder()
    pos = _JSON_WS.match(text, 0).end()
    if pos >= len(text) or text[pos] != "{":
        return None
    pos += 1
    while True:
        pos = _JSON_WS.match(text, pos).end()
        if pos >= len(text):
            return None
        if text[pos] == "}":
            return None
        if text[pos] == ",":
            pos += 1
            pos = _JSON_WS.match(text, pos).end()
        try:
            key_value, pos = decoder.raw_decode(text, pos)
        except ValueError:
            return None
        pos = _JSON_WS.match(text, pos).end()
        if pos >= len(text) or text[pos] != ":":
            return None
        pos += 1
        pos = _JSON_WS.match(text, pos).end()
        if key_value != key:
            try:
                _, pos = decoder.raw_decode(text, pos)
            except ValueError:
                return None
            continue
        if pos >= len(text) or text[pos] != "[":
            return None
        arr_start = pos
        pos += 1
        elem_start = elem_end = matched_end = -1
        seen = 0
        while True:
            pos = _JSON_WS.match(text, pos).end()
            if pos >= len(text):
                return None
            if text[pos] == "]":
                arr_end = pos
                break
            if text[pos] == ",":
                pos += 1
                continue
            try:
                _, stop = decoder.raw_decode(text, pos)
            except ValueError:
                return None
            elem_end = stop
            if seen == index:
                elem_start = pos
                matched_end = stop  # конец именно совпавшего элемента
            pos = stop
            seen += 1
        if elem_start < 0:
            return None
        return elem_start, matched_end, arr_start, arr_end


def _splice_element(text: str, spans: tuple[int, int, int, int],
                    value: dict[str, Any] | None) -> str:
    """Заменить элемент на ``value`` (None — удалить), остальной текст байт-в-байт."""
    elem_start, elem_end, arr_start, arr_end = spans
    if value is None:
        after = _JSON_WS.match(text, elem_end).end()
        if after < len(text) and text[after] == ",":
            elem_end = after + 1
        else:
            before = text.rfind(",", arr_start, elem_start)
            if before >= 0:
                elem_start = before
        remainder = (text[arr_start + 1:elem_start] + text[elem_end:arr_end]).strip()
        if not remainder:
            return text[:arr_start] + "[]" + text[arr_end + 1:]
        return text[:elem_start] + text[elem_end:]
    dumps = json.dumps(value, indent=2, ensure_ascii=False)
    line_start = text.rfind("\n", 0, elem_start) + 1
    base_indent = text[line_start:elem_start]
    indented = dumps.replace("\n", "\n" + base_indent) if "\n" in dumps else dumps
    return text[:elem_start] + indented + text[elem_end:]


def plan_undo_relation(root: Path, rel_path: str, pointer: str, *,
                       store: HistoryStore | None = None) -> dict[str, Any]:
    """План точечного отката ребра /relations/N из ревизий журнала (план entity-catalog З4, T3)."""
    target = root / rel_path
    if not target.is_file():
        raise ValidationError(f"File not found: {rel_path}", "edit.file_missing")
    match = re.fullmatch(r"/relations/(\d+)", pointer)
    if not match:
        raise TodocError(f"Pointer должен быть вида '/relations/N', получен: {pointer}",
                         EXIT_USAGE, "usage.error")
    index = int(match.group(1))
    data = json.loads(target.read_text(encoding="utf-8"))
    relations = data.get("relations") if isinstance(data, dict) else None
    if not isinstance(relations, list) or index >= len(relations) or index < 0:
        raise ValidationError(f"Ребро отсутствует: {pointer} вне массива relations", "edit.relation_missing")
    current_edge = relations[index]
    previous = previous_relation_state(root, rel_path, index, current_edge, relations, store=store)
    if previous is None:
        raise TodocError("В журнале нет ревизий, меняющих это ребро.",
                         EXIT_OPERATION, "history.revision_missing")
    return {"path": rel_path, "pointer": pointer,
            "mode": "restore" if previous["state"] == "value" else "remove",
            "current": current_edge, "previous": previous.get("value"),
            "previous_present": previous["state"] == "value",
            "rev": previous.get("rev"), "at": previous.get("at")}


def apply_undo_relation(root: Path, rel_path: str, pointer: str, previous: dict[str, Any] | None,
                        expected_hash: str | None = None, history: Any | None = None) -> str:
    """Применить откат ребра: сплайс элемента, atomic_write, событие журнала, CAS."""
    target = root / rel_path
    if not target.is_file():
        raise ValidationError(f"File not found: {rel_path}", "edit.file_missing")
    if expected_hash is not None:
        current_hash = file_hash(target)
        if current_hash != expected_hash:
            raise ConflictError(f"Hash mismatch for {rel_path}", "write.hash_mismatch")
    text = target.read_text(encoding="utf-8")
    match = re.fullmatch(r"/relations/(\d+)", pointer)
    index = int(match.group(1)) if match else -1
    spans = _json_array_element_span(text, "relations", index)
    if spans is None:
        raise ValidationError(f"Ребро отсутствует: {pointer} вне массива relations", "edit.relation_missing")
    new_text = _splice_element(text, spans, previous)
    before = target.read_bytes()
    guard_text_write(rel_path, before, new_text, route="undo-relation")
    atomic_write(target, new_text)
    default_parse_cache(root).invalidate(rel_path)
    if history is not None:
        history.record(rel_path, before, new_text.encode("utf-8"), "record.undo_relation",
                       f"undo relation {pointer}")
    return _sha(new_text)


def load_input_record(path: Path) -> dict[str, Any]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValidationError(f"Cannot read input file: {exc}", "record.unreadable_input") from exc
    value, errors = parse_json(text)
    if errors:
        raise ValidationError(f"Invalid JSON in input file: {errors[0]}", "record.invalid_json")
    if not isinstance(value, dict):
        raise ValidationError("Input record must be a JSON object", "record.invalid_input")
    return value


def create_document_plan(dataset: dict[str, Any], doc_types: dict[str, Any], doc_type_id: str,
                         title: str, target_path: str, template_text: str | None = None,
                         values: dict[str, str] | None = None,
                         existing_paths: set[str] | None = None) -> WritePlan:
    """Build a WritePlan for a new Markdown document from its type's starter template.

    ``template_text`` is the rendered source of ``<type>/template.<ext>``; when the
    type declares none, the document starts as a bare title heading. Placeholders
    are substituted as plain text (see ``render_template``), so a template cannot
    inject anything the caller did not supply.
    """
    from todoc.typing_system.descriptors import render_template

    dataset_id = dataset["dataset_id"]
    if doc_type_id is not None and doc_type_id not in doc_types:
        raise ValidationError(f"Unknown doc_type: {doc_type_id!r}", "types.unknown")
    if not title.strip():
        raise ValidationError("Document title must not be empty", "docs.empty_title")
    if target_path.startswith("../") or "/../" in target_path or target_path.startswith("/"):
        raise ValidationError(f"Unsafe target path: {target_path}", "docs.unsafe_path")
    if existing_paths is not None and target_path in existing_paths:
        raise ConflictError(f"Target already exists: {target_path}", "docs.target_exists")
    content = render_template(template_text, values or {}) if template_text else f"# {title}\n\n"
    if content.lstrip("\ufeff").split("\n", 1)[0].rstrip("\r") == "---":
        # bug-template-front-matter-duplicated: движок пишет front matter сам; блок из шаблона оказался бы вторым,
        # в теле документа, а его ключи (name/description скила) — потеряны для индекса.
        raise ValidationError(
            f"The template of {doc_type_id!r} starts with its own front matter; the engine writes "
            "front matter itself — remove the block from the template and pass custom fields "
            "with --attributes-file.", "types.template_invalid")
    if not content.endswith("\n"):
        content += "\n"
    # План doc-tags З3: движок — единственный писатель created/updated; docs new
    # строит front matter сам (шаблоны fm не содержат). Опциональные tags/related
    # оставляются агенту и миграции.
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    fm_lines = ["---", f'id: {(values or {}).get("id", f"doc:{target_path}")}',
                f'title: "{title.replace(chr(34), chr(92) + chr(34))}"']
    if doc_type_id:
        fm_lines.append(f"doc_type: {doc_type_id}")
    fm_lines += ["lang: ru", f"created: {today}", f"updated: {today}", "---", ""]
    content = "\n".join(fm_lines) + "\n" + content
    descriptor = doc_types.get(doc_type_id or "", {})
    # Review-first, as with records: a document whose own type forbids its shape is
    # refused before anything touches the disk, not reported after the fact.
    violations = structure_violations(content, descriptor)
    if violations:
        raise ValidationError("; ".join(violations), "types.template_invalid")
    return WritePlan(
        dataset_id=dataset_id,
        target_path=target_path,
        new_content=content,
        expected_hash=None,
        new_hash=_sha(content),
        basis=f"Create {doc_type_id or 'untitled'} document {title!r}",
        validations=("template", "structure" if descriptor.get("required_sections") else "none", "no-overwrite"),
    )


def structure_violations(content: str, descriptor: dict[str, Any]) -> list[str]:
    """Error-level structure findings for rendered Markdown against a doc_type.

    Used before a write so an invalid starter template cannot create a document
    that its own type would reject on the next ``validate``.
    """
    from todoc.adapters.formats.markdown import parse_markdown
    from todoc.application.validator import _check_structure

    if not descriptor.get("required_sections") and not descriptor.get("section_rules"):
        return []
    headings = parse_markdown(content).headings
    return [d.message for d in _check_structure("", "<new>", headings, descriptor) if d.severity == "error"]
