"""Claude Code: ``.claude/skills/<name>/`` and ``skillOverrides`` in ``.claude/settings.json``.

Rules go to ``.claude/rules/<name>.md``; a ``globs`` rule gets ``paths:`` (a
YAML list of globs) and loads only when Claude works with a matching file.

``skillOverrides`` states: ``off`` hides a skill from the model and from the
``/`` menu, ``user-invocable-only`` hides it from the model only,
``name-only`` lists the name without the description. Overrides do not apply
to plugin skills. The listing budget is about 1 % of the context window;
one description is cut at 1536 characters.
"""

from __future__ import annotations

from typing import Any

from skill_manager.profile import Visibility
from skill_manager.rules import Rule, rule_section
from skill_manager.targets import AgentSpec, Projection, Target, agent_body, yaml_value

ENTRY_MAX = 1536
#: subagent ``skills:`` preloads full skill bodies; larger sets go through the dispatcher
PRELOAD_MAX = 8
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


def render_agent(spec: AgentSpec) -> str:
    """``.claude/agents/<name>.md``: name, description, model, tools, preloaded ``skills``."""
    role = spec.role
    lines = ["---", f"name: {role.name}", f"description: {yaml_value(role.description)}"]
    if role.model:
        lines.append(f"model: {yaml_value(role.model)}")
    if role.tools is not None:
        tools = ", ".join(role.tools) if isinstance(role.tools, list) else role.tools
        lines.append(f"tools: {yaml_value(tools)}")
    if spec.preload:
        lines += ["skills:", *(f"  - {name}" for name in spec.preload)]
    return "\n".join([*lines, "---", ""]) + "\n" + agent_body(spec)


def render_rule(rule: Rule) -> str:
    """``.claude/rules/<name>.md``: ``paths`` for masks, then the rule text."""
    head = ["---", "paths:", *(f"  - {yaml_value(mask)}" for mask in rule.globs), "---", ""] \
        if rule.activation == "globs" else []
    return "\n".join(head) + rule_section(rule, level=1, scoped=False) + "\n"


TARGET = Target(name="claude", default_dir=".claude/skills", default_config=".claude/settings.json",
                entry_max=ENTRY_MAX, project=project, read_section=read_section, write_section=write_section,
                budget=budget, listing=listing, agents_dir=".claude/agents", render_agent=render_agent,
                preload_max=PRELOAD_MAX, rules_dir=".claude/rules", render_rule=render_rule)
