"""Identity checks over one validate pass and identifier lookup (plan slug-ids-instead-of-numbers).

The declaration, slug form and file-name split live in :mod:`todoc.domain.identity`; this module
groups documents by uniqueness area, resolves ``duplicate_of`` and bare mentions. Nothing here
reads a file: the validator hands over what its single parse pass already holds.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

from todoc.domain.identity import IdentitySpec, slug_problem


#: Front-matter field naming the document a duplicate repeats (``bug-<slug>`` or ``[[bug-<slug>]]``).
DUPLICATE_OF_FIELD = "duplicate_of"

#: Wikilink wrapper around an identifier in front matter.
_WIKILINK_VALUE_RE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")


@dataclass(frozen=True)
class IdentityIssue:
    """One finding of :func:`identity_issues`; the validator turns it into a diagnostic."""

    path: str
    code: str
    message: str
    severity: str = "error"
    location: dict[str, Any] = field(default_factory=dict)
    evidence: str = ""


def identity_specs(descriptors: Mapping[str, Any]) -> dict[str, IdentitySpec]:
    """Well-formed ``identity`` declarations of the registry's doc_types, by type id."""
    specs: dict[str, IdentitySpec] = {}
    for type_id, descriptor in descriptors.items():
        spec = IdentitySpec.from_descriptor(type_id, descriptor) if isinstance(descriptor, dict) else None
        if spec is not None:
            specs[type_id] = spec
    return specs


def collect_identifiers(specs: Mapping[str, IdentitySpec],
                        documents: Iterable[tuple[str, str]]) -> dict[tuple[str, str, str], list[str]]:
    """Paths by ``(type_id, scope key, identifier)`` for documents ``(rel_path, doc_type)`` of identity types."""
    found: dict[tuple[str, str, str], list[str]] = {}
    for rel_path, doc_type in documents:
        spec = specs.get(doc_type)
        if spec is None:
            continue
        key = (doc_type, spec.scope_key(rel_path), spec.identifier(rel_path))
        found.setdefault(key, []).append(rel_path)
    return found


def find_identifier(specs: Mapping[str, IdentitySpec], documents: Iterable[tuple[str, str]],
                    type_id: str, identifier: str, rel_path: str) -> list[str]:
    """Paths of ``type_id`` documents with ``identifier`` in the uniqueness area of ``rel_path``."""
    spec = specs[type_id]
    key = (type_id, spec.scope_key(rel_path), identifier)
    return sorted(collect_identifiers(specs, documents).get(key, []))


def identifier_value(value: Any) -> str | None:
    """Identifier named by a front-matter value: ``bug-x`` or ``[[bug-x]]``; ``None`` for other shapes."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    match = _WIKILINK_VALUE_RE.fullmatch(text)
    return PurePosixPath((match.group(1) if match else text).strip()).stem


def identity_issues(specs: Mapping[str, IdentitySpec], documents: Mapping[str, tuple[str, dict[str, Any]]],
                    mentions: Mapping[str, list[tuple[str, int, int]]],
                    known_stems: set[str]) -> list[IdentityIssue]:
    """Identity findings over one validate pass — no file is read here.

    ``documents`` maps a path to ``(doc_type, front matter)``; ``mentions`` maps a Markdown path
    to the bare hyphenated words of its prose ``(word, line, column)``; ``known_stems`` are the
    file stems of the whole dataset (a mention that names any file is resolved).
    """
    issues: list[IdentityIssue] = []
    pairs = [(path, doc_type) for path, (doc_type, _meta) in documents.items()]
    groups = collect_identifiers(specs, pairs)
    for (type_id, _scope, identifier), paths in sorted(groups.items()):
        spec = specs[type_id]
        for path in sorted(paths):
            issues.extend(_name_issues(spec, path))
            others = sorted(p for p in paths if p != path)
            if others:
                issues.append(_issue(spec, path, "identity.duplicate",
                                     f"Идентификатор {identifier!r} ({type_id}) уже занят: {', '.join(others)}. "
                                     "Один документ — одно имя файла в области "
                                     f"{'датасета' if spec.scope == 'dataset' else 'проекта'}.",
                                     evidence=", ".join(sorted(paths))))
            issues.extend(_duplicate_of_issues(spec, path, documents[path][1], groups))
    issues.extend(_mention_issues(specs, mentions, known_stems))
    return issues


def _issue(spec: IdentitySpec, path: str, code: str, message: str, *, evidence: str = "") -> IdentityIssue:
    """Error under an enforced declaration; a warning while ``enforce`` is false (migration window)."""
    return IdentityIssue(path=path, code=code, message=message,
                         severity="error" if spec.enforce else "warning", evidence=evidence)


def _name_issues(spec: IdentitySpec, path: str) -> list[IdentityIssue]:
    prefix, slug = spec.split(path)
    if prefix is None:
        return [_issue(spec, path, "identity.prefix_missing",
                       f"Имя файла без префикса типа {spec.type_id}: ожидается "
                       f"{' или '.join(repr(p + '<слаг>') for p in sorted(spec.prefixes))}.",
                       evidence=spec.identifier(path))]
    problem = slug_problem(slug)
    if problem is not None:
        return [_issue(spec, path, "identity.slug_invalid",
                       f"Слаг {slug!r} не по форме: {problem}.", evidence=spec.identifier(path))]
    return []


def _duplicate_of_issues(spec: IdentitySpec, path: str, meta: dict[str, Any],
                         groups: Mapping[tuple[str, str, str], list[str]]) -> list[IdentityIssue]:
    if spec.duplicate_status is None or meta.get("status") != spec.duplicate_status:
        return []
    raw = meta.get(DUPLICATE_OF_FIELD)
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return [_issue(spec, path, "identity.duplicate_of_missing",
                       f"status: {spec.duplicate_status} без поля {DUPLICATE_OF_FIELD}: назовите документ, "
                       "который этот повторяет.")]
    target = identifier_value(raw)
    if target is None or target == spec.identifier(path) or not groups.get(
            (spec.type_id, spec.scope_key(path), target)):
        return [_issue(spec, path, "identity.duplicate_of_unresolved",
                       f"{DUPLICATE_OF_FIELD}: {raw!r} не называет другой документ типа {spec.type_id} "
                       "в той же области.", evidence=str(raw))]
    return []


def _mention_issues(specs: Mapping[str, IdentitySpec], mentions: Mapping[str, list[tuple[str, int, int]]],
                    known_stems: set[str]) -> list[IdentityIssue]:
    prefixes = sorted({p for spec in specs.values() for p in spec.prefixes}, key=len, reverse=True)
    issues: list[IdentityIssue] = []
    for path in sorted(mentions):
        for word, line, column in mentions[path]:
            prefix = next((p for p in prefixes if word.startswith(p)), None)
            if prefix is None or word in known_stems or slug_problem(word[len(prefix):]) is not None:
                continue
            issues.append(IdentityIssue(path=path, code="identity.mention_unresolved", severity="warning",
                                        message=f"Упоминание {word!r}: документа с таким именем нет.",
                                        location={"line": line, "column": column}, evidence=word))
    return issues
