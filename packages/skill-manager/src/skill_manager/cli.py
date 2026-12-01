"""Standalone command line interface ``skill-manager``.

Every command prints one JSON document on stdout::

    {"ok": bool, "command": str, "result": ..., "diagnostics": [...]}

A failure is ``{"ok": false, "command", "error": {"code", "message", "kind"},
"diagnostics": []}`` with the exit code of the error kind (1 operation,
2 usage, 3 validation, 4 access, 5 conflict, 6 incomplete). ``validate``
exits with 3 when a diagnostic has severity ``error``.

Writing commands (``install``, ``attach``, ``project``, ``index --write``) only show a plan
with a ``plan_hash`` unless ``--apply`` is given; ``--if-hash`` that differs
from the fresh ``plan_hash`` stops the write (``write.hash_mismatch``, 5).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

import click

from skill_manager import __version__
from skill_manager.attach import apply_attach, plan_attach
from skill_manager.errors import SkillError
from skill_manager.fsio import atomic_write
from skill_manager.hashing import canonical_hash
from skill_manager.index import render_index, splice_block
from skill_manager.install import apply_install, check_updates, plan_install
from skill_manager.model import Diagnostic, SectionMeta, SkillInfo
from skill_manager.paths import within
from skill_manager.place import suggest_sections
from skill_manager.project import apply_project, plan_project
from skill_manager.read import DEFAULT_BUDGET, read_skill, resolve_skill
from skill_manager.roles import Role, ensure_allowed, filter_for_role, find_role, scan_roles
from skill_manager.scan import check_duplicates, scan_vault
from skill_manager.sections import load_section_meta
from skill_manager.targets import target_names
from skill_manager.tree import (
    filter_skills,
    fold_sections,
    match_skills,
    render_tree_text,
    router,
    section_dicts,
    vault_counts,
)
from skill_manager.validate import has_errors, to_sarif, validate_vault

COMMANDS: dict[str, str] = {
    "tree": "Show the vault as a tree of sections and skills.",
    "router": "List the direct children of a section: sections first, then skills.",
    "read": "Read the body of one skill with a bounded budget.",
    "install": "Import skills into the vault (preview first).",
    "check": "Dry-run an update of installed skills against the lock file.",
    "attach": "Install a dispatcher skill into a platform skills directory.",
    "project": "Mount vault skills and role agents into harnesses by the profile (preview first).",
    "role": "List roles and show what a role may use.",
    "place": "Suggest sections for a new skill.",
    "index": "Render a derived table of contents of the vault.",
    "validate": "Validate the vault against the Agent Skills specification.",
}


def _emit(payload: dict[str, Any]) -> None:
    click.echo(json.dumps(payload, ensure_ascii=False, indent=2))


def _done(command: str, result: Any, diagnostics: list[Diagnostic] | None = None, *, ok: bool = True) -> None:
    _emit({"ok": ok, "command": command, "result": result, "diagnostics": diagnostics or []})


class _Group(click.Group):
    def invoke(self, ctx: click.Context) -> Any:
        try:
            return super().invoke(ctx)
        except SkillError as exc:
            _emit({"ok": False, "command": ctx.invoked_subcommand,
                   "error": {"code": exc.code, "message": exc.message, "kind": exc.kind}, "diagnostics": []})
            ctx.exit(exc.exit_code)


@click.group(cls=_Group)
@click.version_option(__version__, prog_name="skill-manager")
def main() -> None:
    """Manage an Agent Skills vault."""


def _vault_option(func: Any) -> Any:
    return click.option("--vault", type=click.Path(file_okay=False, path_type=Path), default=Path("."),
                        envvar="SKILL_MANAGER_VAULT", show_default=True,
                        help="Vault root (env SKILL_MANAGER_VAULT).")(func)


def _apply_options(func: Any) -> Any:
    func = click.option("--if-hash", "if_hash", default=None, help="Apply only if the plan still has this hash.")(func)
    return click.option("--apply", "apply_", is_flag=True, help="Write; without it only the plan is shown.")(func)


def _load(vault: Path) -> tuple[list[SkillInfo], list[Diagnostic], dict[str, SectionMeta]]:
    skills, diags = scan_vault(vault)
    return skills, [*diags, *check_duplicates(skills)], load_section_meta(vault)


def _role(vault: Path, name: str | None) -> Role | None:
    if name is None:
        return None
    roles, diags = scan_roles(vault)
    return find_role(roles, diags, name)


def _for_role(skills: list[SkillInfo], role: Role | None) -> list[SkillInfo]:
    return skills if role is None else filter_for_role(skills, role)


def _role_option(func: Any) -> Any:
    return click.option("--role", "role_name", default=None, help="Only skills this role may use.")(func)


def _cas(if_hash: str | None, plan_hash: str) -> None:
    if if_hash is not None and if_hash != plan_hash:
        raise SkillError("The plan changed since preview; review it again.", "write.hash_mismatch", "conflict")


def _skill_row(skill: SkillInfo) -> dict[str, Any]:
    return {"name": skill.name, "path": skill.path, "section": skill.section, "description": skill.description,
            "muted": skill.muted}


@main.command(help=COMMANDS["tree"])
@_vault_option
@click.option("--within", default=".", show_default=True, help="Section to slice.")
@click.option("--query", default=None, help="Substring of names, descriptions, paths or section metadata.")
@click.option("--all", "show_all", is_flag=True, help="Include muted skills.")
@click.option("--max-depth", type=click.IntRange(min=1), default=6, show_default=True)
@click.option("--text", is_flag=True, help="Print the ASCII tree instead of JSON.")
@_role_option
def tree(vault: Path, within: str, query: str | None, show_all: bool, max_depth: int, text: bool,
         role_name: str | None) -> None:
    skills, diags, sections = _load(vault)
    skills = _for_role(skills, _role(vault, role_name))
    shown = filter_skills(skills, within=within, max_depth=max_depth, show_all=show_all, query=query,
                          sections=sections)
    folds = fold_sections(match_skills(skills, within=within, show_all=show_all, query=query, sections=sections),
                          within, max_depth, sections)
    if text:
        click.echo(render_tree_text([asdict(s) for s in shown], vault_counts(skills), False, section_dicts(sections),
                                    ("name", "path", "description", "muted"),
                                    cascade={f["path"]: f["count"] for f in folds},
                                    collapsed={f["path"] for f in folds if f["collapsed"]},
                                    root_label=vault.resolve().name or "skills"))
        return
    _done("tree", {"counts": vault_counts(skills), "sections": folds, "skills": [_skill_row(s) for s in shown]},
          diags)


@main.command("router", help=COMMANDS["router"])
@_vault_option
@click.option("--parent", default=".", show_default=True)
@click.option("--all", "show_all", is_flag=True, help="Include muted skills.")
@_role_option
def router_command(vault: Path, parent: str, show_all: bool, role_name: str | None) -> None:
    skills, diags, sections = _load(vault)
    skills = _for_role(skills, _role(vault, role_name))
    _done("router", router(skills, sections, parent, show_all=show_all), diags)


@main.command(help=COMMANDS["read"])
@_vault_option
@click.option("--path", "scope", required=True, help="Skill folder (or its SKILL.md) relative to the vault.")
@click.option("--line-range", default=None, help="N, N-M or N-.")
@click.option("--budget", type=click.IntRange(min=1), default=DEFAULT_BUDGET, show_default=True)
@_role_option
def read(vault: Path, scope: str, line_range: str | None, budget: int, role_name: str | None) -> None:
    role = _role(vault, role_name)
    skills, diags = scan_vault(vault)
    skill = resolve_skill(skills, diags, scope)
    if role is not None:
        ensure_allowed(role, skill)
    content = read_skill(vault, skill, line_range=line_range, budget=budget)
    _done("read", {"path": skill.path, "skill_md": skill.skill_md, "name": content.name,
                   "description": content.description, "muted": skill.muted, "content": content.content,
                   "hash": content.hash, "truncated": content.truncated, "source_len": content.source_len})


@main.command(help=COMMANDS["install"])
@_vault_option
@click.option("--src", type=click.Path(path_type=Path), required=True, help="A skill folder or a repository.")
@click.option("--into", "section", required=True, help="Vault section to install into.")
@click.option("--skill", default=None, help="Only this skill (folder name without `!`).")
@click.option("--adopt", is_flag=True, help="Record skills already in the vault in the lock file.")
@click.option("--update", is_flag=True, help="Patch installed skills (three-way, local edits kept).")
@click.option("--prune", is_flag=True, help="With --update: delete files removed upstream.")
@click.option("--force-conflicts", is_flag=True, help="Apply the rest and leave conflicting files untouched.")
@_apply_options
def install(vault: Path, src: Path, section: str, skill: str | None, adopt: bool, update: bool, prune: bool,
            force_conflicts: bool, apply_: bool, if_hash: str | None) -> None:
    vault = vault.resolve()
    section_root = vault / section
    if not within(vault, section_root):
        raise SkillError(f"Section is outside the vault: {section}", "access.outside_data_root", "access")
    plan = plan_install(src, section_root, vault_root=vault, skill=skill, adopt=adopt, update=update, prune=prune)
    _cas(if_hash, plan.plan_hash)
    diags = apply_install(plan, force_conflicts=force_conflicts) if apply_ else []
    _done("install", {"imported": plan.imported, "adopted": plan.adopted, "skipped": plan.skipped,
                      "manifest": plan.manifest,
                      "updates": {name: [asdict(op) for op in ops] for name, ops in plan.updates.items()},
                      "conflicts": plan.conflicts, "plan_hash": plan.plan_hash, "applied": apply_}, diags)


@main.command(help=COMMANDS["check"])
@_vault_option
@click.option("--skill", default=None, help="Only this skill.")
def check(vault: Path, skill: str | None) -> None:
    rows = check_updates(vault.resolve())
    _done("check", [r for r in rows if skill is None or r["skill"] == skill])


def _substitutions(pairs: tuple[str, ...]) -> dict[str, str]:
    result: dict[str, str] = {}
    for pair in pairs:
        key, sep, value = pair.partition("=")
        if not sep or not key:
            raise SkillError(f"--set expects KEY=VALUE, got {pair!r}", "usage.error", "usage")
        result[key] = value
    return result


@main.command(help=COMMANDS["attach"])
@click.option("--package", "package_dir", type=click.Path(path_type=Path), required=True,
              help="Folder of the dispatcher skill to install.")
@click.option("--to", "to_dir", type=click.Path(path_type=Path), required=True,
              help="Platform skills directory (.claude/skills, .agents/skills, ...).")
@click.option("--name", required=True, help="Folder name of the installed skill.")
@click.option("--set", "pairs", multiple=True, help="Substitution in SKILL.md files: KEY=VALUE (repeatable).")
@click.option("--force", is_flag=True, help="Update an existing installation.")
@_apply_options
def attach(package_dir: Path, to_dir: Path, name: str, pairs: tuple[str, ...], force: bool, apply_: bool,
           if_hash: str | None) -> None:
    plan = plan_attach(package_dir, to_dir, name=name, substitutions=_substitutions(pairs), force=force)
    _cas(if_hash, plan.plan_hash)
    if apply_:
        apply_attach(plan, force=force)
    _done("attach", {"path": str(plan.dest), "files": len(plan.files), "manifest": plan.manifest,
                     "plan_hash": plan.plan_hash, "applied": apply_})


@main.command(help=COMMANDS["project"])
@_vault_option
@click.option("--project-root", type=click.Path(file_okay=False, path_type=Path), default=Path("."),
              show_default=True, help="Folder the target directories and configs are relative to.")
@click.option("--target", "targets", multiple=True, required=True, type=click.Choice(target_names()),
              help="Harness to project into (repeatable).")
@_apply_options
def project(vault: Path, project_root: Path, targets: tuple[str, ...], apply_: bool, if_hash: str | None) -> None:
    plan = plan_project(vault, project_root, targets)
    _cas(if_hash, plan.plan_hash)
    if apply_:
        apply_project(plan)
    _done("project", {
        "targets": [{"target": t.target, "dir": t.dir, "config_path": t.config_path, "mounts": t.mounts,
                     "agents": t.agents,
                     "ops": [asdict(op) for op in t.ops], "skipped": t.skipped,
                     "config": None if t.config is None else asdict(t.config), "budget": t.budget}
                    for t in plan.targets],
        "lock_changed": plan.lock_changed, "empty": plan.empty, "plan_hash": plan.plan_hash, "applied": apply_,
    }, plan.diagnostics)


@main.group(cls=_Group, help=COMMANDS["role"])
def role() -> None:
    """Roles of the vault: ``roles/<name>/ROLE.md``."""


def _role_row(item: Role, skills: list[SkillInfo]) -> dict[str, Any]:
    return {"name": item.name, "description": item.description, "mode": item.mode, "path": item.role_md,
            "skills": len(filter_for_role(skills, item))}


@role.command("list", help="List the roles of the vault.")
@_vault_option
def role_list(vault: Path) -> None:
    roles, diags = scan_roles(vault)
    skills, _ = scan_vault(vault)
    _done("role list", [_role_row(item, skills) for item in roles], diags)


@role.command("show", help="Show one role with the skills it may use.")
@_vault_option
@click.option("--name", required=True)
def role_show(vault: Path, name: str) -> None:
    item = _role(vault, name)
    assert item is not None
    skills, _ = scan_vault(vault)
    _done("role show", {**_role_row(item, skills), "model": item.model, "allow": item.skills, "deny": item.deny,
                        "rules": item.rules, "tools": item.tools, "targets": item.targets, "body": item.body,
                        "allowed": [s.path for s in filter_for_role(skills, item)]})


@main.command(help=COMMANDS["place"])
@_vault_option
@click.option("--name", required=True)
@click.option("--description", default="")
def place(vault: Path, name: str, description: str) -> None:
    skills, diags, sections = _load(vault)
    result = suggest_sections(name, description, sections, skills)
    _done("place", {"candidates": [asdict(c) for c in result.candidates], "ambiguous": result.ambiguous,
                    "duplicate_of": result.duplicate_of}, diags)


def _sha(data: bytes | None) -> str | None:
    return None if data is None else "sha256:" + hashlib.sha256(data).hexdigest()


@main.command(help=COMMANDS["index"])
@_vault_option
@click.option("--format", "fmt", type=click.Choice(["markdown", "agents-md"]), default="markdown",
              show_default=True)
@click.option("--write", "target", type=click.Path(dir_okay=False, path_type=Path), default=None,
              help="File to write (agents-md: the marked block is spliced in).")
@click.option("--all", "show_all", is_flag=True, help="Include muted skills.")
@click.option("--command", "hint", default="skill-manager", show_default=True,
              help="CLI prefix of the tree/read hints in the AGENTS.md block.")
@_apply_options
def index(vault: Path, fmt: str, target: Path | None, show_all: bool, hint: str, apply_: bool,
          if_hash: str | None) -> None:
    skills, diags, sections = _load(vault)
    text = render_index(skills, sections, show_all=show_all, fmt="agents-md" if fmt == "agents-md" else "markdown",
                        command=hint)
    if target is None:
        if apply_ or if_hash:
            raise SkillError("--apply and --if-hash need --write PATH.", "usage.error", "usage")
        _done("index", {"format": fmt, "text": text}, diags)
        return
    before = target.read_bytes() if target.is_file() else None
    try:
        old = None if before is None else before.decode("utf-8")
    except UnicodeError as exc:
        raise SkillError(f"Could not read {target}", "file.unreadable", "incomplete") from exc
    new = splice_block(old or "", text) if fmt == "agents-md" else text
    payload = new.encode("utf-8")
    plan_hash = canonical_hash([str(target), _sha(before), _sha(payload)])
    _cas(if_hash, plan_hash)
    changed = payload != before
    if apply_ and changed:
        atomic_write(target, payload)
    _done("index", {"format": fmt, "path": str(target), "changed": changed, "plan_hash": plan_hash,
                    "applied": apply_}, diags)


@main.command(help=COMMANDS["validate"])
@_vault_option
@click.option("--index", "index_file", type=click.Path(dir_okay=False, path_type=Path), default=None,
              help="Derived index to compare with the vault.")
@click.option("--strict", is_flag=True, help="Add specification checks beyond the host scanner.")
@click.option("--format", "fmt", type=click.Choice(["json", "sarif"]), default="json", show_default=True)
@click.option("--command", "hint", default="skill-manager", show_default=True,
              help="CLI prefix expected in the AGENTS.md block hints.")
@click.pass_context
def validate(ctx: click.Context, vault: Path, index_file: Path | None, strict: bool, fmt: str, hint: str) -> None:
    diags = validate_vault(vault, index_file=index_file, strict=strict, command=hint)
    failed = has_errors(diags)
    if fmt == "sarif":
        _emit(to_sarif(diags, version=__version__, base_uri=vault.resolve().as_uri() + "/"))
    else:
        errors = sum(1 for d in diags if d.get("severity") == "error")
        _done("validate", {"errors": errors, "warnings": len(diags) - errors}, diags, ok=not failed)
    if failed:
        ctx.exit(3)
