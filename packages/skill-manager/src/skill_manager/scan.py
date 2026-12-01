"""Live vault scanner and cross-file checks.

A directory that contains ``SKILL.md`` is a skill; any other directory is a
section. Sections nest arbitrarily and a skill may sit at any depth,
including the vault root. Unknown front matter keys are ignored: the package
is not the only reader of a skill. Messages and suggested fixes match the host
scanner word for word, so a host can switch to the package without changing
its output.

Service files of the package live in ``.skill-manager/`` at any level; that
directory is skipped before the ignore predicate is consulted (I9).
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from skill_manager.frontmatter import body_of, parse_front_matter as _default_parser
from skill_manager.model import Diagnostic, FrontMatterParser, IgnorePredicate, SkillInfo
from skill_manager.paths import within

#: ``name`` by the Agent Skills standard: lowercase letters, digits and single
#: inner hyphens, at most 64 characters, equal to the folder name.
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
NAME_MAX = 64
DESC_MAX = 1024
SERVICE_DIR = ".skill-manager"

#: Strict checks (``strict=True``), package only.
COMPATIBILITY_MAX = 500
BODY_MAX_LINES = 500
_RESOURCE_REF = re.compile(r"(?<![\w./-])((?:references|scripts|assets)/[^\s)\]\"'`<>]+)")


def effective_name(folder: str) -> str:
    """Folder name without the mute prefix: ``!legacy-deploy`` -> ``legacy-deploy``."""
    return folder.lstrip("!")


def _diag(path: str, code: str, message: str, line: int | None = None,
          suggested_fixes: list[str] | None = None, severity: str = "error") -> Diagnostic:
    return {
        "code": code,
        "severity": severity,
        "path": path,
        "message": message,
        "location": {"line": line} if line else {},
        "evidence": "",
        "suggested_fixes": suggested_fixes or [],
    }


def _count_dir(folder: Path, name: str) -> int:
    directory = folder / name
    return sum(1 for p in directory.iterdir() if p.is_file()) if directory.is_dir() else 0


def _standard_checks(rel_md: str, name: str, desc: str, folder_name: str) -> list[Diagnostic]:
    diags: list[Diagnostic] = []
    if not NAME_RE.match(name) or len(name) > NAME_MAX:
        diags.append(_diag(rel_md, "skills.bad_name",
                           f"name «{name or '∅'}» не соответствует стандарту "
                           f"(regex {NAME_RE.pattern}, ≤{NAME_MAX}).", 1,
                           ["Переименуйте name в kebab-case латиницей и папку так же."]))
    eff = effective_name(folder_name)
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
    return diags


def _strict_checks(rel_md: str, front: dict[str, Any], text: str, folder: Path) -> list[Diagnostic]:
    diags: list[Diagnostic] = []
    compatibility = front.get("compatibility")
    if compatibility is not None and len(str(compatibility)) > COMPATIBILITY_MAX:
        diags.append(_diag(rel_md, "skills.long_compatibility",
                           f"compatibility {len(str(compatibility))} симв. > {COMPATIBILITY_MAX} по стандарту.", 1,
                           ["Сократите compatibility до списка окружений и требований."]))
    metadata = front.get("metadata")
    # An empty ``metadata:`` is YAML null; a flat reader without nested maps also sees "".
    if metadata not in (None, "") and not (isinstance(metadata, dict) and all(
            isinstance(k, str) and isinstance(v, str) for k, v in metadata.items())):
        diags.append(_diag(rel_md, "skills.bad_metadata",
                           "metadata должен быть картой «строка → строка».", 1,
                           ["Запишите metadata вложенными парами key: \"value\"."]))
    tools = front.get("allowed-tools")
    if tools is not None and not isinstance(tools, str):
        diags.append(_diag(rel_md, "skills.bad_allowed_tools",
                           "allowed-tools должен быть строкой с именами инструментов через пробел.", 1,
                           ["Запишите allowed-tools одной строкой: «Bash(git:*) Read»."]))
    body = body_of(text)
    body_lines = len(body.splitlines())
    if body_lines > BODY_MAX_LINES:
        diags.append(_diag(rel_md, "skills.long_body",
                           f"Тело SKILL.md {body_lines} строк > {BODY_MAX_LINES}: рекомендация стандарта.", None,
                           ["Вынесите детали в references/ и сошлитесь на них из тела."], "warning"))
    for ref in sorted({match.rstrip(".,;:") for match in _RESOURCE_REF.findall(body)}):
        if not (folder / ref).exists():
            diags.append(_diag(rel_md, "skills.missing_reference",
                               f"Тело ссылается на «{ref}», а такого файла в папке скила нет.", None,
                               [f"Создайте «{ref}» или исправьте ссылку."], "warning"))
    return diags


def scan_vault(vault_root: Path, *, parse_front_matter: FrontMatterParser | None = None,
               ignore: IgnorePredicate | None = None,
               strict: bool = False) -> tuple[list[SkillInfo], list[Diagnostic]]:
    """Walk the vault live and return ``(skills, per-file diagnostics)``.

    ``parse_front_matter`` receives the full text of ``SKILL.md``; ``None``
    means the multiline default parser. ``ignore`` receives the posix path of
    ``SKILL.md`` relative to the vault; ``None`` ignores nothing.
    """
    parser = parse_front_matter or _default_parser
    skills: list[SkillInfo] = []
    diags: list[Diagnostic] = []
    if not vault_root.is_dir():
        return skills, diags
    for md in sorted(vault_root.rglob("SKILL.md")):
        folder = md.parent
        rel_md = md.relative_to(vault_root).as_posix()
        if SERVICE_DIR in rel_md.split("/") or (ignore is not None and ignore(rel_md)):
            continue
        if not within(vault_root, md):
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
            front = parser(text)
        except Exception:  # noqa: BLE001 - a parser must not break the scan
            diags.append(_diag(rel_md, "skills.missing_front_matter",
                               "SKILL.md не парсится как markdown.", 1,
                               ["Проверьте синтаксис front matter (YAML между ---)."]))
            continue
        front = front if isinstance(front, dict) else {}
        if not front:
            diags.append(_diag(rel_md, "skills.missing_front_matter",
                               "SKILL.md без валидного front matter (name/description).", 1,
                               ["Добавьте YAML front matter: name, description."]))
            continue
        name = str(front.get("name") or "")
        desc = str(front.get("description") or "")
        diags.extend(_standard_checks(rel_md, name, desc, folder.name))
        if strict:
            diags.extend(_strict_checks(rel_md, front, text, folder))
        rel_folder = folder.relative_to(vault_root)
        skills.append(SkillInfo(
            name=name or effective_name(folder.name),
            path=rel_folder.as_posix(),
            skill_md=rel_md,
            section=rel_folder.parent.as_posix() if len(rel_folder.parts) > 1 else "",
            description=desc,
            muted=any(part.startswith("!") for part in rel_folder.parts),
            refs=_count_dir(folder, "references"),
            scripts=_count_dir(folder, "scripts"),
            assets=_count_dir(folder, "assets"),
        ))
    # Determinism with mute: "!legacy-deploy" sorts as "legacy-deploy".
    skills.sort(key=lambda s: "/".join(p.lstrip("!") for p in s.path.split("/")))
    return skills, diags


def check_duplicates(skills: Sequence[SkillInfo]) -> list[Diagnostic]:
    """Cross-file check the per-file scan cannot see: ``skills.duplicate_name``."""
    diags: list[Diagnostic] = []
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
