"""Project vault skills into harnesses: preview first, hashes in the lock, local edits kept.

The vault stays the source of truth. ``plan_project`` turns the profile
(:mod:`skill_manager.profile`) into native files of each target
(:mod:`skill_manager.targets`):

* ``copy`` — the skill folder without ``evals/`` in ``<dir>/<name>/``;
* ``shim`` — only ``SKILL.md`` with ``name`` / ``description`` and a body
  that tells the agent to load the real body from the vault;
* ``dispatch`` (default) — nothing is mounted; the dispatcher serves it.

Visibility states go into the mounted ``SKILL.md`` or into the harness config
section of the target. Every written file is recorded in the lock section
``mounts`` with its hash, and every run compares three hashes per file —
``base`` (lock), ``local`` (disk) and ``wanted`` (rendered):

* ``local == wanted`` → nothing to do;
* ``local == base`` → ``add`` / ``modify`` / ``delete``;
* otherwise the file was edited by hand: it is kept and reported as
  ``local_edit``. A folder that exists without a lock entry is ``unmanaged``
  and never touched, unless it already has exactly the wanted files.

Rules (:mod:`skill_manager.rules`) follow the same three hashes: Claude Code
gets one file per rule in ``.claude/rules/``, OpenCode and Kilo share the
marker block of ``AGENTS.md`` (the block hash sits in the lock), role rules
go into the agent files.

Config entries are owned the same way: only values the lock says ``project``
wrote are changed or removed, and a value the user changed is kept.

A plan is pure. ``apply_project`` re-checks every hash it relies on (the
lock section too) and writes nothing when one changed (``write.hash_mismatch``).
"""

from __future__ import annotations

import hashlib
import json
import shlex
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from skill_manager.errors import SkillError
from skill_manager.fsio import atomic_write
from skill_manager.hashing import canonical_hash, file_hash
from skill_manager.jsonc import loads_jsonc
from skill_manager.lock import lock_path, read_mounts, write_mounts
from skill_manager.model import Diagnostic, FrontMatterParser, IgnorePredicate, SkillInfo
from skill_manager.paths import within
from skill_manager.profile import Mode, Profile, Visibility, load_profile
from skill_manager.roles import Role, filter_for_role, scan_roles
from skill_manager.rules import LOADED, Rule, agent_rules, block_body, render_rules, scan_rules, splice_rules
from skill_manager.scan import scan_vault
from skill_manager.targets import AgentSpec, Projection, Target, get_target
from skill_manager.variants import MAIN, variant_info

Op = Literal["add", "modify", "delete"]
#: top-level folders of a skill that never reach a harness
NOT_MOUNTED = ("evals",)
SHIM_MARKER = "<!-- skill-manager:shim -->"


@dataclass(frozen=True)
class MountOp:
    op: Op
    #: posix path relative to the project root
    path: str
    skill: str
    #: mount folder of the skill, relative to the project root
    dir: str
    expected_hash: str | None
    content_hash: str | None
    #: ``skill`` (a mount file) or ``role`` (an agent file); ``skill`` then holds the role name
    kind: str = "skill"


@dataclass(frozen=True)
class ConfigChange:
    path: str
    expected_hash: str | None
    content_hash: str


@dataclass(frozen=True)
class TargetPlan:
    target: str
    dir: str
    config_path: str
    #: skill name → mode of every skill mounted after apply
    mounts: dict[str, str]
    ops: list[MountOp]
    skipped: list[dict[str, str]]
    config: ConfigChange | None
    budget: dict[str, Any]
    #: role name → agent file (project-relative) of every role generated for this target
    agents: dict[str, str] = field(default_factory=dict)
    #: project rule name → file that carries it (a rule file or the rules block file)
    rules: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ProjectPlan:
    vault_root: Path
    project_root: Path
    targets: list[TargetPlan]
    diagnostics: list[Diagnostic]
    lock_before: dict[str, Any]
    lock_after: dict[str, Any]
    plan_hash: str
    #: project-relative path → bytes to write (mount files and configs)
    contents: dict[str, bytes] = field(default_factory=dict, repr=False)

    @property
    def lock_changed(self) -> bool:
        return self.lock_after != self.lock_before

    @property
    def empty(self) -> bool:
        """Nothing to write: no file operation, no config change, no lock change."""
        return not self.lock_changed and all(not t.ops and t.config is None for t in self.targets)


def _sha(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _warn(code: str, path: str, message: str) -> Diagnostic:
    return {"code": code, "severity": "warning", "path": path, "message": message, "location": {},
            "evidence": "", "suggested_fixes": []}


def _outside(rel: str) -> SkillError:
    return SkillError(f"Target is outside the project root: {rel}", "access.outside_data_root", "access")


def _inside(root: Path, rel: str) -> Path:
    path = root / rel
    if not within(root, path) or path.is_symlink():
        raise _outside(rel)
    return path


def _rel(path: Path, base: Path) -> str:
    return path.relative_to(base).as_posix()


def _local_hashes(dest: Path) -> dict[str, str]:
    if not dest.is_dir():
        return {}
    hashes: dict[str, str] = {}
    for path in sorted(dest.rglob("*")):
        if path.is_symlink():
            raise _outside(str(path))
        if path.is_file():
            hashes[_rel(path, dest)] = file_hash(path)
    return hashes


def _add_front_matter(text: str, extras: Mapping[str, str], path: str, diags: list[Diagnostic]) -> str:
    """``extras`` inserted before the closing ``---``; a key the skill already sets is kept and reported."""
    lines = text.split("\n")
    close = next((i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), None) \
        if lines and lines[0].strip() == "---" else None
    if close is None:
        return "---\n" + "".join(f"{k}: {v}\n" for k, v in extras.items()) + "---\n" + text
    present = {line.split(":", 1)[0].strip() for line in lines[1:close] if ":" in line and not line.startswith(" ")}
    added = []
    for key, value in extras.items():
        if key in present:
            diags.append(_warn("skills.visibility_unsupported", path,
                               f"{key} is already set in the skill front matter; it is kept as is."))
        else:
            added.append(f"{key}: {value}")
    return "\n".join([*lines[:close], *added, *lines[close:]])


def _copy_files(vault: Path, skill: SkillInfo, extras: Mapping[str, str], diags: list[Diagnostic]
                ) -> dict[str, bytes]:
    folder = vault / skill.path
    files: dict[str, bytes] = {}
    for source in sorted(folder.rglob("*")):
        rel = _rel(source, folder)
        if source.is_symlink() or not within(folder, source):
            raise SkillError(f"Skill contains a symlink: {source}", "access.outside_data_root", "access")
        if rel.split("/", 1)[0] in NOT_MOUNTED or not source.is_file():
            continue
        data = source.read_bytes()
        if rel == "SKILL.md" and extras:
            # the scanner already read it as UTF-8; surrogateescape keeps any other bytes as they are
            text = data.decode("utf-8", "surrogateescape").replace("\r\n", "\n")
            data = _add_front_matter(text, extras, skill.skill_md, diags).encode("utf-8", "surrogateescape")
        files[rel] = data
    return files


def _shim(skill: SkillInfo, extras: Mapping[str, str], command: str, vault_display: str) -> dict[str, bytes]:
    head = [f"name: {skill.name}", f"description: {json.dumps(skill.description, ensure_ascii=False)}",
            *(f"{k}: {v}" for k, v in extras.items())]
    cmd = command.replace("{vault}", shlex.quote(vault_display)).replace("{path}", shlex.quote(skill.path)) \
        .replace("{name}", skill.name)
    body = (f"{SHIM_MARKER}\n"
            f"Generated by skill-manager from `{vault_display}/{skill.path}`; edit the skill there.\n\n"
            "The instructions of this skill live in the skill vault. Load them before acting:\n\n"
            f"```\n{cmd}\n```\n\n"
            "Then follow the loaded instructions. Files the skill mentions (`references/`, `scripts/`,\n"
            f"`assets/`) are relative to `{vault_display}/{skill.path}`.\n")
    return {"SKILL.md": ("---\n" + "\n".join(head) + "\n---\n\n" + body).encode("utf-8")}


def _mount_lock(raw: Any, where: str) -> dict[str, Any]:
    """One target entry of the lock section, shape-checked."""
    def bad(why: str) -> SkillError:
        return SkillError(f"Lock mounts entry {where!r} is invalid ({why})", "skills.lock_invalid", "validation")

    if not isinstance(raw, dict) or not isinstance(raw.get("dir"), str) or not isinstance(raw.get("skills", {}), dict):
        raise bad("expected dir and a skills map")
    for name, entry in raw.get("skills", {}).items():
        if not isinstance(entry, dict) or entry.get("mode") not in ("copy", "shim") \
                or not isinstance(entry.get("files"), dict):
            raise bad(f"skill {name!r}")
    if not isinstance(raw.get("agents_dir", ""), str) or not isinstance(raw.get("roles", {}), dict) \
            or not all(isinstance(e, dict) and isinstance(e.get("files"), dict) for e in raw.get("roles", {}).values()):
        raise bad("roles")
    if not isinstance(raw.get("rules_dir", ""), str) or not isinstance(raw.get("rules", {}), dict) \
            or not all(isinstance(e, dict) and isinstance(e.get("files"), dict) for e in raw.get("rules", {}).values()):
        raise bad("rules")
    block = raw.get("rules_block")
    if block is not None and (not isinstance(block, dict) or not isinstance(block.get("path"), str)
                              or not isinstance(block.get("hash"), str)):
        raise bad("rules_block")
    config = raw.get("config")
    if config is not None and (not isinstance(config, dict) or not isinstance(config.get("path"), str)
                               or not isinstance(config.get("values"), dict)):
        raise bad("config")
    return raw


def _three_way(skill: str, dest_rel: str, base: Mapping[str, str], local: Mapping[str, str],
               wanted: Mapping[str, str], ops: list[MountOp], skipped: list[dict[str, str]],
               kind: str = "skill") -> dict[str, str]:
    """File operations of one mounted skill (or one agent file); returns its new lock base."""
    new_base: dict[str, str] = {}
    for rel in sorted(set(base) | set(local) | set(wanted)):
        b, here, want = base.get(rel), local.get(rel), wanted.get(rel)
        path = f"{dest_rel}/{rel}"
        if here == want:
            if want is not None:
                new_base[rel] = want
        elif b is None and want is None:
            continue  # a file the user added next to the mount: not ours
        elif here == b:
            ops.append(MountOp("delete" if want is None else "add" if here is None else "modify", path, skill,
                               dest_rel, here, want, kind))
            if want is not None:
                new_base[rel] = want
        else:
            skipped.append({kind: skill, "path": path, "reason": "local_edit"})
            if b is not None:
                new_base[rel] = b
    return new_base


@dataclass
class _Ctx:
    vault: Path
    root: Path
    profile: Profile
    skills: dict[str, list[SkillInfo]]
    roles: list[Role]
    rules: list[Rule]
    parse_front_matter: FrontMatterParser | None
    vault_display: str
    diags: list[Diagnostic]
    contents: dict[str, bytes]
    #: rules block file → wanted block hash, shared by the targets of one run
    blocks: dict[str, str | None] = field(default_factory=dict)


def _wanted(ctx: _Ctx, target: Target, name: str, mode: Mode, command: str
            ) -> tuple[dict[str, bytes], Visibility, str] | None:
    """Files, effective visibility and listed description of one mount; ``None`` when it is not mounted."""
    found = ctx.skills.get(name, [])
    where = f"{target.name}:{name}"
    if len(found) != 1:
        ctx.diags.append(_warn("skills.mount_unknown_skill", where,
                               f"No single skill named {name!r} in the vault; it is not mounted."))
        return None
    skill = found[0]
    if skill.muted:
        ctx.diags.append(_warn("skills.mount_muted", skill.skill_md, f"Skill {name!r} is muted; it is not mounted."))
        return None
    if ctx.profile.is_disabled("skill", name, target=target.name):
        return None
    label = ctx.profile.variants.get(name)
    if label is not None and label != MAIN:
        skill = variant_info(ctx.vault, skill, label, parse_front_matter=ctx.parse_front_matter)
    state = ctx.profile.visibility_of(name)
    projection: Projection = target.project(state)
    if not projection.supported:
        ctx.diags.append(_warn("skills.visibility_unsupported", where,
                               f"{target.name} cannot express visibility {state!r}; the skill is mounted as 'on'."))
        state = "on"
    files = _copy_files(ctx.vault, skill, projection.front_matter, ctx.diags) if mode == "copy" \
        else _shim(skill, projection.front_matter, command, ctx.vault_display)
    return files, state, skill.description


def _config(ctx: _Ctx, target: Target, path: str, wanted: Mapping[str, str], owned: Mapping[str, str],
            skipped: list[dict[str, str]]) -> tuple[ConfigChange | None, dict[str, str]]:
    """Config change of one target and the entries it owns afterwards."""
    if not wanted and not owned:
        return None, {}
    file = _inside(ctx.root, path)
    before = file.read_bytes() if file.is_file() else None
    try:
        data, comments = loads_jsonc(before.decode("utf-8")) if before is not None else ({}, False)
    except (UnicodeError, ValueError):
        data, comments = None, False
    section = target.read_section(data) if isinstance(data, dict) else None
    if not isinstance(data, dict) or section is None:
        ctx.diags.append(_warn("skills.config_unmergeable", path,
                               f"{path} cannot be merged automatically; set the {target.name} entries by hand."))
        return None, dict(owned)
    new_owned: dict[str, str] = {}
    original = dict(section)
    for name, value in owned.items():
        if original.get(name) != value:
            skipped.append({"skill": name, "path": path, "reason": "local_edit"})
        else:
            del section[name]
    for name, value in wanted.items():
        current = original.get(name)
        if name in owned and owned[name] != current:
            continue
        if name not in owned and current is not None and current != value:
            skipped.append({"skill": name, "path": path, "reason": "local_edit"})
            continue
        section[name] = value
        new_owned[name] = value
    new_data = target.write_section(data, section)
    if new_data == data:
        return None, new_owned
    if comments:
        ctx.diags.append(_warn("skills.config_comments", path, f"{path} has comments; rewriting it drops them."))
    content = (json.dumps(new_data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    ctx.contents[path] = content
    return ConfigChange(path, None if before is None else _sha(before), _sha(content)), new_owned


def _budget(ctx: _Ctx, target: Target, tokens: int, listed: Mapping[str, tuple[Visibility, str]]
            ) -> dict[str, Any]:
    chars, long = 0, []
    for name, (state, description) in sorted(listed.items()):
        shown = target.listing(state)
        if shown == "full":
            chars += len(name) + len(description)
            if target.entry_max is not None and len(description) > target.entry_max:
                long.append(name)
        elif shown == "name":
            chars += len(name)
    limit = target.budget(tokens)
    for name in long:
        ctx.diags.append(_warn("skills.description_truncated", f"{target.name}:{name}",
                               f"{target.name} cuts descriptions at {target.entry_max} characters."))
    if limit is not None and chars > limit:
        ctx.diags.append(_warn("skills.budget_exceeded", target.name,
                               f"Mounted descriptions take {chars} characters; the {target.name} listing budget "
                               f"is about {limit}. Move rare skills to dispatch."))
    return {"skills": len(listed), "chars": chars, "budget_chars": limit, "entry_max": target.entry_max,
            "over": limit is not None and chars > limit, "long": long}


def _plan_target(ctx: _Ctx, target: Target, previous: Mapping[str, Any]
                 ) -> tuple[TargetPlan, dict[str, Any] | None]:
    settings = ctx.profile.target(target.name)
    dir_rel = (settings.dir or target.default_dir).strip("/")
    config_rel = settings.config or target.default_config
    _inside(ctx.root, dir_rel)
    command = settings.read_command or ctx.profile.read_command
    prev_dir = previous.get("dir", dir_rel)
    prev_skills: Mapping[str, Any] = previous.get("skills", {})
    ops: list[MountOp] = []
    skipped: list[dict[str, str]] = []
    mounted: dict[str, dict[str, Any]] = {}
    listed: dict[str, tuple[Visibility, str]] = {}
    configs: dict[str, str] = {}
    for name, mode in sorted(settings.mount.items()):
        rendered = _wanted(ctx, target, name, mode, command) if mode != "dispatch" else None
        if rendered is None:
            continue
        files, state, description = rendered
        dest_rel = f"{dir_rel}/{name}"
        dest = _inside(ctx.root, dest_rel)
        wanted = {rel: _sha(data) for rel, data in files.items()}
        local = _local_hashes(dest)
        entry = prev_skills.get(name) if prev_dir == dir_rel else None
        if entry is None and local and local != wanted:
            skipped.append({"skill": name, "path": dest_rel, "reason": "unmanaged"})
            ctx.diags.append(_warn("skills.mount_unmanaged", dest_rel,
                                   f"{dest_rel} exists and was not written by skill-manager; it is left alone."))
            continue
        base = entry["files"] if entry is not None else {}
        before_ops = len(ops)
        new_base = _three_way(name, dest_rel, base, local, wanted, ops, skipped)
        for op in ops[before_ops:]:
            if op.op != "delete":
                ctx.contents[op.path] = files[op.path[len(dest_rel) + 1:]]
        mounted[name] = {"mode": mode, "files": new_base}
        listed[name] = (state, description)
        value = target.project(state).config
        if value is not None:
            configs[name] = value
    for name, entry in sorted(prev_skills.items()):
        if prev_dir == dir_rel and name in mounted:
            continue
        dest_rel = f"{prev_dir}/{name}"
        _three_way(name, dest_rel, entry["files"], _local_hashes(_inside(ctx.root, dest_rel)), {}, ops, skipped)
    prev_config = previous.get("config") or {}
    owned = prev_config.get("values", {}) if prev_config.get("path", config_rel) == config_rel else {}
    change, new_owned = _config(ctx, target, config_rel, configs, owned, skipped)
    agents_dir, roles = _plan_roles(ctx, target, settings.agents_dir, set(mounted), previous, ops, skipped)
    rules_lock, rule_files = _plan_rules(ctx, target, previous, ops, skipped)
    lock: dict[str, Any] = {"dir": dir_rel, "skills": mounted, **rules_lock}
    if new_owned:
        lock["config"] = {"path": config_rel, "values": new_owned}
    if roles:
        lock["agents_dir"], lock["roles"] = agents_dir, roles
    plan = TargetPlan(target=target.name, dir=dir_rel, config_path=config_rel,
                      mounts={name: entry["mode"] for name, entry in mounted.items()}, ops=ops, skipped=skipped,
                      config=change, budget=_budget(ctx, target, settings.context_tokens, listed),
                      agents={name: f"{agents_dir}/{name}.md" for name in roles}, rules=rule_files)
    return plan, lock if mounted or new_owned or roles or rules_lock else None


def _rule_command(ctx: _Ctx) -> str:
    return ctx.profile.rule_read_command.replace("{vault}", shlex.quote(ctx.vault_display))


def _project_rules(ctx: _Ctx, target: Target) -> list[Rule]:
    return [rule for rule in ctx.rules
            if rule.roles is None and not ctx.profile.is_disabled("rule", rule.name, target=target.name)]


def _plan_files(ctx: _Ctx, wanted: Mapping[str, tuple[str, bytes]], folder: str, previous: Mapping[str, Any],
                prev_folder: str, ops: list[MountOp], skipped: list[dict[str, str]], kind: str
                ) -> dict[str, dict[str, Any]]:
    """One generated file per item (agent or rule) in ``folder``; returns the lock entries of the items."""
    generated: dict[str, dict[str, Any]] = {}
    for name, (file, content) in sorted(wanted.items()):
        want = {file: _sha(content)}
        path = _inside(ctx.root, f"{folder}/{file}")
        local = {file: file_hash(path)} if path.is_file() else {}
        entry = previous.get(name) if prev_folder == folder else None
        if entry is None and local and local != want:
            skipped.append({kind: name, "path": f"{folder}/{file}", "reason": "unmanaged"})
            ctx.diags.append(_warn("skills.mount_unmanaged", f"{folder}/{file}",
                                   f"{folder}/{file} was not written by skill-manager; it is left alone."))
            continue
        before = len(ops)
        generated[name] = {"files": _three_way(name, folder, entry["files"] if entry else {}, local, want, ops,
                                               skipped, kind)}
        if len(ops) > before:
            ctx.contents[ops[-1].path] = content
    for name, entry in sorted(previous.items()):
        if prev_folder == folder and name in generated:
            continue
        local = {rel: file_hash(path) for rel in entry["files"]
                 if (path := _inside(ctx.root, f"{prev_folder}/{rel}")).is_file()}
        _three_way(name, prev_folder, entry["files"], local, {}, ops, skipped, kind)
    return generated


def _plan_rules(ctx: _Ctx, target: Target, previous: Mapping[str, Any], ops: list[MountOp],
                skipped: list[dict[str, str]]) -> tuple[dict[str, Any], dict[str, str]]:
    """Project rules of one target: native rule files or the marker block of ``rules_file``."""
    rules = _project_rules(ctx, target)
    if target.rules_dir is not None and target.render_rule is not None:
        folder = target.rules_dir
        _inside(ctx.root, folder)
        wanted = {rule.name: (f"{rule.name}.md", target.render_rule(rule).encode("utf-8"))
                  for rule in rules if rule.activation in LOADED}
        listed = [rule for rule in rules if rule.activation not in LOADED]
        if listed:  # rule names never start with "_", so the catalog cannot clash with a rule file
            wanted["_catalog"] = ("_catalog.md", ("# Rules on request\n\n" + render_rules(listed, _rule_command(ctx))
                                                  + "\n").encode("utf-8"))
        generated = _plan_files(ctx, wanted, folder, previous.get("rules", {}),
                                previous.get("rules_dir", folder), ops, skipped, "rule")
        files = {rule.name: f"{folder}/{rule.name}.md" if rule.activation in LOADED else f"{folder}/_catalog.md"
                 for rule in rules if (rule.name if rule.activation in LOADED else "_catalog") in generated}
        return ({"rules_dir": folder, "rules": generated} if generated else {}), files
    return _plan_block(ctx, target, rules, previous.get("rules_block"), ops, skipped)


def _plan_block(ctx: _Ctx, target: Target, rules: list[Rule], previous: Mapping[str, Any] | None,
                ops: list[MountOp], skipped: list[dict[str, str]]) -> tuple[dict[str, Any], dict[str, str]]:
    rel = target.rules_file
    path = _inside(ctx.root, rel)
    block = render_rules(rules, _rule_command(ctx))
    want = _sha(block.encode("utf-8")) if block else None
    if rel in ctx.blocks:  # another target of this run already planned the same file
        if ctx.blocks[rel] != want:
            raise SkillError(f"Targets need different rules in {rel}; scope the rules with --target so that "
                             f"they agree, or project the targets one by one.", "rules.shared_block", "conflict")
        return ({"rules_block": {"path": rel, "hash": want}} if want else {}), {r.name: rel for r in rules}
    ctx.blocks[rel] = want
    before = path.read_bytes() if path.is_file() else None
    text = before.decode("utf-8", "surrogateescape") if before is not None else ""
    inner = block_body(text)
    here = _sha(inner.encode("utf-8", "surrogateescape")) if inner is not None else None
    base = previous["hash"] if previous is not None and previous["path"] == rel else None
    keep = {"rules_block": {"path": rel, "hash": base}} if base else {}
    if here == want:
        return ({"rules_block": {"path": rel, "hash": want}} if want else {}), {r.name: rel for r in rules}
    if base is None and want is None:
        return {}, {}
    if here != base:
        reason = "local_edit" if base is not None else "unmanaged"
        skipped.append({"rules": target.name, "path": rel, "reason": reason})
        ctx.diags.append(_warn("skills.mount_unmanaged" if base is None else "rules.block_edited", rel,
                               f"The rules block in {rel} was changed by hand; it is left alone."))
        return keep, {}
    content = splice_rules(text, block).encode("utf-8", "surrogateescape")
    op: Op = "add" if before is None else "delete" if not content else "modify"
    ops.append(MountOp(op, rel, "rules", "", None if before is None else _sha(before),
                       None if op == "delete" else _sha(content), "rules"))
    if op != "delete":
        ctx.contents[rel] = content
    return ({"rules_block": {"path": rel, "hash": want}} if want else {}), {r.name: rel for r in rules}


def _hint(ctx: _Ctx, role: Role) -> str:
    vault = shlex.quote(ctx.vault_display)
    tree = ctx.profile.tree_command.replace("{vault}", vault).replace("{role}", role.name)
    read = ctx.profile.role_read_command.replace("{vault}", vault).replace("{role}", role.name)
    return (f"Skills of this role live in the skill vault. List them with `{tree}` and read one with\n"
            f"`{read}`. Skills outside this role are refused.")


def _agent(ctx: _Ctx, target: Target, role: Role, mounted: set[str]) -> str:
    allowed = sorted({skill.name for skill in filter_for_role(
        [s for found in ctx.skills.values() for s in found if not s.muted], role)
        if not ctx.profile.is_disabled("skill", skill.name, role=role.name, target=target.name)})
    native = [name for name in allowed if name in mounted]
    preload = native if target.preload_max and len(native) <= target.preload_max else []
    seen = preload if target.preload_max else native
    hint = _hint(ctx, role) if set(allowed) - set(seen) else ""
    if hint and ctx.profile.dispatcher and ctx.profile.dispatcher not in allowed:
        allowed = sorted([*allowed, ctx.profile.dispatcher])
    if role.tools is not None and not target.passes_tools:
        ctx.diags.append(_warn("roles.tools_not_projected", role.role_md,
                               f"{target.name} agent files do not take tools; set permissions there by hand."))
    own = [rule for rule in agent_rules(ctx.rules, role)
           if not ctx.profile.is_disabled("rule", rule.name, role=role.name, target=target.name)]
    rules = "## Rules\n\n" + render_rules(own, _rule_command(ctx), level=3) if own else ""
    return target.render_agent(AgentSpec(role=role, preload=preload, allowed=allowed, hint=hint, rules=rules))


def _plan_roles(ctx: _Ctx, target: Target, agents_setting: str | None, mounted: set[str],
                previous: Mapping[str, Any], ops: list[MountOp], skipped: list[dict[str, str]]
                ) -> tuple[str, dict[str, dict[str, Any]]]:
    """Agent files of the roles meant for this target; returns the agents folder and the roles lock."""
    agents_dir = (agents_setting or target.agents_dir).strip("/")
    _inside(ctx.root, agents_dir)
    wanted = {role.name: (f"{role.name}.md", _agent(ctx, target, role, mounted).encode("utf-8"))
              for role in ctx.roles
              if (role.targets is None or target.name in role.targets)
              and not ctx.profile.is_disabled("role", role.name, target=target.name)}
    generated = _plan_files(ctx, wanted, agents_dir, previous.get("roles", {}),
                            previous.get("agents_dir", agents_dir), ops, skipped, "role")
    return agents_dir, generated


def plan_project(vault_root: Path, project_root: Path, targets: Sequence[str], *, profile: Profile | None = None,
                 parse_front_matter: FrontMatterParser | None = None,
                 ignore: IgnorePredicate | None = None) -> ProjectPlan:
    """Plan the projection of the vault into ``targets`` under ``project_root`` (nothing is written)."""
    vault, root = vault_root.resolve(), project_root.resolve()
    chosen = [get_target(name) for name in dict.fromkeys(targets)]
    if not chosen:
        raise SkillError("Choose at least one --target.", "usage.error", "usage")
    profile = profile if profile is not None else load_profile(vault)
    found, _diags = scan_vault(vault, parse_front_matter=parse_front_matter, ignore=ignore)
    roles, role_diags = scan_roles(vault, parse_front_matter=parse_front_matter)
    rules, rule_diags = scan_rules(vault, parse_front_matter=parse_front_matter)
    by_name: dict[str, list[SkillInfo]] = {}
    for skill in found:
        by_name.setdefault(skill.name, []).append(skill)
    ctx = _Ctx(vault=vault, root=root, profile=profile, skills=by_name, roles=roles, rules=rules,
               parse_front_matter=parse_front_matter,
               vault_display=_rel(vault, root) if within(root, vault) else vault.as_posix(),
               diags=[*role_diags, *rule_diags],
               contents={})
    before = read_mounts(vault)
    after = dict(before)
    plans: list[TargetPlan] = []
    for target in chosen:
        previous = _mount_lock(before[target.name], target.name) if target.name in before else {}
        plan, entry = _plan_target(ctx, target, previous)
        plans.append(plan)
        if entry is None:
            after.pop(target.name, None)
        else:
            after[target.name] = entry
    plan_hash = canonical_hash([str(root), str(vault),
                                [[p.target, [vars(op) for op in p.ops], None if p.config is None else vars(p.config)]
                                 for p in plans], after])
    return ProjectPlan(vault_root=vault, project_root=root, targets=plans, diagnostics=ctx.diags,
                       lock_before=before, lock_after=after, plan_hash=plan_hash, contents=ctx.contents)


def _current(path: Path) -> str | None:
    return file_hash(path) if path.is_file() else None


def _changed(path: str) -> SkillError:
    return SkillError(f"Target changed after planning: {path}", "write.hash_mismatch", "conflict")


def _prune_dirs(mount: Path) -> None:
    """Remove empty folders inside a skill mount folder, deepest first, then the folder itself if empty."""
    for folder in sorted((p for p in mount.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        if not any(folder.iterdir()):
            folder.rmdir()
    if not any(mount.iterdir()):
        mount.rmdir()


def apply_project(plan: ProjectPlan) -> None:
    """Write by the plan; every target, config and the lock section must be as planned."""
    root = plan.project_root
    if read_mounts(plan.vault_root) != plan.lock_before:
        raise _changed(str(lock_path(plan.vault_root)))
    for target in plan.targets:
        for op in target.ops:
            if _current(_inside(root, op.path)) != op.expected_hash:
                raise _changed(op.path)
        if target.config is not None and _current(_inside(root, target.config.path)) != target.config.expected_hash:
            raise _changed(target.config.path)
    for target in plan.targets:
        for op in target.ops:
            path = _inside(root, op.path)
            if op.op == "delete":
                path.unlink()
            else:
                try:
                    atomic_write(path, plan.contents[op.path], exclusive=op.expected_hash is None)
                except FileExistsError as exc:
                    raise _changed(op.path) from exc
        for mount in sorted({op.dir for op in target.ops if op.op == "delete" and op.kind == "skill"}):
            _prune_dirs(_inside(root, mount))
        if target.config is not None:
            atomic_write(_inside(root, target.config.path), plan.contents[target.config.path])
    if plan.lock_changed:
        write_mounts(plan.vault_root, plan.lock_after)
