"""Skill variants: ``<vault>/.skill-manager/variants/<skill>@<label>/``.

A variant is a full alternative folder of a skill (its own ``SKILL.md``,
resources and ``evals/``). It lives in the service folder, so the scanner,
the tree and the lock never see it as a second skill. The profile key
``variants`` names the active label of a skill; ``project`` mounts that
folder instead of the vault one. ``main`` is the vault folder itself.

``read`` accepts a variant path (``.skill-manager/variants/<skill>@<label>``)
so a ``shim`` of an active variant loads the variant body.
"""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from skill_manager.errors import SkillError
from skill_manager.frontmatter import parse_front_matter as _default_parser
from skill_manager.hashing import canonical_hash, file_hash
from skill_manager.install import _source_files
from skill_manager.model import FrontMatterParser, SkillInfo
from skill_manager.paths import within
from skill_manager.scan import SERVICE_DIR

VARIANTS_DIR = f"{SERVICE_DIR}/variants"
MAIN = "main"
LABEL_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def variant_rel(skill: str, label: str) -> str:
    return f"{VARIANTS_DIR}/{skill}@{label}"


def list_variants(vault_root: Path) -> dict[str, list[str]]:
    """Skill name → sorted labels of the variant folders that have ``SKILL.md``."""
    base = vault_root / VARIANTS_DIR
    found: dict[str, list[str]] = {}
    for skill_md in sorted(base.glob("*@*/SKILL.md")) if base.is_dir() else []:
        skill, _, label = skill_md.parent.name.partition("@")
        found.setdefault(skill, []).append(label)
    return found


def check_label(label: str) -> None:
    if not LABEL_RE.match(label) or label == MAIN:
        raise SkillError(f"Variant label {label!r}: lowercase letters, digits and hyphens; {MAIN!r} is the vault "
                         f"folder itself.", "skills.variant_label", "usage")


def _info(vault_root: Path, rel: str, name: str, section: str, fallback: str,
          parse_front_matter: FrontMatterParser | None) -> SkillInfo:
    skill_md = vault_root / rel / "SKILL.md"
    if not skill_md.is_file() or not within(vault_root, skill_md):
        raise SkillError(f"Variant not found: {rel}", "skills.variant_not_found")
    try:
        front = (parse_front_matter or _default_parser)(skill_md.read_bytes().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - any unreadable variant is the same finding
        raise SkillError(f"Could not read variant: {rel}/SKILL.md", "file.unreadable", "incomplete") from exc
    description = front.get("description")
    return SkillInfo(name=name, path=rel, skill_md=f"{rel}/SKILL.md", section=section,
                     description=description if isinstance(description, str) and description else fallback,
                     muted=False, refs=0, scripts=0, assets=0)


def variant_info(vault_root: Path, skill: SkillInfo, label: str, *,
                 parse_front_matter: FrontMatterParser | None = None) -> SkillInfo:
    """The variant ``label`` of ``skill`` as a skill whose folder is the variant folder."""
    return _info(vault_root, variant_rel(skill.name, label), skill.name, skill.section, skill.description,
                 parse_front_matter)


def resolve_variant_path(vault_root: Path, scope: str) -> SkillInfo | None:
    """A ``read --path`` inside the variants folder as a skill; ``None`` for any other path."""
    rel = scope.strip("/").removesuffix("/SKILL.md")
    if not rel.startswith(VARIANTS_DIR + "/"):
        return None
    folder = rel[len(VARIANTS_DIR) + 1:]
    skill, sep, label = folder.partition("@")
    if not sep or "/" in folder:
        raise SkillError(f"Variant not found: {rel}", "skills.variant_not_found")
    return _info(vault_root, rel, skill, "", "", None)


@dataclass(frozen=True)
class VariantPlan:
    source: Path
    dest: Path
    rel: str
    manifest: list[dict[str, Any]]
    plan_hash: str


def plan_variant_add(vault_root: Path, skill: SkillInfo, label: str, source: Path | None = None) -> VariantPlan:
    """Plan a copy of ``source`` (default: the vault folder of the skill) as variant ``label``."""
    check_label(label)
    folder = (source or vault_root / skill.path).resolve()
    if not (folder / "SKILL.md").is_file():
        raise SkillError(f"Variant source has no SKILL.md: {folder}", "skills.not_found")
    rel = variant_rel(skill.name, label)
    dest = vault_root / rel
    if dest.exists():
        raise SkillError(f"Variant already exists: {rel}", "skills.path_exists", "conflict")
    manifest = [{"path": path, "hash": file_hash(file)} for path, file in _source_files(folder).items()]
    return VariantPlan(source=folder, dest=dest, rel=rel, manifest=manifest,
                       plan_hash=canonical_hash([str(folder), rel, manifest]))


def apply_variant_add(plan: VariantPlan) -> None:
    """Copy the variant; the source must still match the plan and the target must still be absent."""
    current = [{"path": path, "hash": file_hash(file)} for path, file in _source_files(plan.source).items()]
    if current != plan.manifest:
        raise SkillError(f"Variant source changed after planning: {plan.source}", "write.hash_mismatch", "conflict")
    plan.dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copytree(plan.source, plan.dest)
    except FileExistsError as exc:
        raise SkillError(f"Variant already exists: {plan.rel}", "skills.path_exists", "conflict") from exc
