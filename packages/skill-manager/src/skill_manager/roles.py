"""Roles: ``<vault>/roles/<name>/ROLE.md`` — who sees which skills.

The link goes **role → skills**, as in every harness: a role lists vault path
masks it may use (``skills``, allow; absent = every skill) and masks it may
not (``deny``, wins). ``SKILL.md`` may only hint at roles
(``metadata.roles``); the package never reads that hint as a permission.

Front matter::

    name: reviewer            # equals the folder name, Agent Skills name rules
    description: Reviews changes for correctness.
    mode: subagent            # primary | subagent (default subagent)
    model: sonnet             # passed to the target as is
    skills: ["coding/review/*"]
    deny: ["coding/review/adr"]
    rules: [style]            # rule names (rules come in a later version)
    tools: [Read, Grep]       # passed to the target as is
    targets: [claude, kilo]   # default: every target ``project`` runs for

The body is the role prompt. A mask is a shell glob over the skill folder
relative to the vault (``*`` crosses ``/``) or over the skill name.

``tree --role`` / ``read --role`` are a soft filter of the dispatcher; the
harness enforces access through the generated agent files
(:mod:`skill_manager.project`).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

from skill_manager.errors import SkillError
from skill_manager.frontmatter import body_of, parse_front_matter as _default_parser
from skill_manager.model import Diagnostic, FrontMatterParser, SkillInfo
from skill_manager.scan import NAME_MAX, NAME_RE, _diag

ROLES_DIR = "roles"
ROLE_FILE = "ROLE.md"
MODES = ("primary", "subagent")
_LISTS = ("skills", "deny", "rules", "targets")


@dataclass(frozen=True)
class Role:
    name: str
    #: ``roles/<name>/ROLE.md`` relative to the vault
    role_md: str
    description: str
    mode: str
    model: str | None
    #: allow masks; ``None`` allows every skill
    skills: tuple[str, ...] | None
    deny: tuple[str, ...]
    rules: tuple[str, ...]
    tools: Any
    #: targets to generate for; ``None`` means every target of the run
    targets: tuple[str, ...] | None
    body: str


def _matches(skill: SkillInfo, masks: Sequence[str]) -> bool:
    return any(fnmatchcase(skill.path, mask) or fnmatchcase(skill.name, mask) for mask in masks)


def role_allows(role: Role, skill: SkillInfo) -> bool:
    """Allowed when an allow mask matches (or there are none) and no deny mask does."""
    allowed = role.skills is None or _matches(skill, role.skills)
    return allowed and not _matches(skill, role.deny)


def filter_for_role(skills: Sequence[SkillInfo], role: Role) -> list[SkillInfo]:
    return [skill for skill in skills if role_allows(role, skill)]


def _strings(value: Any) -> tuple[str, ...] | None:
    if isinstance(value, str):
        return (value,)
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return tuple(value)
    return None


def _role(rel_md: str, folder: str, front: dict[str, Any], body: str, diags: list[Diagnostic]) -> Role | None:
    errors = len(diags)
    name = front.get("name")
    if not isinstance(name, str) or name != folder or not NAME_RE.match(name) or len(name) > NAME_MAX:
        diags.append(_diag(rel_md, "roles.bad_name", f"name «{name}» должно совпадать с папкой «{folder}» "
                           f"и состоять из строчных латинских букв, цифр и дефисов (до {NAME_MAX})."))
    description = front.get("description")
    if not isinstance(description, str) or not description.strip():
        diags.append(_diag(rel_md, "roles.missing_description", "Нет description: роль не выбрать по описанию."))
    mode = front.get("mode", "subagent")
    if mode not in MODES:
        diags.append(_diag(rel_md, "roles.bad_mode", f"mode «{mode}»: допустимо {' | '.join(MODES)}."))
    lists: dict[str, tuple[str, ...] | None] = {}
    for key in _LISTS:
        if key in front:
            lists[key] = _strings(front[key])
            if lists[key] is None:
                diags.append(_diag(rel_md, "roles.bad_list", f"{key} должно быть списком строк."))
    model = front.get("model")
    if model is not None and not isinstance(model, str):
        diags.append(_diag(rel_md, "roles.bad_list", "model должно быть строкой."))
    if len(diags) > errors:
        return None
    return Role(name=str(name), role_md=rel_md, description=str(description).strip(), mode=str(mode),
                model=model, skills=lists.get("skills"), deny=lists.get("deny") or (),
                rules=lists.get("rules") or (), tools=front.get("tools"), targets=lists.get("targets"),
                body=body)


def scan_roles(vault_root: Path, *, parse_front_matter: FrontMatterParser | None = None
               ) -> tuple[list[Role], list[Diagnostic]]:
    """Roles of the vault sorted by name, plus diagnostics of the broken ones (skipped)."""
    parser = parse_front_matter or _default_parser
    roles: list[Role] = []
    diags: list[Diagnostic] = []
    base = vault_root / ROLES_DIR
    if not base.is_dir():
        return roles, diags
    for role_md in sorted(base.glob(f"*/{ROLE_FILE}")):
        rel_md = role_md.relative_to(vault_root).as_posix()
        try:
            text = role_md.read_bytes().decode("utf-8").replace("\r\n", "\n")
            front = parser(text)
        except Exception:  # noqa: BLE001 - one broken role must not hide the others
            front = None
        if not front:
            diags.append(_diag(rel_md, "roles.missing_front_matter", "Нет читаемого front matter в ROLE.md."))
            continue
        role = _role(rel_md, role_md.parent.name, front, body_of(text), diags)
        if role is not None:
            roles.append(role)
    return roles, diags


def role_checks(roles: Sequence[Role], skills: Sequence[SkillInfo], known_targets: Sequence[str]
                ) -> list[Diagnostic]:
    """Warnings across roles and skills: masks that match nothing, targets nobody knows."""
    diags: list[Diagnostic] = []
    for role in roles:
        for key, masks in (("skills", role.skills or ()), ("deny", role.deny)):
            for mask in masks:
                if not any(_matches(skill, (mask,)) for skill in skills):
                    diags.append(_diag(role.role_md, "roles.empty_mask",
                                       f"{key}: маска «{mask}» не совпадает ни с одним скилом.", severity="warning"))
        for target in role.targets or ():
            if target not in known_targets:
                diags.append(_diag(role.role_md, "roles.unknown_target",
                                   f"targets: цель «{target}» неизвестна; известны {', '.join(known_targets)}.",
                                   severity="warning"))
    return diags


def find_role(roles: Sequence[Role], diags: Sequence[Diagnostic], name: str) -> Role:
    """The role by name; its own scan finding or ``roles.not_found`` otherwise."""
    for role in roles:
        if role.name == name:
            return role
    for diag in diags:
        if diag["path"] == f"{ROLES_DIR}/{name}/{ROLE_FILE}":
            raise SkillError(f"{diag['path']}: {diag['message']}", str(diag["code"]), "validation")
    raise SkillError(f"Роль не найдена: {name}", "roles.not_found")


def ensure_allowed(role: Role, skill: SkillInfo) -> None:
    """``roles.skill_not_allowed`` (access) when the role may not read the skill."""
    if not role_allows(role, skill):
        raise SkillError(f"Роль «{role.name}» не может читать скил {skill.path}.", "roles.skill_not_allowed",
                         "access")
