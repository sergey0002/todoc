"""Slug identity of documents (plan slug-ids-instead-of-numbers, ADR adr-slug-identity).

A doc_type that declares ``identity`` in its ``type.json`` identifies its documents by the
file name: ``<prefix><slug>.md`` — no ordinal number, so parallel branches never hand out
the same id. The identifier is the file stem; it stays the same when the document moves
to an archive folder. Pure functions only: no file system, no registry.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from todoc.domain.projects import project_of

#: Descriptor key of a doc_type that identifies its documents by slug.
IDENTITY_KEY = "identity"

#: Keys ``identity`` accepts.
IDENTITY_FIELDS: frozenset[str] = frozenset({"prefix", "scope", "legacy_field", "duplicate_status", "enforce"})

#: Uniqueness area of an identifier: one project, or the whole dataset (a series shared by projects).
IDENTITY_SCOPES: tuple[str, ...] = ("project", "dataset")

#: Slug after the prefix: lowercase ASCII words joined by single hyphens.
SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

#: Longest slug (the prefix does not count).
SLUG_MAX = 60

#: Prefix of a type: lowercase ASCII words, each followed by a hyphen (``bug-``, ``design-q-``).
PREFIX_RE = re.compile(r"(?:[a-z0-9]+-)+")


@dataclass(frozen=True)
class IdentitySpec:
    """Effective ``identity`` declaration of one doc_type."""

    type_id: str
    prefixes: tuple[str, ...]
    scope: str = "project"
    legacy_field: str | None = None
    duplicate_status: str | None = None
    enforce: bool = True
    #: Format of the type's own files; a record twin in another format (``records/documents/<id>.json``)
    #: describes the document and is not a second name.
    format: str = "markdown"

    @classmethod
    def from_descriptor(cls, type_id: str, descriptor: dict[str, Any]) -> IdentitySpec | None:
        """Spec of a well-formed declaration; ``None`` when absent or malformed (check-config reports it)."""
        value = descriptor.get(IDENTITY_KEY)
        if not isinstance(value, dict) or identity_config_problems(value):
            return None
        prefix = value["prefix"]
        prefixes = (prefix,) if isinstance(prefix, str) else tuple(prefix)
        return cls(type_id=type_id, prefixes=prefixes,
                   scope=value.get("scope", "project"), legacy_field=value.get("legacy_field"),
                   duplicate_status=value.get("duplicate_status"), enforce=value.get("enforce", True),
                   format=descriptor.get("format") or "markdown")

    def identifier(self, rel_path: str) -> str:
        """File stem: the identifier of the document at ``rel_path``."""
        return PurePosixPath(rel_path).stem

    def split(self, rel_path: str) -> tuple[str | None, str]:
        """``(prefix, slug)`` of the file name; prefix ``None`` when the name carries none of the type's."""
        stem = self.identifier(rel_path)
        for prefix in sorted(self.prefixes, key=len, reverse=True):  # design-q- before a shorter overlap
            if stem.startswith(prefix):
                return prefix, stem[len(prefix):]
        return None, stem

    def scope_key(self, rel_path: str) -> str:
        """Uniqueness area of ``rel_path``: its project, or ``""`` for the whole dataset."""
        if self.scope == "dataset":
            return ""
        return project_of(rel_path) or ""

    def name_for(self, slug: str) -> str:
        """Identifier for a ``--slug`` value: kept when it already carries a type prefix, else the first prefix."""
        if any(slug.startswith(prefix) for prefix in self.prefixes):
            return slug
        return f"{self.prefixes[0]}{slug}"


def slug_problem(slug: str) -> str | None:
    """Why ``slug`` is not a valid identity slug, or ``None``."""
    if not slug:
        return "пустой слаг"
    if not SLUG_RE.fullmatch(slug):
        return "слаг — латиница в нижнем регистре, цифры и одиночные дефисы"
    if len(slug) > SLUG_MAX:
        return f"слаг длиннее {SLUG_MAX} знаков ({len(slug)})"
    return None


def identity_config_problems(value: Any) -> list[str]:
    """Shape problems of an ``identity`` declaration (empty list = well-formed)."""
    if not isinstance(value, dict):
        return ["identity must be an object of prefix, scope, legacy_field, duplicate_status, enforce."]
    problems = [f"identity: unknown field {key!r} (allowed: {', '.join(sorted(IDENTITY_FIELDS))})."
                for key in sorted(set(value) - IDENTITY_FIELDS)]
    prefix = value.get("prefix")
    prefixes = [prefix] if isinstance(prefix, str) else prefix
    if (not isinstance(prefixes, list) or not prefixes
            or not all(isinstance(p, str) and PREFIX_RE.fullmatch(p) for p in prefixes)):
        problems.append("identity.prefix must be a prefix like 'bug-' (lowercase words, each ending with '-') "
                        "or a non-empty list of them.")
    if value.get("scope", "project") not in IDENTITY_SCOPES:
        problems.append(f"identity.scope must be one of: {', '.join(IDENTITY_SCOPES)}.")
    for key in ("legacy_field", "duplicate_status"):
        if key in value and (not isinstance(value[key], str) or not value[key].strip()):
            problems.append(f"identity.{key} must be a non-empty string.")
    if not isinstance(value.get("enforce", True), bool):
        problems.append("identity.enforce must be true or false.")
    return problems

