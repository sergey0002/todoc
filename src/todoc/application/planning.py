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
The three errors are in ``placement.NON_BLOCKING_CODES``: the gate and ``validate`` see them, writers
do not refuse because of them (AD-24, AD-26).
"""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import PurePosixPath
from typing import Any

from todoc.application.validator import stable_id

CONTEXT_DOC_TYPE = "task_context"
PLAN_FOLDER = "plan_folder"
TASK_ENTITY = "task"
ROLE_DOC_TYPE = "agent_role"
CONTEXT_MAX_CHARS = 8000

CONTEXT_DUPLICATE = "planning.context_duplicate"
CONTEXT_TOO_LONG = "planning.context_too_long"
TASK_REF_UNRESOLVED = "planning.task_ref_unresolved"
TASK_MISPLACED = "planning.task_misplaced"
CODES = (CONTEXT_DUPLICATE, CONTEXT_TOO_LONG, TASK_REF_UNRESOLVED, TASK_MISPLACED)

#: Errors of this module that writers do not treat as blocking (AD-24, AD-26).
NON_BLOCKING = frozenset({CONTEXT_DUPLICATE, TASK_REF_UNRESOLVED, TASK_MISPLACED})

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


def _context_diagnostics(dataset_id: str, documents: list[dict[str, Any]], folder_types: Mapping[str, str],
                         body_chars: Mapping[str, int]) -> list[dict[str, Any]]:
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
    for path in contexts:
        chars = int(body_chars.get(path, 0))
        if chars > CONTEXT_MAX_CHARS:
            out.append(_diag(dataset_id, path, CONTEXT_TOO_LONG,
                             f"Контекст задачи — {chars} символов текста, предел {CONTEXT_MAX_CHARS}. "
                             "Сожмите: факты — ссылками на разделы исследований, не пересказом.",
                             {"chars": chars, "max": CONTEXT_MAX_CHARS}, severity="warning"))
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
                         records: list[dict[str, Any]], body_chars: Mapping[str, int]) -> list[dict[str, Any]]:
    """``planning.*`` findings of plan folders, task contexts and v2 tasks (AD-26)."""
    folder_types = {str(f["path"]): str(f.get("dir_type", "unknown")) for f in folders}
    out = _context_diagnostics(dataset_id, documents, folder_types, body_chars)
    docs_by_id = {str(d["document_id"]): d for d in documents}
    for record in records:
        data = record.get("data") or {}
        plan = data.get("plan") if record.get("entity_type") == TASK_ENTITY else None
        if isinstance(plan, str) and plan.strip():
            out.extend(_task_diagnostics(dataset_id, record, docs_by_id, documents))
    return out
