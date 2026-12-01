"""Vault profile: ``<vault>/.skill-manager/profile.json``.

The profile keeps *state* apart from skill *content*: how each skill is
projected into a harness and how visible it is there. Skill files are never
edited for that, so the lock does not see a local edit and an update from the
source does not conflict.

Format (every key optional)::

    {"schema_version": 1,
     "read_command": "skill-manager read --vault {vault} --path {path}",
     "tree_command": "skill-manager tree --vault {vault} --role {role}",
     "role_read_command": "skill-manager read --vault {vault} --role {role} --path <path>",
     "dispatcher": "<name of the dispatcher skill installed by attach>",
     "visibility": {"<skill name>": "on" | "name-only" | "user-only" | "off"},
     "targets": {"<target>": {"dir": "<skills dir relative to the project root>",
                              "config": "<harness config relative to the project root>",
                              "agents_dir": "<role agent files relative to the project root>",
                              "context_tokens": 200000,
                              "read_command": "...",
                              "mount": {"<skill name>": "copy" | "shim" | "dispatch"}}}}

A missing file is an empty profile: every skill stays behind the dispatcher.
Targets the package does not know yet are kept as they are, so one profile can
serve several package versions.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, cast

from skill_manager.errors import SkillError
from skill_manager.scan import SERVICE_DIR

PROFILE_NAME = "profile.json"
SCHEMA_VERSION = 1
DEFAULT_READ_COMMAND = "skill-manager read --vault {vault} --path {path}"
DEFAULT_TREE_COMMAND = "skill-manager tree --vault {vault} --role {role}"
DEFAULT_ROLE_READ_COMMAND = "skill-manager read --vault {vault} --role {role} --path <path>"
DEFAULT_CONTEXT_TOKENS = 200_000

Mode = Literal["copy", "shim", "dispatch"]
Visibility = Literal["on", "name-only", "user-only", "off"]
MODES: tuple[Mode, ...] = ("copy", "shim", "dispatch")
VISIBILITIES: tuple[Visibility, ...] = ("on", "name-only", "user-only", "off")


@dataclass(frozen=True)
class TargetProfile:
    dir: str | None = None
    config: str | None = None
    agents_dir: str | None = None
    context_tokens: int = DEFAULT_CONTEXT_TOKENS
    read_command: str | None = None
    mount: dict[str, Mode] = field(default_factory=dict)


@dataclass(frozen=True)
class Profile:
    read_command: str = DEFAULT_READ_COMMAND
    tree_command: str = DEFAULT_TREE_COMMAND
    role_read_command: str = DEFAULT_ROLE_READ_COMMAND
    #: dispatcher skill every role agent may load (it serves the role's dispatch skills)
    dispatcher: str | None = None
    visibility: dict[str, Visibility] = field(default_factory=dict)
    targets: dict[str, TargetProfile] = field(default_factory=dict)

    def target(self, name: str) -> TargetProfile:
        return self.targets.get(name, TargetProfile())

    def visibility_of(self, skill: str) -> Visibility:
        return self.visibility.get(skill, "on")


def profile_path(vault_root: Path) -> Path:
    return vault_root / SERVICE_DIR / PROFILE_NAME


def _invalid(path: Path, why: str) -> SkillError:
    return SkillError(f"Profile is invalid ({why}): {path}", "skills.profile_invalid", "validation")


def _text(raw: dict[str, Any], key: str, where: str) -> str | None:
    value = raw.get(key)
    if value is not None and (not isinstance(value, str) or not value):
        raise ValueError(f"{where}{key} must be a non-empty string")
    return value


def _choices(raw: Any, allowed: tuple[str, ...], where: str) -> dict[str, Any]:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ValueError(f"{where} must be an object")
    for key, value in raw.items():
        if value not in allowed:
            raise ValueError(f"{where}.{key} must be one of {', '.join(allowed)}")
    return dict(raw)


def _target(name: str, raw: Any) -> TargetProfile:
    where = f"targets.{name}."
    if not isinstance(raw, dict):
        raise ValueError(f"targets.{name} must be an object")
    tokens = raw.get("context_tokens", DEFAULT_CONTEXT_TOKENS)
    if isinstance(tokens, bool) or not isinstance(tokens, int) or tokens <= 0:
        raise ValueError(f"{where}context_tokens must be a positive integer")
    return TargetProfile(dir=_text(raw, "dir", where), config=_text(raw, "config", where),
                         agents_dir=_text(raw, "agents_dir", where), context_tokens=tokens,
                         read_command=_text(raw, "read_command", where),
                         mount=cast(dict[str, Mode], _choices(raw.get("mount"), MODES, f"{where}mount")))


def parse_profile(data: Any) -> Profile:
    """Profile from decoded JSON; a malformed one raises ``ValueError`` with the offending key."""
    if not isinstance(data, dict) or data.get("schema_version", SCHEMA_VERSION) != SCHEMA_VERSION:
        raise ValueError(f"expected an object with schema_version {SCHEMA_VERSION}")
    targets = data.get("targets", {})
    if not isinstance(targets, dict):
        raise ValueError("targets must be an object")
    return Profile(read_command=_text(data, "read_command", "") or DEFAULT_READ_COMMAND,
                   tree_command=_text(data, "tree_command", "") or DEFAULT_TREE_COMMAND,
                   role_read_command=_text(data, "role_read_command", "") or DEFAULT_ROLE_READ_COMMAND,
                   dispatcher=_text(data, "dispatcher", ""),
                   visibility=cast(dict[str, Visibility], _choices(data.get("visibility"), VISIBILITIES,
                                                                   "visibility")),
                   targets={name: _target(name, raw) for name, raw in targets.items()})


def load_profile(vault_root: Path) -> Profile:
    """The vault profile; a missing file is the empty profile (``skills.profile_invalid`` otherwise)."""
    path = profile_path(vault_root)
    if not path.is_file():
        return Profile()
    try:
        return parse_profile(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, UnicodeError, ValueError) as exc:
        raise _invalid(path, str(exc) if not isinstance(exc, json.JSONDecodeError) else "not readable JSON") \
            from exc
