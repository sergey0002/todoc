"""Claude Code: ``.claude/skills/<name>/`` and ``skillOverrides`` in ``.claude/settings.json``.

``skillOverrides`` states: ``off`` hides a skill from the model and from the
``/`` menu, ``user-invocable-only`` hides it from the model only,
``name-only`` lists the name without the description. Overrides do not apply
to plugin skills. The listing budget is about 1 % of the context window;
one description is cut at 1536 characters.
"""

from __future__ import annotations

from typing import Any

from skill_manager.profile import Visibility
from skill_manager.targets import Projection, Target

ENTRY_MAX = 1536
KEY = "skillOverrides"
_STATES: dict[str, str] = {"off": "off", "user-only": "user-invocable-only", "name-only": "name-only"}


def project(state: Visibility) -> Projection:
    return Projection(config=_STATES.get(state))


def read_section(data: dict[str, Any]) -> dict[str, Any] | None:
    section = data.get(KEY, {})
    return dict(section) if isinstance(section, dict) else None


def write_section(data: dict[str, Any], section: dict[str, Any]) -> dict[str, Any]:
    result = dict(data)
    if section:
        result[KEY] = dict(sorted(section.items()))
    else:
        result.pop(KEY, None)
    return result


def listing(state: Visibility) -> str:
    return {"on": "full", "name-only": "name"}.get(state, "none")


def budget(context_tokens: int) -> int:
    """1 % of the window at about four characters per token."""
    return context_tokens * 4 // 100


TARGET = Target(name="claude", default_dir=".claude/skills", default_config=".claude/settings.json",
                entry_max=ENTRY_MAX, project=project, read_section=read_section, write_section=write_section,
                budget=budget, listing=listing)
