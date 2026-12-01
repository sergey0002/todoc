"""Harness targets of ``project``: one module per harness, a shared :class:`Target` contract.

A target says where a harness reads project skills, which config file holds
its native switches and how each visibility state is expressed there:

* ``front_matter`` — extra keys of the mounted ``SKILL.md`` (raw YAML scalars);
* ``config`` — the value of the skill's entry in the harness config section;
* ``supported=False`` — the harness cannot express the state; ``project``
  warns and mounts the skill as ``on`` instead of guessing.

``read_section`` returns the mutable map of per-skill entries inside the
decoded config (``None`` when its shape cannot be merged), ``write_section``
puts it back; an empty section removes the key.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from skill_manager.errors import SkillError
from skill_manager.profile import Visibility


@dataclass(frozen=True)
class Projection:
    front_matter: dict[str, str] = field(default_factory=dict)
    config: str | None = None
    supported: bool = True


@dataclass(frozen=True)
class Target:
    name: str
    default_dir: str
    default_config: str
    #: listing limit of one description in characters (``None``: not documented)
    entry_max: int | None
    project: Callable[[Visibility], Projection]
    read_section: Callable[[dict[str, Any]], dict[str, Any] | None]
    write_section: Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]]
    #: listing budget in characters for a context window in tokens (``None``: not documented)
    budget: Callable[[int], int | None] = lambda _tokens: None
    #: what the model listing shows for a state: ``full`` (name and description), ``name`` or ``none``
    listing: Callable[[Visibility], str] = lambda state: "none" if state in ("off", "user-only") else "full"


def _registry() -> dict[str, Target]:
    from skill_manager.targets import claude, opencode

    return {target.name: target for target in (claude.TARGET, opencode.OPENCODE, opencode.KILO)}


def target_names() -> tuple[str, ...]:
    return tuple(sorted(_registry()))


def get_target(name: str) -> Target:
    """The target by name; an unknown name is ``skills.unknown_target`` (usage)."""
    registry = _registry()
    if name not in registry:
        raise SkillError(f"Unknown target {name!r}; known: {', '.join(sorted(registry))}.",
                         "skills.unknown_target", "usage")
    return registry[name]
