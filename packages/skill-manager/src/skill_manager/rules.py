"""Rules: ``<vault>/rules/<name>/RULE.md`` — invariants an agent keeps while it works.

Front matter::

    name: style               # equals the folder name, Agent Skills name rules
    description: Code style of the project.
    activation: always        # always | globs | description | manual (default always)
    globs: ["src/**/*.py"]    # required for ``globs``
    roles: [reviewer]         # role-only rule; absent — a rule of the whole project
    priority: must            # must | should (default must)

The body is the rule text. ``project`` projects rules natively
(:mod:`skill_manager.project`):

* a project rule (no ``roles``) goes into the harness rules: Claude Code —
  ``.claude/rules/<name>.md`` (``globs`` → ``paths:``); OpenCode / Kilo — the
  ``AGENTS.md`` block between :data:`BLOCK_BEGIN` and :data:`BLOCK_END`, where
  a ``globs`` rule carries a scope note because these harnesses have no masks;
  ``description`` / ``manual`` rules are only listed (``_catalog.md`` in Claude)
  with the command that reads them;
* a role rule (``roles`` of the rule or ``rules`` of ``ROLE.md``) goes into the
  agent file of the role.

The profile switches rules off (``disable rule NAME [--role] [--target]``).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from skill_manager.errors import SkillError
from skill_manager.frontmatter import body_of, parse_front_matter as _default_parser
from skill_manager.model import Diagnostic, FrontMatterParser
from skill_manager.roles import Role, _strings
from skill_manager.scan import NAME_MAX, NAME_RE, _diag

RULES_DIR = "rules"
RULE_FILE = "RULE.md"
ACTIVATIONS = ("always", "globs", "description", "manual")
PRIORITIES = ("must", "should")
#: activations that load the rule text by themselves; the others are only listed
LOADED = ("always", "globs")
BLOCK_BEGIN = "<!-- skill-manager:rules -->"
BLOCK_END = "<!-- /skill-manager:rules -->"


@dataclass(frozen=True)
class Rule:
    name: str
    #: ``rules/<name>/RULE.md`` relative to the vault
    rule_md: str
    description: str
    activation: str
    globs: tuple[str, ...]
    #: roles the rule belongs to; ``None`` — a rule of the whole project
    roles: tuple[str, ...] | None
    priority: str
    body: str


def _rule(rel_md: str, folder: str, front: dict[str, Any], body: str, diags: list[Diagnostic]) -> Rule | None:
    errors = len(diags)
    name = front.get("name")
    if not isinstance(name, str) or name != folder or not NAME_RE.match(name) or len(name) > NAME_MAX:
        diags.append(_diag(rel_md, "rules.bad_name", f"name «{name}» должно совпадать с папкой «{folder}» "
                           f"и состоять из строчных латинских букв, цифр и дефисов (до {NAME_MAX})."))
    description = front.get("description")
    if not isinstance(description, str) or not description.strip():
        diags.append(_diag(rel_md, "rules.missing_description", "Нет description: правило не выбрать по описанию."))
    activation = front.get("activation", "always")
    if activation not in ACTIVATIONS:
        diags.append(_diag(rel_md, "rules.bad_activation", f"activation «{activation}»: допустимо "
                           f"{' | '.join(ACTIVATIONS)}."))
    priority = front.get("priority", "must")
    if priority not in PRIORITIES:
        diags.append(_diag(rel_md, "rules.bad_priority", f"priority «{priority}»: допустимо {' | '.join(PRIORITIES)}."))
    lists: dict[str, tuple[str, ...] | None] = {}
    for key in ("globs", "roles"):
        if key in front:
            lists[key] = _strings(front[key])
            if lists[key] is None:
                diags.append(_diag(rel_md, "rules.bad_list", f"{key} должно быть списком строк."))
    if activation == "globs" and not lists.get("globs"):
        diags.append(_diag(rel_md, "rules.missing_globs", "activation globs требует непустой список globs."))
    if len(diags) > errors:
        return None
    return Rule(name=str(name), rule_md=rel_md, description=str(description).strip(), activation=str(activation),
                globs=lists.get("globs") or (), roles=lists.get("roles") or None, priority=str(priority), body=body)


def scan_rules(vault_root: Path, *, parse_front_matter: FrontMatterParser | None = None
               ) -> tuple[list[Rule], list[Diagnostic]]:
    """Rules of the vault sorted by name, plus diagnostics of the broken ones (skipped)."""
    parser = parse_front_matter or _default_parser
    rules: list[Rule] = []
    diags: list[Diagnostic] = []
    base = vault_root / RULES_DIR
    for rule_md in sorted(base.glob(f"*/{RULE_FILE}")) if base.is_dir() else []:
        rel_md = rule_md.relative_to(vault_root).as_posix()
        try:
            text = rule_md.read_bytes().decode("utf-8").replace("\r\n", "\n")
            front = parser(text)
        except Exception:  # noqa: BLE001 - one broken rule must not hide the others
            front = None
        if not front:
            diags.append(_diag(rel_md, "rules.missing_front_matter", "Нет читаемого front matter в RULE.md."))
            continue
        rule = _rule(rel_md, rule_md.parent.name, front, body_of(text), diags)
        if rule is not None:
            rules.append(rule)
    return rules, diags


def rule_checks(rules: Sequence[Rule], roles: Sequence[Role]) -> list[Diagnostic]:
    """Warnings across rules and roles: names on either side that point at nothing."""
    role_names = {role.name for role in roles}
    rule_names = {rule.name for rule in rules}
    diags = [_diag(rule.rule_md, "rules.unknown_role", f"roles: роли «{name}» нет в хранилище.", severity="warning")
             for rule in rules for name in rule.roles or () if name not in role_names]
    diags += [_diag(role.role_md, "roles.unknown_rule", f"rules: правила «{name}» нет в хранилище.",
                    severity="warning") for role in roles for name in role.rules if name not in rule_names]
    return diags


def find_rule(rules: Sequence[Rule], diags: Sequence[Diagnostic], name: str) -> Rule:
    """The rule by name; its own scan finding or ``rules.not_found`` otherwise."""
    for rule in rules:
        if rule.name == name:
            return rule
    for diag in diags:
        if diag["path"] == f"{RULES_DIR}/{name}/{RULE_FILE}":
            raise SkillError(f"{diag['path']}: {diag['message']}", str(diag["code"]), "validation")
    raise SkillError(f"Правило не найдено: {name}", "rules.not_found")


def belongs_to(rule: Rule, role: Role) -> bool:
    """The rule names the role or the role names the rule."""
    return role.name in (rule.roles or ()) or rule.name in role.rules


def rules_for_role(rules: Sequence[Rule], role: Role, *, conditional: bool = False) -> list[Rule]:
    """``always`` rules of the project plus the rules of ``role``; ``conditional`` adds the other project rules."""
    return [rule for rule in rules
            if belongs_to(rule, role) or rule.roles is None and (conditional or rule.activation == "always")]


def agent_rules(rules: Sequence[Rule], role: Role) -> list[Rule]:
    """Rules the agent file of ``role`` carries: its own, plus listed project rules the harness does not load."""
    return [rule for rule in rules if belongs_to(rule, role) and (rule.roles is not None
                                                                  or rule.activation not in LOADED)]


def scope_note(rule: Rule) -> str:
    return "Applies to files matching " + ", ".join(f"`{mask}`" for mask in rule.globs) + "."


def rule_section(rule: Rule, *, level: int = 2, scoped: bool = True) -> str:
    """Heading, scope note (for ``globs`` when ``scoped``) and the body of one rule."""
    head = "#" * level + f" {rule.name}" + (" (should)" if rule.priority == "should" else "")
    parts = [head]
    if scoped and rule.activation == "globs":
        parts.append(scope_note(rule))
    body = rule.body.strip("\n")
    if body:
        parts.append(body)
    return "\n\n".join(parts)


def catalog_line(rule: Rule, read_command: str) -> str:
    return f"- `{rule.name}` ({rule.activation}): {rule.description} Read it with `{read_command}`."


def render_rules(rules: Sequence[Rule], read_command: str, *, level: int = 2, scoped: bool = True) -> str:
    """Loaded rules in full and the others as a catalog; ``""`` for no rules."""
    loaded = [rule_section(rule, level=level, scoped=scoped) for rule in rules if rule.activation in LOADED]
    listed = [catalog_line(rule, read_command.replace("{name}", rule.name)) for rule in rules
              if rule.activation not in LOADED]
    if listed:
        loaded.append("When a task matches one of these rules, read it first:\n\n" + "\n".join(listed))
    return "\n\n".join(loaded)


def find_block(text: str) -> tuple[int, int] | None:
    """Start and end offsets of the rules block (markers included) or ``None``."""
    start = text.find(BLOCK_BEGIN)
    end = text.find(BLOCK_END, start + 1) if start >= 0 else -1
    return (start, end + len(BLOCK_END)) if end >= 0 else None


def block_body(text: str) -> str | None:
    """Inside of the rules block without the newlines next to the markers, or ``None``."""
    found = find_block(text)
    return None if found is None else text[found[0] + len(BLOCK_BEGIN):found[1] - len(BLOCK_END)].strip("\n")


def splice_rules(text: str, block: str) -> str:
    """``text`` with the rules block replaced, appended or (``block == ""``) removed."""
    found = find_block(text)
    wrapped = f"{BLOCK_BEGIN}\n{block}\n{BLOCK_END}" if block else ""
    if found is None:
        if not wrapped:
            return text
        return (text.rstrip("\n") + "\n\n" if text.strip() else "") + wrapped + "\n"
    head, tail = text[:found[0]], text[found[1]:]
    if wrapped:
        return head + wrapped + tail
    joined = head.rstrip("\n") + ("\n\n" if head.strip() and tail.strip() else "") + tail.lstrip("\n")
    return joined.rstrip("\n") + "\n" if joined.strip() else ""
