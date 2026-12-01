"""Deterministic quality lint of skills (``validate --lint``): warnings only, no LLM.

Checks after Tessl review and agnix:

* ``skills.lint_when`` — the description has no condition of use
  («Use when …», «Use this skill when …», «Используй, когда …»);
* ``skills.lint_description_short`` — the description is shorter than
  :data:`DESC_MIN` characters (the 1024 upper bound is a scanner error);
* ``skills.lint_body_long`` — the body is longer than :data:`BODY_MAX_LINES`
  lines (move details to ``references/``);
* ``skills.lint_no_example`` — the body has no example: neither a heading with
  «Example» / «Пример» nor a fenced code block.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

from skill_manager.frontmatter import body_of
from skill_manager.model import Diagnostic, SkillInfo
from skill_manager.scan import _diag

DESC_MIN = 80
BODY_MAX_LINES = 500
WHEN_RE = re.compile(r"\buse (?:this skill |it )?(?:when|whenever|for)\b|\bwhen (?:the user|you|asked)\b"
                     r"|(?:используй|применяй)(?:те)?(?: (?:этот )?скил)?,? когда|\bкогда нужно\b", re.IGNORECASE)
EXAMPLE_RE = re.compile(r"^#{1,6}\s.*(?:example|пример)|^```|^~~~", re.IGNORECASE | re.MULTILINE)


def lint_skill(vault_root: Path, skill: SkillInfo) -> list[Diagnostic]:
    diags: list[Diagnostic] = []
    where = skill.skill_md
    if not WHEN_RE.search(skill.description):
        diags.append(_diag(where, "skills.lint_when", "description не говорит, когда применять скил.",
                           suggested_fixes=["Add «Use when …» with the situations that call for the skill."],
                           severity="warning"))
    if len(skill.description) < DESC_MIN:
        diags.append(_diag(where, "skills.lint_description_short",
                           f"description короче {DESC_MIN} символов: агенту не по чему выбрать скил.",
                           severity="warning"))
    text = (vault_root / skill.skill_md).read_bytes().decode("utf-8", "replace").replace("\r\n", "\n")
    body = body_of(text)
    lines = body.count("\n") + 1 if body else 0
    if lines > BODY_MAX_LINES:
        diags.append(_diag(where, "skills.lint_body_long", f"Тело — {lines} строк (больше {BODY_MAX_LINES}).",
                           suggested_fixes=["Move details to references/ and link them from SKILL.md."],
                           severity="warning"))
    if not EXAMPLE_RE.search(body):
        diags.append(_diag(where, "skills.lint_no_example", "В теле нет примера (заголовка «Example» или блока кода).",
                           severity="warning"))
    return diags


def lint_skills(vault_root: Path, skills: Sequence[SkillInfo]) -> list[Diagnostic]:
    """Lint warnings of every skill that is not muted."""
    return [d for skill in skills if not skill.muted for d in lint_skill(vault_root, skill)]
