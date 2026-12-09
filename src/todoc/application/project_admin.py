"""Use-cases of the ``todoc project`` group (plan multi-project-workspace, tasks 7–8).

Read side: the project inventory and the effective scope. Write side:
``project init`` (one ``commit_sources`` event, then index publication) and
the window commands ``use|add|remove|focus`` (one atomic ``state.json`` write
through :func:`set_vars`). Every write is preview-first: without ``apply`` the
same plan is computed and nothing changes.
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from todoc.adapters.filesystem.locks import directory_lock
from todoc.application.folder_config import load_folder_configs
from todoc.application.paging import selection_key
from todoc.application.project_scope import (CORE_PROJECT, PROJECTS_DIR, EffectiveScope, dataset_layout,
                                             list_projects, plan_scope_change, project_of, project_rank,
                                             resolve_scope, scope_meta)
from todoc.application.source_commit import SourceChange, commit_sources, publish_sources
from todoc.application.state import load_state, set_vars
from todoc.application.validator import entries_outside_projects
from todoc.domain.projects import is_valid_slug
from todoc.errors import ConflictError, ValidationError

if TYPE_CHECKING:
    from todoc.service import DatasetContext

#: Folders of a fresh project (created empty next to the committed files).
SCAFFOLD_DIRS: tuple[str, ...] = ("harness/skills", "harness/flows", "harness/rules", "ideas", "plan",
                                  "state", "tasks")
WINDOW_ACTIONS: tuple[str, ...] = ("use", "add", "remove", "focus")


def _related(ctx: DatasetContext) -> dict[str, list[str]]:
    configs, _diags = load_folder_configs(ctx.root, ignore_matcher=ctx.ignore_matcher, prefix=PROJECTS_DIR)
    return {project_of(path) or "": list(config.related_projects) for path, config in configs.items()
            if path.count("/") == 1}


def project_inventory(ctx: DatasetContext, scope: EffectiveScope) -> list[dict[str, Any]]:
    """One row per existing project: passport fields, scope markers, document count."""
    configs, _diags = load_folder_configs(ctx.root, ignore_matcher=ctx.ignore_matcher, prefix=PROJECTS_DIR)
    counts: dict[str, int] = {}
    for doc in ctx.read_index(sections=()).get("documents", []):
        slug = project_of(doc["path"])
        if slug is not None:
            counts[slug] = counts.get(slug, 0) + 1
    rows = []
    for slug in list_projects(ctx.root):
        config = configs.get(f"{PROJECTS_DIR}/{slug}")
        rows.append({
            "project": slug, "path": f"{PROJECTS_DIR}/{slug}",
            "title": config.title if config else slug, "description": config.description if config else "",
            "related_projects": list(config.related_projects) if config else [],
            "focus": slug == scope.focus_project, "active": slug in scope.active_projects,
            "core": slug == CORE_PROJECT, "documents": counts.get(slug, 0),
        })
    rows.sort(key=lambda row: (project_rank(scope, row["project"]) if row["active"] else (4, ""), row["project"]))
    return rows


def scope_summary(ctx: DatasetContext, scope: EffectiveScope) -> dict[str, Any]:
    """``project show``: the scope plus the related projects the focus does not yet see."""
    related = _related(ctx) if scope.layout == "projects" else {}
    pending = [slug for slug in related.get(scope.focus_project or "", [])
               if slug in list_projects(ctx.root) and slug not in scope.active_projects]
    return {**scope_meta(scope), "projects": len(list_projects(ctx.root)), "not_connected_related": pending}


# --- window commands -------------------------------------------------------------


def run_window_command(ctx: DatasetContext, action: str, slugs: tuple[str, ...], *, with_related: bool = False,
                       apply: bool = False, if_hash: str | None = None) -> dict[str, Any]:
    """Preview or apply ``project use|add|remove|focus`` for one dataset."""
    change = plan_scope_change(ctx.root, ctx.dataset_id, action, slugs, related=_related(ctx),
                               with_related=with_related, dataset=ctx.dataset)
    previous = {key: load_state(ctx.dataset_id)["vars"].get(key) for key in change["vars"]}
    plan_hash = selection_key([ctx.dataset_id, "project", action, previous, change["vars"]])
    if if_hash is not None and if_hash != plan_hash:
        raise ConflictError("The project plan is stale: request a new preview.", "write.hash_mismatch")
    if apply:
        set_vars(ctx.dataset_id, change["vars"])
    scope = resolve_scope(ctx.root, ctx.dataset_id, env={}, dataset=ctx.dataset) if apply else None
    result = {"action": action, "focus_project": change["focus_project"],
              "active_projects": change["active_projects"], "previous": previous, "vars": change["vars"],
              "not_connected_related": change["not_connected_related"], "plan_hash": plan_hash, "applied": apply}
    if scope is not None:
        result["scope_source"] = scope.source
    return result


# --- project init ------------------------------------------------------------------


@dataclass(frozen=True)
class ProjectInitPlan:
    project: str
    files: tuple[SourceChange, ...]
    dirs: tuple[str, ...]
    plan_hash: str
    #: bug-project-init-flat-layout-hides-corpus: the first project of an undeclared flat dataset switches the layout to
    #: ``projects`` and hides everything outside ``projects/`` from the default window.
    layout_switch: dict[str, Any] | None = None


def _layout_switch(ctx: DatasetContext) -> dict[str, Any] | None:
    """What the first ``projects/<slug>/`` would hide (``None`` when nothing changes).

    Only an implicit flat layout switches: an explicit ``dataset.json`` ``layout`` wins
    over the folder, and a dataset without data outside ``projects/`` loses nothing.
    """
    if ctx.dataset.get("layout") is not None or dataset_layout(ctx.root, ctx.dataset) != "legacy_flat":
        return None
    entries = entries_outside_projects(ctx.root, ignore_matcher=ctx.ignore_matcher)
    if not entries:
        return None
    documents = sum(1 for doc in ctx.read_index(sections=())["documents"]
                    if not str(doc.get("path") or "").startswith(f"{PROJECTS_DIR}/"))
    return {"from": "legacy_flat", "to": PROJECTS_DIR, "entries_outside": entries,
            "documents_outside": documents}


def _home_markdown(title: str, slug: str) -> str:
    return (f"---\ntitle: {json.dumps(title, ensure_ascii=False)}\n---\n\n# {title}\n\n"
            f"Домашняя страница проекта `{slug}`: цель, карта разделов и ссылки на активные планы.\n\n"
            "- `harness/` — скилы, флоу и правила проекта.\n"
            "- `ideas/`, `plan/`, `tasks/`, `state/` — рабочие разделы.\n")


def plan_project_init(ctx: DatasetContext, slug: str, title: str | None = None,
                      description: str | None = None) -> ProjectInitPlan:
    """Create-only scaffold of ``projects/<slug>/`` (pure; checks layout-independent)."""
    if not is_valid_slug(slug):
        raise ValidationError(f"Invalid project slug {slug!r}: use [a-z0-9] joined by '-'.", "project.invalid_slug")
    base = f"{PROJECTS_DIR}/{slug}"
    if (ctx.root / base).exists():
        raise ConflictError(f"Project already exists: {base}.", "project.exists")
    title = title or slug
    config: dict[str, Any] = {"schema_version": 1, "title": title}
    if description:
        config["description"] = description
    files = (
        SourceChange(f"{base}/.config.json", None,
                     (json.dumps(config, ensure_ascii=False, indent=2) + "\n").encode("utf-8")),
        SourceChange(f"{base}/HOME.md", None, _home_markdown(title, slug).encode("utf-8")),
    )
    dirs = tuple(f"{base}/{rel}" for rel in SCAFFOLD_DIRS)
    switch = _layout_switch(ctx)
    plan_hash = selection_key([ctx.dataset_id, "project init", slug,
                               [[change.path, change.after.decode("utf-8")] for change in files if change.after],
                               list(dirs), switch is not None])
    return ProjectInitPlan(slug, files, dirs, plan_hash, switch)


def apply_project_init(ctx: DatasetContext, plan: ProjectInitPlan, *, if_hash: str | None = None,
                       allow_layout_switch: bool = False) -> dict[str, Any]:
    """Write the scaffold under the projects lock: one history event, then index publication.

    A layout switch (bug-project-init-flat-layout-hides-corpus) needs explicit consent: without ``allow_layout_switch``
    nothing is written and ``project.layout_switch`` points to ``migrate-flat``.
    """
    with directory_lock(ctx.root / ".todoc" / "locks" / "projects.lock"):
        live = plan_project_init(ctx, plan.project, *_plan_identity(plan))
        expected = if_hash if if_hash is not None else plan.plan_hash
        if live.plan_hash != expected:
            raise ConflictError("The project plan is stale: request a new preview.", "write.hash_mismatch")
        if live.layout_switch is not None and not allow_layout_switch:
            raise ValidationError(
                f"The first project switches the flat layout to projects: "
                f"{live.layout_switch['documents_outside']} document(s) outside projects/ would leave the "
                f"default window. Move them first (todoc project migrate-flat --into <slug>) or pass "
                f"--allow-layout-switch.", "project.layout_switch")
        result = commit_sources(ctx, live.files, kind="project.init", change_id=f"project-init:{plan.project}:{uuid.uuid4().hex}",
                                metadata={"project": plan.project})
        for rel in live.dirs:
            (ctx.root / rel).mkdir(parents=True, exist_ok=True)
        result = {**result, **publish_sources(ctx, live.files)}
    result.pop("index", None)
    return result


def _plan_identity(plan: ProjectInitPlan) -> tuple[str, str | None]:
    config = json.loads(plan.files[0].after or b"{}")
    return config.get("title"), config.get("description")
