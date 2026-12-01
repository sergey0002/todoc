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
     "rule_read_command": "skill-manager rule read --vault {vault} --name {name}",
     "evals": {"keep": 0.7, "rework": 0.5},
     "scanners": [{"name": "cisco", "cmd": ["skill-scanner", "scan", "{path}", "--format", "sarif"],
                   "timeout": 300}],
     "dispatcher": "<name of the dispatcher skill installed by attach>",
     "visibility": {"<skill name>": "on" | "name-only" | "user-only" | "off"},
     "disabled": [{"kind": "skill" | "rule" | "role", "name": "...", "role": "<only for this role>",
                   "target": "<only for this target>"}],
     "variants": {"<skill name>": "<active variant label>"},
     "targets": {"<target>": {"dir": "<skills dir relative to the project root>",
                              "config": "<harness config relative to the project root>",
                              "agents_dir": "<role agent files relative to the project root>",
                              "context_tokens": 200000,
                              "read_command": "...",
                              "mount": {"<skill name>": "copy" | "shim" | "dispatch"}}}}

A missing file is an empty profile: every skill stays behind the dispatcher.
``enable`` / ``disable`` and ``variant activate`` rewrite the file through a
preview (:func:`plan_profile_change`); unknown keys are kept.
Targets the package does not know yet are kept as they are, so one profile can
serve several package versions.
"""

from __future__ import annotations

import copy
import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, cast

from skill_manager.errors import SkillError
from skill_manager.fsio import atomic_write
from skill_manager.hashing import canonical_hash, file_hash
from skill_manager.scan import SERVICE_DIR
from skill_manager.scanners import Scanner, parse_scanners

PROFILE_NAME = "profile.json"
SCHEMA_VERSION = 1
DEFAULT_READ_COMMAND = "skill-manager read --vault {vault} --path {path}"
DEFAULT_TREE_COMMAND = "skill-manager tree --vault {vault} --role {role}"
DEFAULT_ROLE_READ_COMMAND = "skill-manager read --vault {vault} --role {role} --path <path>"
DEFAULT_RULE_READ_COMMAND = "skill-manager rule read --vault {vault} --name {name}"
DEFAULT_CONTEXT_TOKENS = 200_000

Mode = Literal["copy", "shim", "dispatch"]
Visibility = Literal["on", "name-only", "user-only", "off"]
Kind = Literal["skill", "rule", "role"]
KINDS: tuple[Kind, ...] = ("skill", "rule", "role")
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
class Disabled:
    """One ``disable`` entry; ``role`` / ``target`` narrow it, ``None`` means everywhere."""

    kind: Kind
    name: str
    role: str | None = None
    target: str | None = None

    def as_dict(self) -> dict[str, str]:
        raw = {"kind": self.kind, "name": self.name, "role": self.role, "target": self.target}
        return {key: value for key, value in raw.items() if value is not None}


@dataclass(frozen=True)
class Profile:
    read_command: str = DEFAULT_READ_COMMAND
    tree_command: str = DEFAULT_TREE_COMMAND
    role_read_command: str = DEFAULT_ROLE_READ_COMMAND
    rule_read_command: str = DEFAULT_RULE_READ_COMMAND
    #: dispatcher skill every role agent may load (it serves the role's dispatch skills)
    dispatcher: str | None = None
    visibility: dict[str, Visibility] = field(default_factory=dict)
    targets: dict[str, TargetProfile] = field(default_factory=dict)
    disabled: tuple[Disabled, ...] = ()
    variants: dict[str, str] = field(default_factory=dict)
    #: eval score thresholds: >= keep — keep, >= rework — rework, below — remove (a recommendation only)
    eval_keep: float = 0.7
    eval_rework: float = 0.5
    #: external security scanners run by ``install`` and ``check`` (none by default: no external process)
    scanners: tuple[Scanner, ...] = ()

    def is_disabled(self, kind: Kind, name: str, *, role: str | None = None, target: str | None = None) -> bool:
        """An entry applies when it is not narrowed or narrowed to exactly this role / target."""
        return any(entry.kind == kind and entry.name == name and entry.role in (None, role)
                   and entry.target in (None, target) for entry in self.disabled)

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


def _disabled(raw: Any) -> tuple[Disabled, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise ValueError("disabled must be a list")
    entries = []
    for index, item in enumerate(raw):
        where = f"disabled[{index}]."
        if not isinstance(item, dict) or item.get("kind") not in KINDS:
            raise ValueError(f"disabled[{index}] needs kind {' | '.join(KINDS)}")
        name = _text(item, "name", where)
        if name is None:
            raise ValueError(f"{where}name is required")
        entries.append(Disabled(kind=item["kind"], name=name, role=_text(item, "role", where),
                                target=_text(item, "target", where)))
    return tuple(entries)


def _variants(raw: Any) -> dict[str, str]:
    if raw is None:
        return {}
    if not isinstance(raw, dict) or not all(isinstance(v, str) and v for v in raw.values()):
        raise ValueError("variants must map skill names to labels")
    return dict(raw)


def _thresholds(raw: Any) -> tuple[float, float]:
    if raw is None:
        return 0.7, 0.5
    keep, rework = (raw.get(key) if isinstance(raw, dict) else None for key in ("keep", "rework"))
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (keep, rework)) \
            or not 0 <= cast(float, rework) <= cast(float, keep) <= 1:
        raise ValueError("evals must be {\"keep\": K, \"rework\": R} with 0 <= R <= K <= 1")
    return float(cast(float, keep)), float(cast(float, rework))


def parse_profile(data: Any) -> Profile:
    """Profile from decoded JSON; a malformed one raises ``ValueError`` with the offending key."""
    if not isinstance(data, dict) or data.get("schema_version", SCHEMA_VERSION) != SCHEMA_VERSION:
        raise ValueError(f"expected an object with schema_version {SCHEMA_VERSION}")
    targets = data.get("targets", {})
    if not isinstance(targets, dict):
        raise ValueError("targets must be an object")
    keep, rework = _thresholds(data.get("evals"))
    return Profile(eval_keep=keep, eval_rework=rework, scanners=parse_scanners(data.get("scanners")),
                   read_command=_text(data, "read_command", "") or DEFAULT_READ_COMMAND,
                   tree_command=_text(data, "tree_command", "") or DEFAULT_TREE_COMMAND,
                   role_read_command=_text(data, "role_read_command", "") or DEFAULT_ROLE_READ_COMMAND,
                   rule_read_command=_text(data, "rule_read_command", "") or DEFAULT_RULE_READ_COMMAND,
                   dispatcher=_text(data, "dispatcher", ""),
                   visibility=cast(dict[str, Visibility], _choices(data.get("visibility"), VISIBILITIES,
                                                                   "visibility")),
                   targets={name: _target(name, raw) for name, raw in targets.items()},
                   disabled=_disabled(data.get("disabled")), variants=_variants(data.get("variants")))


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


@dataclass(frozen=True)
class ProfileChange:
    path: Path
    expected_hash: str | None
    content: bytes
    changed: bool
    plan_hash: str
    profile: Profile


def plan_profile_change(vault_root: Path, mutate: Callable[[dict[str, Any]], None]) -> ProfileChange:
    """Apply ``mutate`` to a copy of the raw profile and validate the result (nothing is written)."""
    path = profile_path(vault_root)
    load_profile(vault_root)  # the current file must be valid
    before = path.read_bytes() if path.is_file() else None
    data: dict[str, Any] = json.loads(before) if before is not None else {"schema_version": SCHEMA_VERSION}
    new = copy.deepcopy(data)
    mutate(new)
    try:
        profile = parse_profile(new)
    except ValueError as exc:
        raise _invalid(path, str(exc)) from exc
    content = (json.dumps(new, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    changed = new != data
    digest = "sha256:" + hashlib.sha256(content).hexdigest()
    expected = None if before is None else "sha256:" + hashlib.sha256(before).hexdigest()
    return ProfileChange(path=path, expected_hash=expected, content=content, changed=changed,
                         plan_hash=canonical_hash([str(path), expected, digest if changed else None]),
                         profile=profile)


def apply_profile_change(change: ProfileChange) -> None:
    """Write the planned profile; the file must still have the planned bytes."""
    current = file_hash(change.path) if change.path.is_file() else None
    if current != change.expected_hash:
        raise SkillError(f"Profile changed after planning: {change.path}", "write.hash_mismatch", "conflict")
    if change.changed:
        atomic_write(change.path, change.content)
