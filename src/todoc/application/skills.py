"""Skills vault scanner (open Agent Skills standard): a folder with SKILL.md is a skill.

Files are the truth, the tree is derived (P1): every call walks the vault live —
no persistent skills index. Deterministic and offline (P5): sorted traversal,
sorted output, no network. The engine never picks a skill and never executes
``scripts/`` — choosing, auditing and executing is the agent's job (план
skills-vault §4, «Границы ответственности»). Mute is a naming convention, not
deletion: a ``!``-prefixed folder keeps a standard-valid ``name`` inside; the
mute applies to placement, not content.
"""

from __future__ import annotations

import hashlib
import re
import shutil
from dataclasses import dataclass, replace
from importlib import resources
from pathlib import Path, PurePosixPath
from typing import Any

from todoc.adapters.filesystem.ignore import IgnoreMatcher, load_ignore_matcher
from todoc.adapters.filesystem.scanner import atomic_write, file_hash, is_within_root, read_verified_text
from todoc.adapters.formats.markdown import parse_markdown
from todoc.application.documents import check_line_start, normalize_scope, parse_line_range, within_depth
from todoc.application.folder_config import load_folder_configs
from todoc.application.paging import selection_key
from todoc.application.policy import resolve_output_within, within_root
from todoc.errors import (EXIT_CONFLICT, EXIT_OPERATION, AccessError, ConflictError, IncompleteError,
                          TodocError)
from todoc.output.views import project_fields

#: ``name`` по открытому стандарту Agent Skills: строчные буквы/цифры/дефисы,
#: без ведущих/хвостовых/двойных дефисов, ≤64 символов, совпадает с именем папки.
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
NAME_MAX = 64
DESC_MAX = 1024

_RESOURCE_DIRS = ("references", "scripts", "assets")


@dataclass
class SkillInfo:
    """One detected skill: metadata only, no content read into memory."""

    name: str
    path: str  # skill folder, posix, relative to the vault root
    skill_md: str  # SKILL.md path, posix, relative to the vault root
    section: str  # parent folder path ("" for a vault-top-level skill)
    description: str
    muted: bool
    refs: int
    scripts: int
    assets: int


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


def effective_name(folder: str) -> str:
    """Folder name without the mute prefix: ``!legacy-deploy`` -> ``legacy-deploy``."""
    return folder.lstrip("!")


def _diag(path: str, code: str, message: str, line: int | None = None,
          suggested_fixes: list[str] | None = None) -> dict[str, Any]:
    """House diagnostic shape (cf. Diagnostic.to_dict) without dataset binding.

    The validator wrapper fills dataset_id/id when merging into a dataset run;
    direct callers (CLI import report) embed these dicts as-is.
    """
    return {
        "dataset_id": "",
        "id": "",
        "code": code,
        "severity": "error",
        "path": path,
        "message": message,
        "location": {"line": line} if line else {},
        "evidence": "",
        "suggested_fixes": suggested_fixes or [],
    }


def _count_dir(folder: Path, name: str) -> int:
    d = folder / name
    return sum(1 for p in d.iterdir() if p.is_file()) if d.is_dir() else 0


def scan_skills(vault_root: Path, *, ignore_matcher: IgnoreMatcher | None = None,
                vault_rel: str = "skills") -> tuple[list[SkillInfo], list[dict[str, Any]]]:
    """Walk the vault, return ``(skills, per-file diagnostics)``.

    Leaf-detect: a directory containing SKILL.md is a skill; any other directory
    is a section. Sections nest arbitrarily; a skill may sit at any depth,
    including the vault root (``section == ""``). Unknown front matter keys
    (Claude Code / Hermes extensions) are ignored — we are not the only reader.
    """
    skills: list[SkillInfo] = []
    diags: list[dict[str, Any]] = []
    if not vault_root.is_dir():
        return skills, diags
    if ignore_matcher is None:
        matcher, _ = load_ignore_matcher(vault_root)
        eff_prefix = ""
    else:
        matcher = ignore_matcher
        eff_prefix = vault_rel
    for md in sorted(vault_root.rglob("SKILL.md")):
        folder = md.parent
        rel_md = md.relative_to(vault_root).as_posix()
        check_rel = f"{eff_prefix}/{rel_md}" if eff_prefix else rel_md
        if matcher.has_rules and matcher.is_ignored(check_rel):
            continue
        if not is_within_root(vault_root, md):
            diags.append(_diag(rel_md, "access.outside_data_root", "SKILL.md находится за пределами vault."))
            continue
        try:
            text = md.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            diags.append(_diag(rel_md, "skills.missing_front_matter",
                               "SKILL.md не читается как UTF-8.", 1,
                               ["Пересохраните файл в UTF-8 без BOM."]))
            continue
        try:
            doc = parse_markdown(text)
        except Exception:  # noqa: BLE001 — парсер не должен ронять скан
            diags.append(_diag(rel_md, "skills.missing_front_matter",
                               "SKILL.md не парсится как markdown.", 1,
                               ["Проверьте синтаксис front matter (YAML между ---)."]))
            continue
        fm = doc.front_matter if isinstance(doc.front_matter, dict) else {}
        if not fm:
            diags.append(_diag(rel_md, "skills.missing_front_matter",
                               "SKILL.md без валидного front matter (name/description).", 1,
                               ["Добавьте YAML front matter: name, description."]))
            continue
        name = str(fm.get("name") or "")
        desc = str(fm.get("description") or "")
        if not NAME_RE.match(name) or len(name) > NAME_MAX:
            diags.append(_diag(rel_md, "skills.bad_name",
                               f"name «{name or '∅'}» не соответствует стандарту "
                               f"(regex {NAME_RE.pattern}, ≤{NAME_MAX}).", 1,
                               [f"Переименуйте name в kebab-case латиницей и папку так же."]))
        eff = effective_name(folder.name)
        if name and name != eff:
            diags.append(_diag(rel_md, "skills.name_mismatch",
                               f"name «{name}» не совпадает с именем папки «{eff}».", 1,
                               [f"Сделайте name = «{eff}» или переименуйте папку в «{name}»."]))
        if not desc.strip():
            diags.append(_diag(rel_md, "skills.empty_description",
                               "description пуст: стандарт требует «что делает + когда».", 1,
                               ["Опишите скил одной строкой: WHAT + WHEN + NOT-WHEN."]))
        elif len(desc) > DESC_MAX:
            diags.append(_diag(rel_md, "skills.long_description",
                               f"description {len(desc)} симв. > {DESC_MAX} по стандарту.", 1,
                               ["Сократите описание; детали — в тело SKILL.md или references/."]))
        skills.append(SkillInfo(
            name=name or eff,
            path=folder.relative_to(vault_root).as_posix(),
            skill_md=rel_md,
            section=folder.parent.relative_to(vault_root).as_posix()
            if folder != vault_root and folder.parent != vault_root else "",
            description=desc,
            muted=any(part.startswith("!") for part in folder.relative_to(vault_root).parts),
            refs=_count_dir(folder, "references"),
            scripts=_count_dir(folder, "scripts"),
            assets=_count_dir(folder, "assets"),
        ))
    # Детерминизм (P5) с учётом мьюта: «!legacy-deploy» сортируется как
    # «legacy-deploy», поэтому ключ — путь без «!»-префиксов сегментов.
    skills.sort(key=lambda s: "/".join(p.lstrip("!") for p in s.path.split("/")))
    return skills, diags


def validate_skills(vault_root: Path, skills: list[SkillInfo]) -> list[dict[str, Any]]:
    """Cross-file checks that per-file scanning cannot see (duplicate names)."""
    diags: list[dict[str, Any]] = []
    seen: dict[str, SkillInfo] = {}
    for skill in skills:
        first = seen.get(skill.name)
        if first is None:
            seen[skill.name] = skill
            continue
        diags.append(_diag(
            skill.skill_md, "skills.duplicate_name",
            f"name «{skill.name}» уже занят ({first.path}); стандарт требует уникальность "
            f"по всему vault.", 1,
            [f"Переименуйте один из скилов ({first.path}, {skill.path})."]))
    return diags


# --- use-cases of ``todoc skills *`` (BUG-081) ---------------------------------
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


def section_sort_key(section: str, sec_meta: dict[str, dict[str, Any]]) -> tuple[int, str]:
    order = (sec_meta.get(section) or {}).get("order")
    return (order if isinstance(order, int) else 10**9, section)


def skills_fold(scope: str, max_depth: int, paths: list[str]) -> tuple[dict[str, int], set[str]]:
    """BUG-083: каскадные счётчики папок и свёрнутые разделы среза.

    ``cascade[folder]`` — число скилов среза строго внутри папки (по всем
    глубинам). Свёрнут раздел на границе глубины (относительная глубина ровно
    ``max_depth``), в поддереве которого есть скил глубже границы; у каждого
    такого скила ровно один предок на границе, поэтому других свёрнутых узлов нет.
    """
    base = PurePosixPath(scope)
    cascade: dict[str, int] = {}
    collapsed: set[str] = set()
    for path in paths:
        parts = PurePosixPath(path).relative_to(base).parts
        for depth in range(len(parts)):
            folder = (base / "/".join(parts[:depth])).as_posix() if depth else scope
            cascade[folder] = cascade.get(folder, 0) + 1
        if len(parts) > max_depth:
            collapsed.add((base / "/".join(parts[:max_depth])).as_posix() if max_depth else scope)
    return cascade, collapsed


def build_skills_tree(ctx: Any, req: TreeRequest) -> tuple[Path, TreeResult]:
    """Живой скан vault и срез дерева (P1: без индекса).

    Срез (``within``, мьют, ``query``) отделён от глубины (BUG-083): глубина
    ограничивает только строки скилов, разделы глубже неё сворачиваются.
    """
    scope = normalize_scope(req.within or ".")
    layer_meta: dict[str, dict[str, Any]] = {}
    if req.scope is not None:  # слои проектов: пути от DATA_ROOT, корневой vault не нужен
        vault_root = ctx.root
        layers, scan_diags = scan_skill_layers(ctx.root, req.scope, ignore_matcher=ctx.ignore_matcher)
        skills_list = [layer.skill for layer in layers]
        layer_meta = {layer.skill.path: {"project": layer.project, "shadowed_by": layer.shadowed_by}
                      for layer in layers}
        vault_configs, config_diags = {}, []
        for project in req.scope.active_projects:
            vault = project_vault(project)
            configs, diags = load_folder_configs(ctx.root / vault, ignore_matcher=ctx.ignore_matcher, prefix=vault)
            vault_configs.update({f"{vault}/{rel}": fc for rel, fc in configs.items()})
            config_diags.extend({**diag, "path": f"{vault}/{diag['path']}"} for diag in diags)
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
    base = PurePosixPath(scope)
    matched = [s for s in skills_list
               if (req.show_all or not s.muted) and PurePosixPath(s.path).is_relative_to(base)]
    section_meta = {rel: {"title": fc.title, "description": fc.description, "order": fc.order}
                    for rel, fc in vault_configs.items()}
    if req.query:
        q = req.query.lower()
        matched_sections = {rel for rel, fc in vault_configs.items()
                            if q in " ".join([fc.title, fc.description, "|".join(fc.aliases),
                                              " ".join(fc.tags)]).lower()}
        matched = [s for s in matched
                   if q in s.name.lower() or q in s.description.lower() or q in s.path.lower()
                   or any(s.section == ms or s.section.startswith(ms + "/") for ms in matched_sections)]
    shown = [skill for skill in matched if within_depth(skill.path, scope, req.max_depth)]
    cascade, collapsed = skills_fold(scope, req.max_depth, [s.path for s in matched])
    items = [{"id": f"skill:{skill.path}", "name": skill.name, "path": skill.path,
              "section": skill.section, "description": skill.description, "muted": skill.muted,
              "refs": skill.refs, "scripts": skill.scripts, "assets": skill.assets,
              **layer_meta.get(skill.path, {})}
             for skill in shown]
    relevant = [finding for finding in scan_diags
                if within_depth(PurePosixPath(finding["path"]).parent.as_posix(), scope, req.max_depth)]
    folders = [{"path": path, "count": count, "collapsed": path in collapsed,
                "title": (section_meta.get(path) or {}).get("title", ""),
                "description": (section_meta.get(path) or {}).get("description", "")}
               for path, count in sorted(cascade.items())]
    counts = {"skills": len(skills_list),
              "sections": len({s.section.split("/")[0] for s in skills_list if s.section}),
              "muted": sum(1 for s in skills_list if s.muted)}
    return vault_root, TreeResult(
        items=items, folders=folders, counts=counts, section_meta=section_meta,
        warnings=[{**finding, "severity": "warning"} for finding in relevant],
        lost_source=[finding for finding in relevant if finding["code"] in _LOST_SOURCE_CODES],
        config_diags=config_diags, large_vault=len(skills_list) > LARGE_VAULT,
    )


def render_tree_text(rows: list[dict[str, Any]], counts: dict[str, int], truncated: bool,
                     section_meta: dict[str, dict[str, Any]], fields: tuple[str, ...], *,
                     cascade: dict[str, int], collapsed: set[str]) -> str:
    """ASCII-дерево как в образце идеи: описания в stdout, [!] для мьюта.

    BUG-083: счётчик раздела — каскадный по всему срезу; раздел на границе
    глубины со скрытыми скилами печатается свёрнутым: ``имя/ — title (N) ▸``.
    """
    lines = [f"skills/  ({counts['skills']} skills, {counts['sections']} sections, "
             f"{counts['muted']} muted){' [truncated]' if truncated else ''}"]
    sections: dict[str, list[dict[str, Any]]] = {}
    for s in rows:
        sections.setdefault(s["section"], []).append(s)

    children: dict[str, set[str]] = {}
    for section in (sections.keys() | {c for c in collapsed if c != "."}) - {""}:
        parts = section.split("/")
        for i in range(len(parts)):
            children.setdefault("/".join(parts[:i]), set()).add("/".join(parts[: i + 1]))

    def _sec_key(section: str) -> tuple[int, str]:
        return section_sort_key(section, section_meta)

    def _render(node: str, depth: int) -> None:
        # глубина ограничена пре-фильтром shown (P7): узлы строятся только из
        # префиксов показанных секций и свёрнутых разделов — отсечка не нужна
        own = sorted(sections.get(node, []), key=lambda x: x["path"].lstrip("!"))
        meta = section_meta.get(node) or {}
        if node:
            # BUG-008/BUG-083: счётчик раздела каскадный — по всему срезу, включая
            # скилы глубже границы; узел печатается, даже без своих скилов и конфига
            label = f"{node.split('/')[-1]}/"
            if meta.get("title"):
                label += f" — {meta['title']}" + (f": {meta['description']}" if meta.get("description") else "")
            fold = " ▸" if node in collapsed else ""
            lines.append("  " * depth + f"{label} ({cascade.get(node, 0)}){fold}")
        for s in own:
            details = project_fields(s, fields)
            label = details.get("name", details["path"])
            if details.get("muted"):
                label = f"[!] {label}"
            description = details.get("description", "")
            lines.append("  " * (depth + 1) + f"{label}  {description}")
        for child in sorted(children.get(node, set()), key=_sec_key):
            _render(child, depth + 1)

    _render("", 0)
    return "\n".join(lines)


def find_layered_skill(ctx: Any, scope: Any, path: str) -> SkillLayer | None:
    """Skill by DATA_ROOT path or vault-relative path, first in layer order (task 15)."""
    wanted = normalize_scope(path)
    if PurePosixPath(wanted).name == "SKILL.md":
        wanted = PurePosixPath(wanted).parent.as_posix()
    layers, _diags = scan_skill_layers(ctx.root, scope, ignore_matcher=ctx.ignore_matcher)
    for layer in layers:
        inner = layer.skill.path[len(layer.vault) + 1:]
        if wanted in (layer.skill.path, inner, inner.lstrip("!")):
            return layer
    return None


def read_skill(ctx: Any, *, vault: str, path: str, line_range: str | None, budget: int) -> SkillRead:
    """Один SKILL.md с проверкой: путь в vault, хеш при чтении, метаданные не сдвинулись."""
    vault = normalize_scope(vault)
    vault_root = resolve_output_within(ctx.root, vault)
    scope = normalize_scope(path)
    if scope.startswith(vault + "/"):
        scope = scope[len(vault) + 1:]
    if Path(scope).name == "SKILL.md":
        scope = Path(scope).parent.as_posix()
    skills_list, findings = scan_skills(vault_root)
    skill = next((item for item in skills_list if item.path in (scope, f"!{scope}")), None)
    if skill is None:
        issue = next((item for item in findings
                      if item["path"] in (f"{scope}/SKILL.md", "SKILL.md" if scope == "." else "")), None)
        if issue is not None:
            raise IncompleteError(issue["message"], issue["code"])
        raise TodocError(f"Skill not found: {path}", EXIT_OPERATION, "skills.not_found")
    target = vault_root / skill.skill_md
    if not within_root(vault_root, target):
        raise AccessError("Skill source is outside its vault.", "access.outside_data_root")
    try:
        expected = file_hash(target)
        source = read_verified_text(vault_root, skill.skill_md, expected)
    except OSError as exc:
        raise IncompleteError(f"Could not read skill file: {path}", "file.unreadable") from exc
    attributes = parse_markdown(source).front_matter
    name = str(attributes.get("name") or "")
    description = str(attributes.get("description") or "")
    if (name, description) != (skill.name, skill.description):
        raise IncompleteError(f"Skill metadata changed while reading: {path}", "read.changed")
    if line_range:
        start, end = parse_line_range(line_range)
        lines = source.splitlines(keepends=True)
        check_line_start(start, len(lines), line_range)
        source = "".join(lines[start - 1:end])
    content = source[:budget]
    return SkillRead(skill_path=skill.path, skill_md=skill.skill_md, name=name, description=description,
                     muted=skill.muted, content=content, hash=expected,
                     truncated=len(content) < len(source), source_len=len(source))


def plan_attach(root: Path, to_dir: str, *, force: bool) -> AttachPlan:
    """План установки диспетчера: пакетная папка ``todoc/`` с ``{ROOT}`` → DATA_ROOT."""
    root_resolved = Path(root).resolve()
    dest = Path(to_dir).resolve() / "todoc"
    if dest.is_symlink() or (dest.exists() and not force):
        raise TodocError(f"{dest} уже существует; обновление — с --force.",
                         EXIT_CONFLICT, "attach.exists")
    pkg = resources.files("todoc") / "data" / "agent-skill" / "todoc"
    files: dict[str, tuple[bytes, str | None]] = {}
    manifest: list[dict[str, Any]] = []
    with resources.as_file(pkg) as src_dir:
        for src in sorted(Path(src_dir).rglob("*")):
            if not src.is_file():
                continue
            rel = src.relative_to(src_dir).as_posix()
            target = dest / rel
            if target.is_symlink() or not within_root(dest, target):
                raise AccessError(f"Target is outside the dispatcher directory: {rel}", "access.outside_data_root")
            content = (src.read_text(encoding="utf-8").replace("{ROOT}", str(root_resolved)).encode("utf-8")
                       if src.name == "SKILL.md" else src.read_bytes())
            before = file_hash(target) if target.is_file() else None
            digest = "sha256:" + hashlib.sha256(content).hexdigest()
            files[rel] = (content, before)
            manifest.append({"path": rel, "source_hash": digest, "expected_hash": before})
    plan_hash = selection_key([str(root_resolved), str(dest), manifest])
    return AttachPlan(dest=dest, root=root_resolved, files=files, manifest=manifest, plan_hash=plan_hash)


def apply_attach(plan: AttachPlan, *, force: bool) -> None:
    """Запись по плану: цель не сменилась с момента плана, новые файлы — эксклюзивно."""
    dest = plan.dest
    dest.mkdir(parents=True, exist_ok=force)
    for rel, (content, expected) in plan.files.items():
        target = dest / rel
        if target.is_symlink() or not within_root(dest, target):
            raise AccessError(f"Target is outside the dispatcher directory: {rel}", "access.outside_data_root")
        if expected is not None and (not target.is_file() or file_hash(target) != expected):
            raise ConflictError(f"Dispatcher target changed: {target}", "write.hash_mismatch")
        try:
            atomic_write(target, content, exclusive=expected is None)
        except FileExistsError as exc:
            raise ConflictError(f"Dispatcher target already exists: {target}", "attach.exists") from exc


def plan_import(ctx: Any, *, src_dir: str, skill_filter: str | None, section: str,
                vault: str, adopt: bool) -> ImportPlan:
    """План офлайн-импорта: копируются только папки со SKILL.md, без перезаписи."""
    vault = normalize_scope(vault)
    section = normalize_scope(section)
    vault_root = resolve_output_within(ctx.root, vault)
    section_root = resolve_output_within(vault_root, section)
    src = Path(src_dir).resolve()
    if not src.is_dir():
        raise TodocError(f"Источник не найден: {src}", EXIT_OPERATION, "skills.not_found")
    src_md = src / "SKILL.md"
    folders = [src] if src_md.is_file() else sorted(p.parent for p in src.rglob("SKILL.md"))
    if skill_filter:
        folders = [f for f in folders if effective_name(f.name) == skill_filter]
        if adopt and not folders:
            folders = [vault_root / section / skill_filter]
    if not folders:
        raise TodocError(f"В {src} нет SKILL.md"
                         + (f" (фильтр --skill {skill_filter})" if skill_filter else ""),
                         EXIT_OPERATION, "skills.not_found")

    imported: list[dict[str, str]] = []
    adopted: list[str] = []
    skipped: list[dict[str, str]] = []
    targets: list[tuple[Path, Path]] = []
    manifest: list[dict[str, Any]] = []
    for folder in folders:
        name = effective_name(folder.name)
        if adopt:
            dest = resolve_output_within(section_root, name)
            if not (dest / "SKILL.md").is_file():
                raise TodocError(f"Скил «{name}» не найден в vault: {section}/{name}/SKILL.md. "
                                 f"Скопируй папку в vault и повтори --adopt.",
                                 EXIT_OPERATION, "skills.not_found")
            adopted.append(name)
            continue
        dest = section_root / folder.name
        if dest.is_symlink() or not within_root(section_root, dest):
            raise AccessError(f"Destination is outside the skill section: {dest}", "access.outside_data_root")
        if (dest / "SKILL.md").exists() or (dest.exists() and any(dest.iterdir())):
            skipped.append({"name": name, "path": str(dest)})
            continue
        files = []
        for source in sorted(folder.rglob("*")):
            if source.is_symlink() or not within_root(folder, source):
                raise AccessError(f"Skill source contains a symlink: {source}", "access.outside_data_root")
            if source.is_dir():
                continue
            if not source.is_file():
                raise AccessError(f"Unsupported skill source: {source}", "skills.unsupported_source")
            files.append({"path": source.relative_to(folder).as_posix(), "hash": file_hash(source),
                          "mode": source.stat().st_mode})
        targets.append((folder, dest))
        manifest.append({"path": dest.relative_to(ctx.root).as_posix(), "files": files})
        imported.append({"name": name, "path": f"{vault}/{section}/{folder.name}"})
    if skipped and not imported:
        raise TodocError(f"Все цели существуют ({', '.join(s['name'] for s in skipped)}); "
                         f"перезапись запрещена (no-overwrite).", EXIT_CONFLICT, "skills.path_exists")
    plan_hash = selection_key([ctx.dataset_id, str(src), vault, section, manifest, adopted, skipped])
    return ImportPlan(vault=vault, section=section, vault_root=vault_root, src=src, imported=imported,
                      adopted=adopted, skipped=skipped, targets=targets, manifest=manifest,
                      plan_hash=plan_hash)


def apply_import(plan: ImportPlan) -> list[dict[str, Any]]:
    """Копирование по плану; диагностики импортированных скилов, путь от DATA_ROOT."""
    for folder, dest in plan.targets:
        try:
            shutil.copytree(folder, dest)
        except FileExistsError as exc:
            raise ConflictError(f"Skill already exists: {dest}", "skills.path_exists") from exc
    skills_list, scan_diags = scan_skills(plan.vault_root)
    diags = [*scan_diags, *validate_skills(plan.vault_root, skills_list)]
    dest_names = {effective_name(Path(i["path"]).name) for i in plan.imported}
    diags = [d for d in diags
             if d["path"].startswith(f"{plan.section}/")
             and effective_name(Path(d["path"]).parent.name) in dest_names]
    for d in diags:  # как в валидаторе: путь относительно DATA_ROOT
        d["path"] = f"{plan.vault}/{d['path']}"
    return diags


def vault_diagnostics(root: Path, vault_rel: str = "skills", *,
                      ignore_matcher: Any = None) -> list[dict[str, Any]]:
    """Находки сканера и стандарта для vault ``<root>/<vault_rel>``; пути от DATA_ROOT.

    Отсутствующий vault — ноль диагностик.
    """
    vault = root / vault_rel
    if not vault.is_dir():
        return []
    skills, diags = scan_skills(vault, ignore_matcher=ignore_matcher, vault_rel=vault_rel)
    diags.extend(validate_skills(vault, skills))
    return [{**d, "path": f"{vault_rel}/{d['path']}"} for d in diags]
