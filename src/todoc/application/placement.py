"""Folder placement check: a document's declared ``doc_type`` against its folder's ``allowed_doc_types``.

Owner decision П1 (2026-12-07): this is a *check, not a ban*. ``sync``/``validate`` report
``folder.doc_type_not_allowed`` as an error and the gate requires zero, but manual filing is never
blocked: writers that refuse on dataset errors count only :func:`blocking_errors` (AD-24), and the
``docs new``/``docs move`` previews show the same finding as a warning.

Only documents whose type is declared in their front matter are checked. A type assigned by a folder
rule follows the folder, so it can never be misplaced; JSON records, archived documents and folders
whose ``dir_type`` has no ``allowed_doc_types`` are not restricted either.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import PurePosixPath
from typing import Any

from todoc.application.planning import NON_BLOCKING as PLANNING_NON_BLOCKING
from todoc.application.validator import stable_id

CODE = "folder.doc_type_not_allowed"

#: Codes the gate and ``validate`` see as errors but writers do not treat as blocking (AD-24, AD-26).
NON_BLOCKING_CODES: frozenset[str] = frozenset({CODE}) | PLANNING_NON_BLOCKING


def allowed_doc_types(dir_types: Mapping[str, dict[str, Any]], dir_type: str) -> tuple[str, ...] | None:
    """The ``allowed_doc_types`` of ``dir_type``, or ``None`` when the folder kind is unrestricted."""
    allowed = (dir_types.get(dir_type) or {}).get("allowed_doc_types")
    if not isinstance(allowed, list):
        return None
    return tuple(str(item) for item in allowed)


def main_doc_types(folder_paths: Iterable[str], doc_types: Mapping[str, str]) -> dict[str, str]:
    """``folder -> doc_type`` of its same-named main file ``<folder>/<basename>.md`` (only folders that have one)."""
    out: dict[str, str] = {}
    for folder in folder_paths:
        if folder in ("", "."):
            continue
        main = f"{folder}/{PurePosixPath(folder).name}.md"
        doc_type = doc_types.get(main)
        if doc_type is not None:
            out[folder] = doc_type
    return out


def _project_prefix(path: str) -> str:
    parts = PurePosixPath(path).parts
    if len(parts) >= 2 and parts[0] == "projects":
        return f"projects/{parts[1]}/"
    return ""


def _common_prefix_len(a: str, b: str) -> int:
    count = 0
    for left, right in zip(PurePosixPath(a).parts, PurePosixPath(b).parts):
        if left != right:
            break
        count += 1
    return count


def _archived(folder_path: str, folder_types: Mapping[str, str]) -> bool:
    cur = PurePosixPath(folder_path)
    while str(cur) not in ("", "."):
        if folder_types.get(cur.as_posix()) == "archive":
            return True
        cur = cur.parent
    return False


def suggest_folder(doc_path: str, doc_type: str, folders: list[dict[str, Any]],
                   dir_types: Mapping[str, dict[str, Any]]) -> str | None:
    """Nearest non-archived folder of the same project whose kind allows ``doc_type``.

    Order: longest shared path prefix, then the shorter path, then alphabetical. A dataset without
    ``projects/`` searches the whole root.
    """
    prefix = _project_prefix(doc_path)
    folder_types = {str(f["path"]): str(f.get("dir_type", "unknown")) for f in folders}
    candidates = []
    for path, dir_type in folder_types.items():
        if prefix and not path.startswith(prefix):
            continue
        allowed = allowed_doc_types(dir_types, dir_type)
        if allowed is None or doc_type not in allowed or _archived(path, folder_types):
            continue
        candidates.append(path)
    if not candidates:
        return None
    parent = PurePosixPath(doc_path).parent.as_posix()
    return min(candidates, key=lambda p: (-_common_prefix_len(parent, p), len(PurePosixPath(p).parts), p))


def _folder_kinds_allowing(doc_type: str, dir_types: Mapping[str, dict[str, Any]]) -> list[str]:
    return sorted(kind for kind in dir_types if doc_type in (allowed_doc_types(dir_types, kind) or ()))


def _checked_type(doc: Mapping[str, Any]) -> str | None:
    if doc.get("archived") or "entity_type" in doc or doc.get("format", "markdown") != "markdown":
        return None
    attributes = doc.get("attributes") or {}
    declared = attributes.get("doc_type") if isinstance(attributes, Mapping) else None
    return declared if isinstance(declared, str) and declared.strip() else None


def placement_diagnostics(dataset_id: str, documents: list[dict[str, Any]], folders: list[dict[str, Any]],
                          dir_types: Mapping[str, dict[str, Any]], *, severity: str = "error") -> list[dict[str, Any]]:
    """``folder.doc_type_not_allowed`` for every document whose declared type its folder does not allow."""
    out: list[dict[str, Any]] = []
    for doc in documents:
        doc_type = _checked_type(doc)
        if doc_type is None:
            continue
        dir_type = str(doc.get("dir_type", "unknown"))
        allowed = allowed_doc_types(dir_types, dir_type)
        if allowed is None or doc_type in allowed:
            continue
        path = str(doc["path"])
        folder = PurePosixPath(path).parent.as_posix()
        allowed_text = ", ".join(allowed) or "—"
        message = f"{doc_type} не кладут в папку вида {dir_type}; разрешены: {allowed_text}."
        fixes: list[dict[str, Any]] = []
        target = suggest_folder(path, doc_type, folders, dir_types)
        if target is not None:
            replacement = (f"todoc docs move --from {path} --to {target}/{PurePosixPath(path).name}"
                           " --preview")
            fixes.append({"kind": "move", "replacement": replacement,
                          "basis": "dir_type.allowed_doc_types", "autofixable": False})
        else:
            kinds = _folder_kinds_allowing(doc_type, dir_types)
            message += (f" Создайте папку вида {', '.join(kinds)}." if kinds
                        else f" Ни один вид папки не разрешает {doc_type}.")
        out.append({
            "dataset_id": dataset_id, "id": stable_id(path, CODE, dir_type),
            "code": CODE, "severity": severity, "path": path, "message": message, "evidence": "",
            "location": {"doc_type": doc_type, "dir_type": dir_type, "folder": folder, "allowed": list(allowed)},
            "suggested_fixes": fixes,
        })
    return out


def blocking_errors(diagnostics: Iterable[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """Errors that make a writer refuse: everything except :data:`NON_BLOCKING_CODES`."""
    return [d for d in diagnostics if d.get("severity") == "error" and d.get("code") not in NON_BLOCKING_CODES]
