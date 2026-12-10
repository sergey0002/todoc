"""Plan folder checks (wave 18, AD-26): one task context, resolvable task refs, task placement.

A plan folder (``dir_type`` ``plan_folder``: a folder whose same-named main file is a plan) holds the
plan, at most one ``task_context`` document and the plan's tasks — ``task`` records in its ``tasks/``.
These checks catch formal gaps before a smart model reads the plan:

- ``planning.context_duplicate`` (error) — more than one ``task_context`` in one plan folder;
- ``planning.context_too_long`` (warning) — a context body longer than :data:`CONTEXT_MAX_CHARS`;
- ``planning.task_ref_unresolved`` (error) — a task's ``plan``, ``context``, ``plan_section`` or
  ``agent`` does not resolve;
- ``planning.task_misplaced`` (error) — a task does not lie in ``tasks/`` of its plan's folder.

Only ``task`` records with a ``plan`` field are checked: tracker snapshots and old tasks keep working.

Context packages anywhere (wave 19, spec §4.20 item 5, AD-27) — every ``task_context``:

- ``context.subject_unresolved`` (error) — an id in ``subject`` (or the ``plan`` field) is neither a
  document id nor a record id; ``id#fragment`` resolves the id, for a document also the heading;
- ``context.placeholder`` (error) — template hints ``<!-- ЗАПОЛНИ`` are left in the text;
- ``context.too_long`` (warning) — the body is longer than the package's ``budget`` (default
  :data:`CONTEXT_MAX_CHARS`); ``planning.context_too_long`` of wave 18 is its synonym (:data:`SYNONYMS`):
  the same finding, reported once under the new code;
- ``context.anchor_unhashed`` (warning) — a ``derived_from`` anchor without ``@sha256:<hex>``: ``stale``
  cannot check it.

The errors are in ``placement.NON_BLOCKING_CODES``: the gate and ``validate`` see them, writers
do not refuse because of them (AD-24, AD-26).
"""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from pathlib import PurePosixPath
from typing import Any

from todoc.application.validator import PLACEHOLDER_MARK, stable_id

CONTEXT_DOC_TYPE = "task_context"
PLAN_FOLDER = "plan_folder"
TASK_ENTITY = "task"
ROLE_DOC_TYPE = "agent_role"
CONTEXT_MAX_CHARS = 8000

CONTEXT_DUPLICATE = "planning.context_duplicate"
TASK_REF_UNRESOLVED = "planning.task_ref_unresolved"
TASK_MISPLACED = "planning.task_misplaced"
SUBJECT_UNRESOLVED = "context.subject_unresolved"
PLACEHOLDER = "context.placeholder"
CONTEXT_TOO_LONG = "context.too_long"
ANCHOR_UNHASHED = "context.anchor_unhashed"
WAVE_DUPLICATE = "planning.wave_duplicate"
CODES = (CONTEXT_DUPLICATE, TASK_REF_UNRESOLVED, TASK_MISPLACED, SUBJECT_UNRESOLVED, PLACEHOLDER, CONTEXT_TOO_LONG,
         ANCHOR_UNHASHED, WAVE_DUPLICATE)
#: Old code -> the code that reports the same finding now (wave 19 renamed the length check).
SYNONYMS = {"planning.context_too_long": CONTEXT_TOO_LONG}

#: Errors of this module that writers do not treat as blocking (AD-24, AD-26).
NON_BLOCKING = frozenset({CONTEXT_DUPLICATE, TASK_REF_UNRESOLVED, TASK_MISPLACED, SUBJECT_UNRESOLVED, PLACEHOLDER})
_HASHED_ANCHOR = re.compile(r"@sha256:[0-9a-f]+$")

_AGENTS_SUFFIX = ("harness", "agents")


def plan_folder_of(path: str, folder_types: Mapping[str, str]) -> str | None:
    """Nearest ancestor folder of ``path`` whose dir_type is ``plan_folder`` (archived folders included)."""
    cur = PurePosixPath(path).parent
    while str(cur) not in ("", "."):
        if folder_types.get(cur.as_posix()) == PLAN_FOLDER:
            return cur.as_posix()
        cur = cur.parent
    return None


def _project_of(path: str) -> str | None:
    parts = PurePosixPath(path).parts
    return parts[1] if len(parts) >= 2 and parts[0] == "projects" else None


def role_names(documents: list[dict[str, Any]], project: str | None) -> set[str]:
    """Stems of ``agent_role`` documents visible to ``project``: ``projects/core/harness/agents`` plus the project's own."""
    visible = {"projects/core/harness/agents"}
    visible.add(f"projects/{project}/harness/agents" if project else "/".join(_AGENTS_SUFFIX))
    return {PurePosixPath(str(d["path"])).stem for d in documents
            if d.get("doc_type") == ROLE_DOC_TYPE and PurePosixPath(str(d["path"])).parent.as_posix() in visible}


def _section(title: str) -> str:
    return title.strip().lstrip("#").strip()


def _diag(dataset_id: str, path: str, code: str, message: str, location: dict[str, Any], *,
          severity: str = "error", key: str = "", fixes: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"dataset_id": dataset_id, "id": stable_id(path, code, key), "code": code, "severity": severity,
            "path": path, "message": message, "evidence": "", "location": location,
            "suggested_fixes": fixes or []}


def _context_diagnostics(dataset_id: str, documents: list[dict[str, Any]],
                         folder_types: Mapping[str, str]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    by_folder: dict[str, list[str]] = {}
    contexts = sorted(str(d["path"]) for d in documents if d.get("doc_type") == CONTEXT_DOC_TYPE)
    for path in contexts:
        folder = plan_folder_of(path, folder_types)
        if folder is not None:
            by_folder.setdefault(folder, []).append(path)
    for folder, paths in sorted(by_folder.items()):
        if len(paths) < 2:
            continue
        for path in paths:
            others = [other for other in paths if other != path]
            out.append(_diag(dataset_id, path, CONTEXT_DUPLICATE,
                             f"В папке плана {folder} больше одного контекста задачи: {', '.join(others)}. "
                             "Оставьте один task_context, остальное слейте в него или перенесите в research/.",
                             {"folder": folder, "others": others}, key=folder))
    return out


def _budget(value: Any) -> int:
    """``budget`` of a package: a positive integer (front matter gives strings), else :data:`CONTEXT_MAX_CHARS`."""
    if isinstance(value, bool):
        return CONTEXT_MAX_CHARS
    try:
        budget = int(value)
    except (TypeError, ValueError):
        return CONTEXT_MAX_CHARS
    return budget if budget > 0 else CONTEXT_MAX_CHARS


def _ids(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def _resolves(value: str, docs_by_id: Mapping[str, dict[str, Any]], record_ids: set[str]) -> bool:
    base, _, fragment = value.strip().partition("#")
    if base in record_ids:
        return True
    target = docs_by_id.get(base)
    if target is None:
        return False
    return not fragment or _section(fragment) in {_section(str(h.get("title", ""))) for h in target.get("headings") or []}


def _package_diagnostics(dataset_id: str, document: dict[str, Any], docs_by_id: Mapping[str, dict[str, Any]],
                         record_ids: set[str], body_chars: Mapping[str, int],
                         placeholders: Mapping[str, Sequence[int]]) -> list[dict[str, Any]]:
    """``context.*`` findings of one ``task_context`` (§4.20 item 5)."""
    path = str(document["path"])
    attrs = document.get("attributes") or {}
    out: list[dict[str, Any]] = []
    refs = [("plan", value) for value in ([attrs["plan"]] if isinstance(attrs.get("plan"), str) else [])]
    refs += [("subject", value) for value in _ids(attrs.get("subject"))]
    for index, (field, value) in enumerate(refs):
        if not _resolves(value, docs_by_id, record_ids):
            out.append(_diag(dataset_id, path, SUBJECT_UNRESOLVED,
                             f"Поле {field} контекст-пакета: «{value}» не находится. Нужен id документа (doc:<путь>, "
                             "doc:<путь>#<заголовок>) или записи (task:…, change:…, work_queue:…#<этап>).",
                             {"field": field, "value": value}, key=f"{field}:{index}:{value}"))
    lines = list(placeholders.get(path) or ())
    if lines:
        out.append(_diag(dataset_id, path, PLACEHOLDER,
                         f"В контекст-пакете остались подсказки бланка «{PLACEHOLDER_MARK} …», строки "
                         f"{', '.join(map(str, lines))}. Заполните разделы и удалите подсказки.",
                         {"lines": lines}))
    chars, budget = int(body_chars.get(path, 0)), _budget(attrs.get("budget"))
    if chars > budget:
        out.append(_diag(dataset_id, path, CONTEXT_TOO_LONG,
                         f"Контекст-пакет — {chars} символов текста, бюджет {budget}. "
                         "Сожмите: факты — ссылками на разделы и id, не пересказом.",
                         {"chars": chars, "max": budget, "synonym": "planning.context_too_long"}, severity="warning"))
    unhashed = [anchor for anchor in _ids(attrs.get("derived_from")) if not _HASHED_ANCHOR.search(anchor)]
    if unhashed:
        out.append(_diag(dataset_id, path, ANCHOR_UNHASHED,
                         f"Якоря derived_from без хэша: {', '.join(unhashed)}. stale их не проверит — возьмите якорь "
                         "командой todoc stale --anchor <путь>#<раздел>.",
                         {"anchors": unhashed}, severity="warning"))
    return out


def _expected_tasks_folder(plan_path: str) -> tuple[str, bool]:
    """``<plan folder>/tasks`` and whether the plan is already a folder's main file."""
    plan = PurePosixPath(plan_path)
    folderized = plan.parent.name == plan.stem
    folder = plan.parent if folderized else plan.parent / plan.stem
    return (folder / "tasks").as_posix(), folderized


def _task_diagnostics(dataset_id: str, record: dict[str, Any], docs_by_id: Mapping[str, dict[str, Any]],
                      documents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    data = record.get("data") or {}
    path = str(record["path"])
    out: list[dict[str, Any]] = []

    def unresolved(field: str, value: str, why: str) -> None:
        out.append(_diag(dataset_id, path, TASK_REF_UNRESOLVED, f"Поле {field} задачи не находится: {why}.",
                         {"field": field, "value": value}, key=field))

    plan_id = str(data["plan"])
    plan_doc = docs_by_id.get(plan_id)
    if plan_doc is None:
        unresolved("plan", plan_id, f"нет документа {plan_id}")
    context = data.get("context")
    if isinstance(context, str):
        context_doc = docs_by_id.get(context)
        if context_doc is None:
            unresolved("context", context, f"нет документа {context}")
        elif context_doc.get("doc_type") != CONTEXT_DOC_TYPE:
            unresolved("context", context, f"{context} — вид {context_doc.get('doc_type')}, нужен {CONTEXT_DOC_TYPE}")
    section = data.get("plan_section")
    if isinstance(section, str) and plan_doc is not None:
        titles = {_section(str(h.get("title", ""))) for h in plan_doc.get("headings") or []}
        if _section(section) not in titles:
            unresolved("plan_section", section, f"в {plan_doc['path']} нет заголовка «{_section(section)}»")
    agent = data.get("agent")
    if isinstance(agent, str) and agent not in role_names(documents, _project_of(path)):
        unresolved("agent", agent, f"нет роли {agent} в harness/agents/ ядра и проекта")
    if plan_doc is not None:
        expected, folderized = _expected_tasks_folder(str(plan_doc["path"]))
        current = PurePosixPath(path).parent.as_posix()
        if current != expected:
            target = f"{expected}/{PurePosixPath(path).name}"
            message = f"Задача плана {plan_doc['path']} лежит в {current}, а место ей — {expected}."
            if not folderized:
                message += f" План ещё файл: сначала todoc folderize --path {plan_doc['path']} --preview."
            out.append(_diag(dataset_id, path, TASK_MISPLACED, message,
                             {"expected_folder": expected, "plan": plan_id}, key=expected,
                             fixes=[{"kind": "move", "replacement": f"mv {path} {target} && todoc sync --apply",
                                     "basis": "task.plan", "autofixable": False}]))
    return out


def planning_diagnostics(dataset_id: str, documents: list[dict[str, Any]], folders: list[dict[str, Any]],
                         records: list[dict[str, Any]], body_chars: Mapping[str, int],
                         placeholders: Mapping[str, Sequence[int]] | None = None) -> list[dict[str, Any]]:
    """``planning.*`` and ``context.*`` findings of plan folders, context packages and v2 tasks (AD-26, AD-27)."""
    folder_types = {str(f["path"]): str(f.get("dir_type", "unknown")) for f in folders}
    out = _context_diagnostics(dataset_id, documents, folder_types)
    docs_by_id = {str(d["document_id"]): d for d in documents}
    record_ids = {str(r["record_id"]) for r in records}
    for document in sorted(documents, key=lambda d: str(d["path"])):
        if document.get("doc_type") == CONTEXT_DOC_TYPE:
            out.extend(_package_diagnostics(dataset_id, document, docs_by_id, record_ids, body_chars,
                                            placeholders or {}))
    for record in records:
        data = record.get("data") or {}
        plan = data.get("plan") if record.get("entity_type") == TASK_ENTITY else None
        if isinstance(plan, str) and plan.strip():
            out.extend(_task_diagnostics(dataset_id, record, docs_by_id, documents))
    out.extend(_wave_diagnostics(dataset_id, documents))
    return out


def _wave(value: Any) -> int | None:
    """The ``wave`` attribute as a number (front matter gives strings); ``None`` for other shapes."""
    if isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _wave_diagnostics(dataset_id: str, documents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Two plans of one roadmap with one ``wave`` (plan slug-ids-instead-of-numbers, задача 9).

    The wave number is an attribute, the file name a slug: a second plan with the same number is a
    collision of parallel branches, not a second file name. A warning — renumbering is the owner's call.
    """
    groups: dict[tuple[str, str, int], list[str]] = {}
    for document in documents:
        attrs = document.get("attributes") or {}
        wave = _wave(attrs.get("wave"))
        roadmap = str(attrs.get("roadmap") or "")
        if document.get("doc_type") != "plan" or wave is None or not roadmap:
            continue  # no roadmap — no wave series to collide in
        path = str(document["path"])
        key = (_project_of(path) or "", roadmap, wave)
        groups.setdefault(key, []).append(path)
    out = []
    for (_project, roadmap, wave), paths in sorted(groups.items()):
        for path in sorted(paths) if len(paths) > 1 else ():
            others = sorted(p for p in paths if p != path)
            out.append(_diag(dataset_id, path, WAVE_DUPLICATE,
                             f"Волна {wave} уже есть у плана {', '.join(others)}. Номер волны — атрибут `wave`; "
                             "у двух планов одной дорожной карты он разный: перенумеруйте один из них.",
                             {"wave": wave, "roadmap": roadmap, "others": others}, severity="warning",
                             key=str(wave)))
    return out
