"""OpenCode and Kilo: ``.opencode/skills`` / ``.kilo/skills`` and ``permission.skill`` in the config.

* ``off`` → ``"deny"`` in ``permission.skill`` (hidden from the model, loading
  rejected);
* ``user-only`` → ``disable-model-invocation: true`` in the mounted
  ``SKILL.md`` (OpenCode: same effect as ``metadata.opencode/autoinvoke:
  false``; the skill stays loadable by id);
* ``name-only`` has no equivalent: ``project`` warns and mounts it as ``on``.

Kilo is an OpenCode fork with the same keys; its project config is
``.kilo/kilo.jsonc``. A config that uses the newer OpenCode rule list
(``permissions: [...]``) or a non-map ``permission.skill`` is reported as not
mergeable and left alone. No listing budget is documented for either harness.

Role agents: OpenCode reads ``.opencode/agents/<name>.md`` with the V2 rule
list ``permissions`` (legacy ``tools`` is not written); Kilo reads
``.kilo/agent/<name>.md`` with a ``permission`` map. Both deny every skill
first and allow the role's skills after it (the last matching rule wins).
"""

from __future__ import annotations

from typing import Any

from skill_manager.profile import Visibility
from skill_manager.targets import AgentSpec, Projection, Target, agent_body, yaml_value


def project(state: Visibility) -> Projection:
    if state == "off":
        return Projection(config="deny")
    if state == "user-only":
        return Projection(front_matter={"disable-model-invocation": "true"})
    return Projection(supported=state == "on")


def read_section(data: dict[str, Any]) -> dict[str, Any] | None:
    if "permissions" in data:
        return None
    permission = data.get("permission", {})
    if not isinstance(permission, dict):
        return None
    section = permission.get("skill", {})
    return dict(section) if isinstance(section, dict) else None


def write_section(data: dict[str, Any], section: dict[str, Any]) -> dict[str, Any]:
    result = dict(data)
    permission = dict(result.get("permission", {}))
    if section:
        permission["skill"] = dict(sorted(section.items()))
    else:
        permission.pop("skill", None)
    if permission:
        result["permission"] = permission
    else:
        result.pop("permission", None)
    return result


def _agent_head(spec: AgentSpec) -> list[str]:
    role = spec.role
    lines = ["---", f"description: {yaml_value(role.description)}", f"mode: {role.mode}"]
    if role.model:
        lines.append(f"model: {yaml_value(role.model)}")
    return lines


def render_opencode_agent(spec: AgentSpec) -> str:
    """``.opencode/agents/<name>.md`` with V2 ``permissions`` rules: deny every skill, then allow the role's."""
    rules = [("*", "deny"), *((name, "allow") for name in spec.allowed)]
    lines = _agent_head(spec) + ["permissions:"]
    for resource, effect in rules:
        lines += ["  - action: skill", f"    resource: {yaml_value(resource)}", f"    effect: {effect}"]
    return "\n".join([*lines, "---", ""]) + "\n" + agent_body(spec)


def render_kilo_agent(spec: AgentSpec) -> str:
    """``.kilo/agent/<name>.md`` with a ``permission.skill`` map (last matching key wins)."""
    lines = _agent_head(spec)
    if spec.role.tools is not None:
        lines.append(f"tools: {yaml_value(spec.role.tools)}")
    lines += ["permission:", "  skill:", f"    {yaml_value('*')}: deny",
              *(f"    {yaml_value(name)}: allow" for name in spec.allowed)]
    return "\n".join([*lines, "---", ""]) + "\n" + agent_body(spec)


OPENCODE = Target(name="opencode", default_dir=".opencode/skills", default_config="opencode.json", entry_max=None,
                  project=project, read_section=read_section, write_section=write_section,
                  agents_dir=".opencode/agents", render_agent=render_opencode_agent, passes_tools=False)
KILO = Target(name="kilo", default_dir=".kilo/skills", default_config=".kilo/kilo.jsonc", entry_max=None,
              project=project, read_section=read_section, write_section=write_section,
              agents_dir=".kilo/agent", render_agent=render_kilo_agent)
