"""Data model and ports of the package.

Ports are plain callables, so a host injects its own behaviour instead of the
package importing the host:

* ``FrontMatterParser`` turns the text of ``SKILL.md`` into a front matter
  mapping; raising means ``skills.missing_front_matter``.
* ``IgnorePredicate`` receives the posix path of ``SKILL.md`` relative to the
  vault root and returns ``True`` to skip it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SkillInfo:
    """One skill found in the vault."""

    name: str
    path: str
    skill_md: str
    section: str
    description: str
    muted: bool
    refs: int
    scripts: int
    assets: int


@dataclass(frozen=True)
class SectionMeta:
    """Presentation metadata of a vault section (a folder that groups skills)."""

    path: str
    title: str = ""
    description: str = ""
    order: int | None = None
    aliases: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()


Diagnostic = dict[str, Any]
FrontMatterParser = Callable[[str], dict[str, Any]]
IgnorePredicate = Callable[[str], bool]
