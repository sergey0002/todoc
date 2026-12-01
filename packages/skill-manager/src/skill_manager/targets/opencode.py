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
"""

from __future__ import annotations

from typing import Any

from skill_manager.profile import Visibility
from skill_manager.targets import Projection, Target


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


OPENCODE = Target(name="opencode", default_dir=".opencode/skills", default_config="opencode.json", entry_max=None,
                  project=project, read_section=read_section, write_section=write_section)
KILO = Target(name="kilo", default_dir=".kilo/skills", default_config=".kilo/kilo.jsonc", entry_max=None,
              project=project, read_section=read_section, write_section=write_section)
