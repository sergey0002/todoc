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

import json

from skill_manager.errors import SkillError
from skill_manager.profile import Visibility
from skill_manager.roles import Role
from skill_manager.rules import Rule


@dataclass(frozen=True)
class Projection:
    front_matter: dict[str, str] = field(default_factory=dict)
    config: str | None = None
    supported: bool = True


@dataclass(frozen=True)
class AgentSpec:
    """What an agent file of one role says in one target."""

    role: Role
    #: skill names the harness preloads into the agent (Claude ``skills:``)
    preload: list[str]
    #: skill names the agent may load (the dispatcher included); everything else is denied
    allowed: list[str]
    #: how to reach role skills that the harness does not see natively; ``""`` when not needed
    hint: str
    #: rules section of the role (Markdown); ``""`` when the role has no rules of its own
    rules: str = ""


def yaml_value(value: Any) -> str:
    """A scalar, list or map as a YAML flow value (JSON is valid YAML)."""
    return json.dumps(value, ensure_ascii=False)


def agent_body(spec: AgentSpec) -> str:
    body = spec.role.body.strip("\n")
    parts = [body] if body else []
    if spec.hint:
        parts.append(spec.hint)
    if spec.rules:
        parts.append(spec.rules)
    return "\n\n".join(parts) + "\n"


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
    #: folder of role agent files relative to the project root
    agents_dir: str
    render_agent: Callable[[AgentSpec], str]
    #: listing budget in characters for a context window in tokens (``None``: not documented)
    budget: Callable[[int], int | None] = lambda _tokens: None
    #: what the model listing shows for a state: ``full`` (name and description), ``name`` or ``none``
    listing: Callable[[Visibility], str] = lambda state: "none" if state in ("off", "user-only") else "full"
    #: whether the role ``tools`` key reaches the agent file
    passes_tools: bool = True
    #: how many preloaded skills an agent file may list before the dispatcher takes over
    preload_max: int = 0
    #: folder of native rule files (one file per rule, masks supported); ``None``: rules go to ``rules_file``
    rules_dir: str | None = None
    #: file whose marker block carries the project rules when there is no ``rules_dir``
    rules_file: str = "AGENTS.md"
    #: one native rule file (``rules_dir`` targets)
    render_rule: Callable[[Rule], str] | None = None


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
