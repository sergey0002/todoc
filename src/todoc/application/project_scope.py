"""Multi-project scope: layout detection and the effective project window.

Plan ``multi-project-workspace`` (tasks 1, 4, 6). Ownership of a path is
lexical (:func:`project_of`); the *window* of visible projects is resolved
from one source in strict precedence: CLI flags → ``TODOC_PROJECT(S)`` →
``state.json`` → default (``core`` only). A flat dataset (``legacy_flat``)
never gets a scope: every check here is a no-op for it.

Nothing in this module writes; :func:`plan_scope_change` only computes the
state variables a ``todoc project`` command would store.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Mapping

from todoc.application.state import load_state
from todoc.domain.projects import CORE_PROJECT, PROJECTS_DIR, is_valid_slug, project_of, project_relative
from todoc.errors import AccessError, ValidationError

__all__ = [
    "CORE_PROJECT", "PROJECTS_DIR", "EffectiveScope", "Layout", "dataset_layout", "group_by_project",
    "list_projects", "parse_projects", "plan_scope_change", "project_of", "project_rank", "project_relative",
    "resolve_scope", "scope_allows", "scope_meta",
]

Layout = Literal["projects", "legacy_flat"]
LAYOUTS: tuple[str, ...] = ("projects", "legacy_flat")
CURRENT_KEY = "context.current_project"
PROJECTS_KEY = "context.projects"


def dataset_layout(root: Path, dataset: Mapping[str, Any] | None = None) -> Layout:
    """Explicit ``dataset.json`` ``layout`` wins; otherwise a ``projects/`` folder means projects."""
    if dataset is None:
        try:
            dataset = json.loads((root / ".todoc" / "dataset.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            dataset = {}
    declared = dataset.get("layout") if isinstance(dataset, Mapping) else None
    if declared in LAYOUTS:
        return declared  # type: ignore[return-value]
    return "projects" if (root / PROJECTS_DIR).is_dir() else "legacy_flat"


def list_projects(root: Path) -> tuple[str, ...]:
    """Existing project slugs: valid-slug folders directly under ``projects/`` (sorted)."""
    container = root / PROJECTS_DIR
    if not container.is_dir():
        return ()
    return tuple(sorted(entry.name for entry in container.iterdir()
                        if entry.is_dir() and not entry.is_symlink() and is_valid_slug(entry.name)))


def parse_projects(value: str) -> tuple[str, ...]:
    """Split ``a|b|c``: trims, drops empties and duplicates, checks every slug."""
    out: list[str] = []
    for part in value.split("|"):
        slug = part.strip()
        if not slug:
            continue
        if not is_valid_slug(slug):
            raise ValidationError(f"Invalid project slug {slug!r}: use [a-z0-9] joined by '-'.",
                                  "project.invalid_slug")
        if slug not in out:
            out.append(slug)
    return tuple(out)


@dataclass(frozen=True)
class EffectiveScope:
    layout: Layout
    focus_project: str | None
    active_projects: tuple[str, ...]
    source: str  # "cli" | "env" | "state" | "default"
    all_projects: bool = False
    #: Slugs named by env/state that no longer exist on disk (dropped, reported).
    missing: tuple[str, ...] = field(default=())


def _order(focus: str | None, listed: tuple[str, ...], existing: tuple[str, ...], *, no_core: bool) -> tuple[str, ...]:
    """``focus → others in listed order → core``.

    ``core`` joins implicitly when it exists; ``no_core`` drops only the
    implicit join — a ``core`` named explicitly (focus or listed) stays.
    """
    order: list[str] = [focus] if focus else []
    order += [slug for slug in listed if slug not in order and slug != CORE_PROJECT]
    named = focus == CORE_PROJECT or CORE_PROJECT in listed
    if CORE_PROJECT not in order and CORE_PROJECT in existing and (named or not no_core):
        order.append(CORE_PROJECT)
    return tuple(order)


def _source_values(project: str | None, projects: str | None, all_projects: bool,
                   env: Mapping[str, str], state_vars: Mapping[str, Any]) -> tuple[str, str | None, str | None, bool]:
    if project or projects or all_projects:
        return "cli", project, projects, all_projects
    if env.get("TODOC_PROJECT") or env.get("TODOC_PROJECTS"):
        return "env", env.get("TODOC_PROJECT") or None, env.get("TODOC_PROJECTS") or None, False
    current, listed = state_vars.get(CURRENT_KEY), state_vars.get(PROJECTS_KEY)
    if current or listed:
        return "state", current or None, listed or None, False
    return "default", None, None, False


def resolve_scope(root: Path, dataset_id: str, *, project: str | None = None, projects: str | None = None,
                  all_projects: bool = False, no_core: bool = False, env: Mapping[str, str] | None = None,
                  dataset: Mapping[str, Any] | None = None) -> EffectiveScope:
    """Resolve the effective scope of one dataset (read-only).

    A slug named by a CLI flag must exist (``project.not_found``); a stale slug
    from env or state is dropped and listed in ``missing`` so that a deleted
    project never locks every command.
    """
    layout = dataset_layout(root, dataset)
    if layout == "legacy_flat":
        return EffectiveScope("legacy_flat", None, (), "default")
    existing = list_projects(root)
    state_vars = load_state(dataset_id)["vars"] if not (project or projects or all_projects) else {}
    source, focus_raw, listed_raw, everything = _source_values(
        project, projects, all_projects, os.environ if env is None else env, state_vars)
    focus_list = parse_projects(focus_raw) if focus_raw else ()
    listed = parse_projects(listed_raw) if listed_raw else ()
    absent = tuple(slug for slug in dict.fromkeys(focus_list + listed) if slug not in existing)
    if absent and source == "cli":
        raise ValidationError(f"Project not found: {', '.join(absent)} (see todoc project list).",
                              "project.not_found")
    focus = next((slug for slug in focus_list if slug not in absent), None)
    listed = tuple(slug for slug in listed if slug not in absent)
    if focus is None and listed and source != "state":
        focus = next((slug for slug in listed if slug != CORE_PROJECT), listed[0])
    if everything:
        rest = tuple(slug for slug in existing if slug != CORE_PROJECT)
        active = _order(focus, rest + ((CORE_PROJECT,) if CORE_PROJECT in existing else ()), existing,
                        no_core=False)
        return EffectiveScope("projects", focus, active, source, True, absent)
    return EffectiveScope("projects", focus, _order(focus, listed, existing, no_core=no_core), source,
                          False, absent)


def scope_allows(scope: EffectiveScope, project: str | None) -> bool:
    if scope.all_projects:
        return True
    if project is None:
        return scope.layout == "legacy_flat"
    return project in scope.active_projects


def project_rank(scope: EffectiveScope, project: str | None) -> tuple[int, str]:
    """Sort key: focus → other active (by slug) → core → outside any project."""
    if project is None:
        return (3, "")
    if project == scope.focus_project:
        return (0, "")
    if project == CORE_PROJECT:
        return (2, CORE_PROJECT)
    return (1, project)


def group_by_project(items: list[dict[str, Any]], scope: EffectiveScope,
                     totals: Mapping[str | None, int] | None = None) -> list[dict[str, Any]]:
    """Non-empty groups in rank order; items keep their order inside a group.

    ``totals`` gives each project's size in the whole filtered selection (not
    just this page); without it a group's total is its page count.
    """
    groups: dict[str | None, list[dict[str, Any]]] = {}
    for item in items:
        groups.setdefault(item.get("project"), []).append(item)
    ordered = sorted(groups, key=lambda slug: project_rank(scope, slug))
    return [{"project": slug, "total": (totals or {}).get(slug, len(groups[slug])), "items": groups[slug]}
            for slug in ordered]


def scope_meta(scope: EffectiveScope) -> dict[str, Any]:
    """Fields added to ``meta.scope`` of a scoped command."""
    meta: dict[str, Any] = {"layout": scope.layout, "focus_project": scope.focus_project,
                            "active_projects": list(scope.active_projects), "scope_source": scope.source,
                            "all_projects": scope.all_projects}
    if scope.missing:
        meta["missing_projects"] = list(scope.missing)
    return meta


def _require_projects_layout(root: Path, dataset: Mapping[str, Any] | None) -> tuple[str, ...]:
    if dataset_layout(root, dataset) != "projects":
        raise ValidationError("The dataset has a flat layout: there are no projects to select "
                              "(create projects/<slug>/ with todoc project init).", "layout.not_projects")
    return list_projects(root)


def _require_existing(slugs: tuple[str, ...], existing: tuple[str, ...]) -> None:
    absent = [slug for slug in slugs if slug not in existing]
    if absent:
        raise ValidationError(f"Project not found: {', '.join(absent)} (see todoc project list).",
                              "project.not_found")


def plan_scope_change(root: Path, dataset_id: str, action: str, slugs: tuple[str, ...], *,
                      related: Mapping[str, list[str]] | None = None, with_related: bool = False,
                      dataset: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """New ``context.*`` values for ``project use|add|remove|focus`` (pure; nothing is written).

    State keeps the explicit window (without the implicit ``core``) and the
    focus. Returns ``{"vars": {key: value|None}, "focus_project", "active_projects",
    "not_connected_related"}``.
    """
    if action not in ("use", "add", "remove", "focus"):
        raise ValueError(f"Unknown project window action: {action!r}")
    existing = _require_projects_layout(root, dataset)
    slugs = parse_projects("|".join(slugs))
    if not slugs:
        raise ValidationError("Name at least one project.", "project.invalid_slug")
    _require_existing(slugs, existing)
    state_vars = load_state(dataset_id)["vars"]
    focus: str | None = state_vars.get(CURRENT_KEY) or None
    window = list(parse_projects(state_vars.get(PROJECTS_KEY) or ""))
    window = [slug for slug in window if slug in existing]
    focus = focus if focus in existing else None
    links = related or {}
    if action == "use":
        focus, window = slugs[0], list(slugs)
        if with_related:
            for slug in links.get(slugs[0], []):
                if slug in existing and slug not in window:
                    window.append(slug)
    elif action == "add":
        window += [slug for slug in slugs if slug not in window]
        focus = focus or next((slug for slug in slugs if slug != CORE_PROJECT), slugs[0])
    elif action == "remove":
        if CORE_PROJECT in slugs:
            raise AccessError("core is always in the read window and cannot be removed.",
                              "project.core_protected")
        window = [slug for slug in window if slug not in slugs]
        if focus in slugs:
            focus = next((slug for slug in window if slug != CORE_PROJECT), None)
    else:  # focus
        if len(slugs) != 1:
            raise ValidationError("focus takes exactly one project.", "project.invalid_slug")
        focus = slugs[0]
        if focus not in window:
            window.append(focus)
    if focus and focus not in window:
        window.insert(0, focus)
    window_value = "|".join(window) or None
    active = _order(focus, tuple(window), existing, no_core=False)
    pending = [slug for slug in links.get(focus or "", []) if slug in existing and slug not in active]
    return {"vars": {CURRENT_KEY: focus, PROJECTS_KEY: window_value}, "focus_project": focus,
            "active_projects": list(active), "not_connected_related": pending}
