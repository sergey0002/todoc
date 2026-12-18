"""Skills vault of todoc: a thin adapter over the ``skill-manager`` package.

Skill mechanics (scan, standard checks, slice and cascade of the tree, the text
tree, verified read, dispatcher attach, offline import) live in exactly one
place — the package (plan skill-manager, phase C). This module keeps what is
todoc's own: project layers of a projects dataset, ``.todocignore`` and
``.config.json`` of folders, paths relative to DATA_ROOT, plan-hash formulas,
the house diagnostic shape and the mapping of package errors to todoc errors.

Files are the truth, the tree is derived (P1): every call walks the vault live —
no persistent skills index. The engine never picks a skill and never executes
``scripts/``. Mute is a naming convention, not deletion: a ``!``-prefixed folder
keeps a standard-valid ``name`` inside.
"""

from __future__ import annotations

import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from importlib import resources
from pathlib import Path, PurePosixPath
from typing import Any, Callable

from skill_manager import AttachPlan as PackageAttachPlan
from skill_manager import SectionMeta, SkillError, SkillInfo
from skill_manager import apply_attach as package_apply_attach
from skill_manager import apply_install, check_duplicates, effective_name, lint_skills, load_profile, match_skills, \
    plan_install, render_tree_text, resolve_skill, scan_vault, section_sort_key, skills_fold, validate_vault, \
    vault_counts, within_depth
from skill_manager import plan_attach as package_plan_attach
from skill_manager import read_skill as package_read_skill

from todoc.adapters.filesystem.ignore import IgnoreMatcher, load_ignore_matcher
from todoc.adapters.filesystem.scanner import is_within_root
from todoc.adapters.formats.markdown import parse_markdown
from todoc.application.documents import normalize_scope
from todoc.application.folder_config import load_folder_configs
from todoc.application.paging import selection_key
from todoc.application.policy import resolve_output_within
from todoc.application.visibility import disabled_folders, disabled_reason_for_path, select
from todoc.errors import (EXIT_OPERATION, EXIT_USAGE, AccessError, ConflictError, IncompleteError, TodocError,
                          ValidationError)

__all__ = ["SkillInfo", "effective_name", "render_tree_text", "section_sort_key", "skills_fold"]

_ERROR_CLASSES: dict[str, Callable[[str, str], TodocError]] = {
    "validation": ValidationError, "access": AccessError, "conflict": ConflictError, "incomplete": IncompleteError,
}


def to_todoc_error(exc: SkillError) -> TodocError:
    """Package error → todoc error of the same kind; ``code`` and ``message`` are kept."""
    make = _ERROR_CLASSES.get(exc.kind)
    if make is not None:
        return make(exc.message, exc.code)
    return TodocError(exc.message, EXIT_USAGE if exc.kind == "usage" else EXIT_OPERATION, exc.code)


def _front_matter(text: str) -> Any:
    """Front matter port of the package: todoc's own markdown parser."""
    return parse_markdown(text).front_matter


def _house(diag: dict[str, Any]) -> dict[str, Any]:
    """House diagnostic shape (cf. Diagnostic.to_dict) without dataset binding."""
    return {"dataset_id": "", "id": "", **diag}


def _ignore_port(vault_root: Path, ignore_matcher: IgnoreMatcher | None, vault_rel: str) -> Callable[[str], bool]:
    """``.todocignore`` as the package ignore port: the dataset matcher, else the vault's own rules."""
    if ignore_matcher is None:
        matcher, _ = load_ignore_matcher(vault_root)
        prefix = ""
    else:
        matcher, prefix = ignore_matcher, vault_rel
    return lambda rel: matcher.has_rules and matcher.is_ignored(f"{prefix}/{rel}" if prefix else rel)


#: Project skills vault inside ``projects/<slug>/`` (multi-project task 15).
PROJECT_VAULT = "harness/skills"


@dataclass(frozen=True)
class SkillLayer:
    """A skill of one project layer; ``skill`` paths are DATA_ROOT-relative."""

    skill: SkillInfo
    project: str
    vault: str
    shadowed_by: str | None


def project_vault(project: str) -> str:
    return f"projects/{project}/{PROJECT_VAULT}"


def disabled_harness(root: Path, projects: tuple[str, ...], *,
                     ignore_matcher: IgnoreMatcher | None = None) -> set[str]:
    """Union of ``disabled_harness`` ids from the passports of ``projects``."""
    configs, _diags = load_folder_configs(root / "projects", ignore_matcher=ignore_matcher, prefix="projects")
    return {item for slug in projects for item in (configs[slug].disabled_harness if slug in configs else ())}


def scan_skill_layers(root: Path, scope: Any, *, ignore_matcher: IgnoreMatcher | None = None
                      ) -> tuple[list[SkillLayer], list[dict[str, Any]]]:
    """Skills of every active project, in scope order (focus → others → core), §4.1 K.

    A skill disabled by a passport (``doc:<SKILL.md>`` in ``disabled_harness``) is
    left out; the first visible skill of a name wins and later ones carry
    ``shadowed_by`` (its folder). Diagnostics paths are DATA_ROOT-relative.
    """
    disabled = disabled_harness(root, scope.active_projects, ignore_matcher=ignore_matcher)
    layers: list[SkillLayer] = []
    diags: list[dict[str, Any]] = []
    owner: dict[str, str] = {}
    for project in scope.active_projects:
        vault = project_vault(project)
        found, findings = scan_skills(root / vault, ignore_matcher=ignore_matcher, vault_rel=vault)
        diags.extend({**finding, "path": f"{vault}/{finding['path']}"} for finding in findings)
        for skill in found:
            rebased = replace(skill, path=f"{vault}/{skill.path}", skill_md=f"{vault}/{skill.skill_md}",
                              section=f"{vault}/{skill.section}" if skill.section else vault)
            if f"doc:{rebased.skill_md}" in disabled:
                continue
            shadowed_by = None if skill.muted else owner.setdefault(skill.name, rebased.path)
            layers.append(SkillLayer(rebased, project, vault,
                                     None if shadowed_by == rebased.path else shadowed_by))
    return layers, diags


def scan_skills(vault_root: Path, *, ignore_matcher: IgnoreMatcher | None = None,
                vault_rel: str = "skills") -> tuple[list[SkillInfo], list[dict[str, Any]]]:
    """Walk the vault live (package scanner), return ``(skills, per-file diagnostics)``.

    Without ``ignore_matcher`` the vault's own ``.todocignore`` applies, as before.
    """
    if not vault_root.is_dir():
        return [], []
    skills, diags = scan_vault(vault_root, parse_front_matter=_front_matter,
                               ignore=_ignore_port(vault_root, ignore_matcher, vault_rel))
    return skills, [_house(d) for d in diags]


def validate_skills(vault_root: Path, skills: list[SkillInfo]) -> list[dict[str, Any]]:
    """Cross-file checks that per-file scanning cannot see (duplicate names)."""
    return [_house(d) for d in check_duplicates(skills)]


#: Vault profile inside a skills vault (skill-manager public format).
PROFILE_FILE = ".skill-manager/profile.json"


def _data_path(vault_rel: str, inner: str) -> str:
    """DATA_ROOT-relative path from a vault-relative path."""
    clean = vault_rel.rstrip("/")
    if clean in ("", "."):
        return inner
    return f"{clean}/{inner}"


def _profile_warning(vault_rel: str, message: str) -> dict[str, Any]:
    """House warning for a malformed skill-manager profile; the selection keeps working."""
    return _house({
        "code": "skills.profile_invalid",
        "severity": "warning",
        "path": _data_path(vault_rel, PROFILE_FILE),
        "message": message,
        "location": {},
        "evidence": "",
        "suggested_fixes": [
            "Проверьте JSON профиля .skill-manager/profile.json (schema_version 1, корректные записи disabled).",
            "Пока профиль битый, выключение скилов из него не учитывается; исправьте и повторите команду.",
        ],
    })


def profile_disabled_skill_dirs(
    root: Path,
    vaults: Iterable[str],
    *,
    skills_by_vault: Mapping[str, Sequence[tuple[str, str]]] | None = None,
    ignore_matcher: IgnoreMatcher | None = None,
) -> tuple[set[str], list[dict[str, Any]]]:
    """DATA_ROOT-relative skill folders disabled by global ``skill-manager`` profile entries.

    Only ``kind == "skill"`` entries without ``role``/``target`` narrow the whole
    todoc selection (the CLI has no role/target to narrow them to). Each vault has
    its own profile; a broken profile yields a ``skills.profile_invalid`` warning
    and contributes no disabled folders, so --include-disabled/--disabled-only and
    ordinary selections stay usable. ``skills_by_vault`` maps a vault rel-path to
    ``(name, DATA_ROOT-relative skill folder)`` pairs already scanned by the caller
    (project layers); without it the vault is scanned only when the profile really
    disables something.
    """
    root = Path(root)
    preloaded = {normalize_scope(str(key)): list(value) for key, value in (skills_by_vault or {}).items()}
    paths: set[str] = set()
    warnings: list[dict[str, Any]] = []
    for raw_vault in dict.fromkeys(str(item) for item in vaults):
        vault_rel = normalize_scope(raw_vault)
        vault_root = root if vault_rel == "." else root / vault_rel
        if not vault_root.is_dir():
            continue
        try:
            profile = load_profile(vault_root)
        except SkillError as exc:
            warnings.append(_profile_warning(vault_rel, exc.message))
            continue
        names = {entry.name for entry in profile.disabled
                 if entry.kind == "skill" and entry.role is None and entry.target is None}
        if not names:
            continue
        pairs = preloaded.get(vault_rel)
        if pairs is None:
            scanned, _diags = scan_skills(vault_root, ignore_matcher=ignore_matcher, vault_rel=vault_rel)
            pairs = [(skill.name, _data_path(vault_rel, skill.path)) for skill in scanned]
        paths.update(path for name, path in pairs if name in names)
    return paths, warnings


# --- use-cases of ``todoc skills *`` (bug-skills-handlers-not-extracted-from-cli) ---------------------------------
#
# Перенос из ``cli.py`` буквальный: порядок проверок и исключений сохранён.
# Обработчики CLI только разбирают опции, проверяют CAS, собирают envelope и
# ``next_actions``. Сигнатуры зафиксированы планом skill-manager (Задача 3):
# фаза C подменяет реализацию, а не сигнатуры.

#: Порог живого скана: больше — предупреждение в stderr вместо индекса.
LARGE_VAULT = 500

_LOST_SOURCE_CODES = ("skills.missing_front_matter", "access.outside_data_root")


@dataclass(frozen=True)
class TreeRequest:
    vault: str
    within: str
    query: str | None
    show_all: bool
    max_depth: int
    #: ``EffectiveScope`` of a projects dataset → project layers instead of one vault (task 15).
    scope: Any = None
    #: Visibility mode (toggleable-rules, task 4): hide|include|only; None → include if show_all else hide.
    disabled_mode: str | None = None


@dataclass
class TreeResult:
    items: list[dict[str, Any]]            # id, name, path, section, description, muted, refs, scripts, assets
    folders: list[dict[str, Any]]          # path, count (каскадный), collapsed, title, description
    counts: dict[str, int]                 # skills, sections, muted — по всему vault
    section_meta: dict[str, dict[str, Any]]
    warnings: list[dict[str, Any]]         # находки сканера в срезе, severity="warning"
    lost_source: list[dict[str, Any]]      # skills.missing_front_matter / access.outside_data_root → exit 6
    config_diags: list[dict[str, Any]]
    large_vault: bool                      # > LARGE_VAULT скилов → предупреждение в stderr
    hidden_disabled: int = 0               # сколько выключенных скилов скрыто режимом hide

    @property
    def cascade(self) -> dict[str, int]:
        return {folder["path"]: folder["count"] for folder in self.folders}

    @property
    def collapsed(self) -> set[str]:
        return {folder["path"] for folder in self.folders if folder["collapsed"]}


@dataclass
class SkillRead:
    skill_path: str
    skill_md: str
    name: str
    description: str
    muted: bool
    content: str
    hash: str
    truncated: bool
    source_len: int
    guided_example_included: bool = False


#: Optional worked example of a skill, appended by ``skills read --mode guided`` (plan bmad §4.2).
WORKED_EXAMPLE = "references/worked-example.md"
GUIDANCE_MODES: tuple[str, ...] = ("auto", "compact", "guided")


@dataclass
class AttachPlan:
    dest: Path
    root: Path
    files: dict[str, tuple[bytes, str | None]]
    manifest: list[dict[str, Any]]
    plan_hash: str


@dataclass
class ImportPlan:
    vault: str
    section: str
    vault_root: Path
    src: Path
    imported: list[dict[str, str]]
    adopted: list[str]
    skipped: list[dict[str, str]]
    targets: list[tuple[Path, Path]]
    manifest: list[dict[str, Any]]
    plan_hash: str
    #: the package plan behind this view (``apply_import`` writes by it)
    install: Any = field(default=None, repr=False)


def _vault_relative(section: str, vault: str) -> str:
    """Section path inside its vault: ``projects/core/harness/skills/process`` → ``process``."""
    return section[len(vault) + 1:] if section.startswith(vault + "/") else ""


def build_skills_tree(ctx: Any, req: TreeRequest) -> tuple[Path, TreeResult]:
    """Живой скан vault и срез дерева (P1: без индекса).

    Срез (``within``, мьют, ``query``) отделён от глубины (bug-skills-tree-depth-hides-sections): глубина
    ограничивает только строки скилов, разделы глубже неё сворачиваются. Выключенные скилы
    (мьют, ``enabled: false`` папки/профиля, глобальный профиль skill-manager) скрыты по
    умолчанию и видны с ``include``/``only`` (план toggleable-rules, задача 4).
    """
    scope = normalize_scope(req.within or ".")
    layer_meta: dict[str, dict[str, Any]] = {}
    depth = req.max_depth
    skills_by_vault: dict[str, list[tuple[str, str]]] = {}
    if req.scope is not None:  # слои проектов: пути от DATA_ROOT, корневой vault не нужен
        vault_root = ctx.root
        layers, scan_diags = scan_skill_layers(ctx.root, req.scope, ignore_matcher=ctx.ignore_matcher)
        skills_list = [layer.skill for layer in layers]
        # bug-skills-tree-project-layers-depth: глубина и счётчик разделов — от корня хранилища проекта, а не от DATA_ROOT;
        # уровни префикса projects/<slug>/harness/skills, не покрытые within, глубину не тратят.
        depth += max(0, len(PurePosixPath(project_vault("x")).parts) - len(PurePosixPath(scope).parts))
        counted = [replace(layer.skill, section=_vault_relative(layer.skill.section, layer.vault))
                   for layer in layers]
        layer_meta = {layer.skill.path: {"project": layer.project, "shadowed_by": layer.shadowed_by}
                      for layer in layers}
        vault_configs, config_diags = {}, []
        for project in req.scope.active_projects:
            vault = project_vault(project)
            configs, diags = load_folder_configs(ctx.root / vault, ignore_matcher=ctx.ignore_matcher, prefix=vault)
            vault_configs.update({f"{vault}/{rel}": fc for rel, fc in configs.items()})
            config_diags.extend({**diag, "path": f"{vault}/{diag['path']}"} for diag in diags)
        for layer in layers:
            skills_by_vault.setdefault(layer.vault, []).append((layer.skill.name, layer.skill.path))
        vaults = [project_vault(slug) for slug in req.scope.active_projects]
        data_paths = {skill.path: skill.path for skill in skills_list}
    else:
        vault_root = resolve_output_within(ctx.root, req.vault)
        vault_rel = vault_root.relative_to(ctx.root).as_posix()
        prefix = "" if vault_rel == "." else vault_rel
        skills_list, scan_diags = scan_skills(vault_root, ignore_matcher=ctx.ignore_matcher, vault_rel=prefix)
        if not vault_root.is_dir():
            raise TodocError(f"Хранилище скилов не найдено: {req.vault}/ (DATA_ROOT: {ctx.root})",
                             EXIT_OPERATION, "skills.not_found")
        vault_configs, config_diags = load_folder_configs(vault_root, ignore_matcher=ctx.ignore_matcher,
                                                          prefix=prefix)
        counted = skills_list
        vaults = [vault_rel]
        data_paths = {skill.path: _data_path(vault_rel, skill.path) for skill in skills_list}
        skills_by_vault[vault_rel] = [(skill.name, data_paths[skill.path]) for skill in skills_list]
    section_meta = {rel: {"title": fc.title, "description": fc.description, "order": fc.order}
                    for rel, fc in vault_configs.items()}
    search_meta = {rel: SectionMeta(rel, title=fc.title, description=fc.description,
                                    aliases=tuple(fc.aliases), tags=tuple(fc.tags))
                   for rel, fc in vault_configs.items()}
    folders_disabled = disabled_folders(load_folder_configs(ctx.root, ignore_matcher=ctx.ignore_matcher)[0])
    profile_dirs, profile_warnings = profile_disabled_skill_dirs(
        ctx.root, vaults, skills_by_vault=skills_by_vault, ignore_matcher=ctx.ignore_matcher)
    mode = req.disabled_mode or ("include" if req.show_all else "hide")
    matched_all = match_skills(skills_list, within=scope, show_all=True, query=req.query, sections=search_meta)
    reasons = {
        skill.path: disabled_reason_for_path(data_paths.get(skill.path, skill.path),
                                             disabled_folders=folders_disabled,
                                             disabled_skill_dirs=profile_dirs)
        for skill in matched_all
    }

    def item_for(skill: SkillInfo) -> dict[str, Any]:
        return {"id": f"skill:{skill.path}", "name": skill.name, "path": skill.path,
                "section": skill.section, "description": skill.description, "muted": skill.muted,
                "refs": skill.refs, "scripts": skill.scripts, "assets": skill.assets,
                **layer_meta.get(skill.path, {})}

    selected_items, hidden = select([item_for(skill) for skill in matched_all], mode,
                                    lambda item: reasons.get(item["path"]))
    marks = {item["path"]: item for item in selected_items}
    matched = [skill for skill in matched_all if skill.path in marks]
    shown = [skill for skill in matched if within_depth(skill.path, scope, depth)]
    cascade, collapsed = skills_fold(scope, depth, [s.path for s in matched])
    items = [marks[skill.path] for skill in shown]
    relevant = [finding for finding in scan_diags
                if within_depth(PurePosixPath(finding["path"]).parent.as_posix(), scope, depth)]
    folders = [{"path": path, "count": count, "collapsed": path in collapsed,
                "title": (section_meta.get(path) or {}).get("title", ""),
                "description": (section_meta.get(path) or {}).get("description", "")}
               for path, count in sorted(cascade.items())]
    counts = vault_counts(counted)
    return vault_root, TreeResult(
        items=items, folders=folders, counts=counts, section_meta=section_meta,
        warnings=[{**finding, "severity": "warning"} for finding in relevant],
        lost_source=[finding for finding in relevant if finding["code"] in _LOST_SOURCE_CODES],
        config_diags=[*config_diags, *profile_warnings], large_vault=len(skills_list) > LARGE_VAULT,
        hidden_disabled=hidden,
    )


def find_layered_skill(ctx: Any, scope: Any, path: str) -> SkillLayer | None:
    """Skill by DATA_ROOT path or vault-relative path, first in layer order (task 15)."""
    wanted = normalize_scope(path)
    if PurePosixPath(wanted).name == "SKILL.md":
        wanted = PurePosixPath(wanted).parent.as_posix()
    layers, _diags = scan_skill_layers(ctx.root, scope, ignore_matcher=ctx.ignore_matcher)
    for layer in layers:
        inner = layer.skill.path[len(layer.vault) + 1:]
        if wanted in (layer.skill.path, inner, "/".join(part.lstrip("!") for part in inner.split("/"))):
            return layer
    return None


def read_skill(ctx: Any, *, vault: str, path: str, line_range: str | None, budget: int,
               guided: bool = False) -> SkillRead:
    """Один SKILL.md с проверкой: путь в vault, хеш при чтении, метаданные не сдвинулись.

    ``guided``: если рядом со SKILL.md есть ``references/worked-example.md`` (внутри vault),
    он доклеивается через ``\\n\\n---\\n\\n`` до применения ``budget``. С ``line_range``
    пример не доклеивается: явный диапазон строк — точечное чтение SKILL.md.
    """
    vault = normalize_scope(vault)
    vault_root = resolve_output_within(ctx.root, vault)
    scope = normalize_scope(path)
    if scope.startswith(vault + "/"):
        scope = scope[len(vault) + 1:]
    if Path(scope).name == "SKILL.md":
        scope = Path(scope).parent.as_posix()
    skills_list, findings = scan_skills(vault_root)
    try:
        skill = resolve_skill(skills_list, findings, scope)
        example = _worked_example(vault_root, skill.skill_md) if guided and line_range is None else None
        read = package_read_skill(vault_root, skill, line_range=line_range,
                                  budget=budget if example is None else sys.maxsize,
                                  parse_front_matter=_front_matter)
    except SkillError as exc:
        # the user-given path stays in the message, as todoc always reported it
        if exc.code == "skills.not_found":
            raise TodocError(f"Skill not found: {path}", EXIT_OPERATION, exc.code) from exc
        if exc.code == "file.unreadable":
            raise IncompleteError(f"Could not read skill file: {path}", exc.code) from exc
        raise to_todoc_error(exc) from exc
    if example is not None:
        combined = f"{read.content}\n\n---\n\n{example}"
        return SkillRead(skill_path=skill.path, skill_md=skill.skill_md, name=read.name,
                         description=read.description, muted=skill.muted, content=combined[:budget],
                         hash=read.hash, truncated=len(combined) > budget, source_len=len(combined),
                         guided_example_included=True)
    return SkillRead(skill_path=skill.path, skill_md=skill.skill_md, name=read.name, description=read.description,
                     muted=skill.muted, content=read.content, hash=read.hash, truncated=read.truncated,
                     source_len=read.source_len)


def _worked_example(vault_root: Path, skill_md: str) -> str | None:
    """Text of the skill's worked example, or None when there is none (old skills stay valid)."""
    target = (vault_root / skill_md).parent / WORKED_EXAMPLE
    if not target.is_file() or not is_within_root(vault_root, target):
        return None
    try:
        return target.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(f"Could not read worked example: {WORKED_EXAMPLE}", "file.unreadable") from exc


def plan_attach(root: Path, to_dir: str, *, force: bool) -> AttachPlan:
    """План установки диспетчера: пакетная папка ``todoc/`` с ``{ROOT}`` → DATA_ROOT."""
    root_resolved = Path(root).resolve()
    package = resources.files("todoc") / "data" / "agent-skill" / "todoc"
    with resources.as_file(package) as package_dir:
        try:
            plan = package_plan_attach(Path(package_dir), Path(to_dir), name="todoc",
                                       substitutions={"{ROOT}": str(root_resolved)}, force=force)
        except SkillError as exc:
            raise to_todoc_error(exc) from exc
    plan_hash = selection_key([str(root_resolved), str(plan.dest), plan.manifest])
    return AttachPlan(dest=plan.dest, root=root_resolved, files=plan.files, manifest=plan.manifest,
                      plan_hash=plan_hash)


def apply_attach(plan: AttachPlan, *, force: bool) -> None:
    """Запись по плану: цель не сменилась с момента плана, новые файлы — эксклюзивно."""
    try:
        package_apply_attach(PackageAttachPlan(dest=plan.dest, files=plan.files, manifest=plan.manifest,
                                               plan_hash=plan.plan_hash), force=force)
    except SkillError as exc:
        raise to_todoc_error(exc) from exc


def plan_import(ctx: Any, *, src_dir: str, skill_filter: str | None, section: str,
                vault: str, adopt: bool) -> ImportPlan:
    """План офлайн-импорта: копируются только папки со SKILL.md, без перезаписи.

    Пакет отдаёт пути от vault; здесь они пересчитываются в формат todoc:
    ``manifest[].path`` — от DATA_ROOT, ``imported[].path`` — ``vault/section/папка``,
    ``skipped[].path`` — абсолютный путь цели.
    """
    vault = normalize_scope(vault)
    section = normalize_scope(section)
    vault_root = resolve_output_within(ctx.root, vault)
    section_root = resolve_output_within(vault_root, section)
    try:
        plan = plan_install(Path(src_dir), section_root, vault_root=vault_root, skill=skill_filter, adopt=adopt)
    except SkillError as exc:
        raise to_todoc_error(exc) from exc
    manifest = [{**entry, "path": (vault_root / entry["path"]).relative_to(ctx.root).as_posix()}
                for entry in plan.manifest]
    imported = [{"name": item["name"], "path": f"{vault}/{section}/{PurePosixPath(item['path']).name}"}
                for item in plan.imported]
    skipped = [{"name": item["name"], "path": str(vault_root / item["path"])} for item in plan.skipped]
    plan_hash = selection_key([ctx.dataset_id, str(plan.src), vault, section, manifest, plan.adopted, skipped])
    return ImportPlan(vault=vault, section=section, vault_root=vault_root, src=plan.src, imported=imported,
                      adopted=plan.adopted, skipped=skipped, targets=plan.targets, manifest=manifest,
                      plan_hash=plan_hash, install=plan)


def apply_import(plan: ImportPlan) -> list[dict[str, Any]]:
    """Копирование по плану; диагностики импортированных скилов, путь от DATA_ROOT.

    Lock-файл пакета (``.skill-manager/lock.json``) todoc не пишет.
    """
    try:
        diags = apply_install(plan.install, record_lock=False, parse_front_matter=_front_matter,
                              ignore=_ignore_port(plan.vault_root, None, ""))
    except SkillError as exc:
        raise to_todoc_error(exc) from exc
    return [_house({**d, "path": f"{plan.vault}/{d['path']}"}) for d in diags]


def vault_diagnostics(root: Path, vault_rel: str = "skills", *,
                      ignore_matcher: Any = None, lint: bool = False) -> list[dict[str, Any]]:
    """Проверки пакета (``validate_vault``) для vault ``<root>/<vault_rel>``; пути от DATA_ROOT.

    Сканер и стандарт, дубликаты имён, роли, правила, наборы оценок; с ``lint`` —
    только предупреждения качества ``skills.lint_*``. Отсутствующий vault — ноль
    диагностик.
    """
    vault = root / vault_rel
    if not vault.is_dir():
        return []
    port = _ignore_port(vault, ignore_matcher, vault_rel)
    if lint:
        skills, _ = scan_vault(vault, parse_front_matter=_front_matter, ignore=port)
        diags = lint_skills(vault, skills)
    else:
        diags = validate_vault(vault, parse_front_matter=_front_matter, ignore=port)
    return [{**_house(d), "path": f"{vault_rel}/{d['path']}"} for d in diags]
