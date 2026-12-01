"""Vault validation: scanner findings, duplicate names, a stale derived index; SARIF export."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from skill_manager.evals import check_evals
from skill_manager.index import BEGIN, END, render_index
from skill_manager.lint import lint_skills
from skill_manager.model import Diagnostic, FrontMatterParser, IgnorePredicate
from skill_manager.roles import role_checks, scan_roles
from skill_manager.rules import rule_checks, scan_rules
from skill_manager.scan import check_duplicates, scan_vault
from skill_manager.sections import load_section_meta

SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"
INFORMATION_URI = "https://agentskills.io"
_LEVELS = {"error": "error", "warning": "warning"}


def _stale(index_file: Path, why: str, command: str) -> Diagnostic:
    return {"code": "skills.index_stale", "severity": "error", "path": str(index_file),
            "message": f"Derived skill index is stale: {why}.", "location": {}, "evidence": "",
            "suggested_fixes": [f"{command} index --write {index_file} --apply"]}


def check_index(index_file: Path, expected_markdown: str, expected_block: str, command: str) -> list[Diagnostic]:
    """A file with the AGENTS.md markers is compared by its block, any other file as a whole."""
    try:
        text = index_file.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return [_stale(index_file, "the file is missing or unreadable", command)]
    if BEGIN in text and END in text:
        block = text[text.index(BEGIN):text.index(END) + len(END)] + "\n"
        return [] if block == expected_block else [_stale(index_file, "the marked block differs", command)]
    return [] if text == expected_markdown else [_stale(index_file, "the file differs", command)]


def validate_vault(vault_root: Path, *, index_file: Path | None = None,
                   parse_front_matter: FrontMatterParser | None = None, ignore: IgnorePredicate | None = None,
                   strict: bool = False, command: str = "skill-manager", lint: bool = False) -> list[Diagnostic]:
    """``scan_vault`` + ``check_duplicates`` + roles; a given ``index_file`` must equal ``render_index``.

    ``command`` is the CLI prefix used in AGENTS.md hints and suggested fixes.
    """
    skills, diags = scan_vault(vault_root, parse_front_matter=parse_front_matter, ignore=ignore, strict=strict)
    from skill_manager.targets import target_names

    roles, role_diags = scan_roles(vault_root, parse_front_matter=parse_front_matter)
    rules, rule_diags = scan_rules(vault_root, parse_front_matter=parse_front_matter)
    diags = [*diags, *check_duplicates(skills), *role_diags, *role_checks(roles, skills, target_names()),
             *check_evals(vault_root, skills), *rule_diags, *rule_checks(rules, roles),
             *(lint_skills(vault_root, skills) if lint else [])]
    if index_file is not None:
        sections = load_section_meta(vault_root)
        diags += check_index(index_file, render_index(skills, sections),
                             render_index(skills, sections, fmt="agents-md", command=command), command)
    return diags


def to_agnix(diagnostics: Sequence[Diagnostic], *, version: str, files_checked: int) -> dict[str, Any]:
    """The JSON shape of ``agnix --format json``, so reports of both tools can be merged."""
    rows = []
    for diag in diagnostics:
        level = diag.get("severity") if diag.get("severity") in ("error", "warning") else "info"
        location = diag.get("location") or {}
        fixes = diag.get("suggested_fixes") or []
        rows.append({"level": level, "rule": diag["code"], "file": diag["path"],
                     "line": int(location.get("line") or 1), "column": 1, "message": diag["message"],
                     **({"suggestion": fixes[0]} if fixes else {}), "category": str(diag["code"]).split(".")[0],
                     "applies_to_tool": "skill-manager"})
    summary = {level: sum(1 for row in rows if row["level"] == level) for level in ("error", "warning", "info")}
    return {"version": version, "files_checked": files_checked, "diagnostics": rows,
            "summary": {"errors": summary["error"], "warnings": summary["warning"], "info": summary["info"]}}


def has_errors(diagnostics: Sequence[Diagnostic]) -> bool:
    return any(d.get("severity") == "error" for d in diagnostics)


def to_sarif(diagnostics: Sequence[Diagnostic], *, version: str, base_uri: str) -> dict[str, Any]:
    """SARIF 2.1.0: one rule per diagnostic code, locations relative to the ``VAULT`` base."""
    rules = sorted({str(d["code"]) for d in diagnostics})
    results: list[dict[str, Any]] = []
    for d in diagnostics:
        location: dict[str, Any] = {"artifactLocation": {"uri": str(d["path"]), "uriBaseId": "VAULT"}}
        line = (d.get("location") or {}).get("line")
        if line:
            location["region"] = {"startLine": line}
        results.append({"ruleId": d["code"], "ruleIndex": rules.index(str(d["code"])),
                        "level": _LEVELS.get(str(d.get("severity")), "note"),
                        "message": {"text": d["message"]}, "locations": [{"physicalLocation": location}]})
    driver = {"name": "skill-manager", "version": version, "informationUri": INFORMATION_URI,
              "rules": [{"id": rule, "shortDescription": {"text": rule}} for rule in rules]}
    return {"$schema": SARIF_SCHEMA, "version": "2.1.0",
            "runs": [{"tool": {"driver": driver}, "originalUriBaseIds": {"VAULT": {"uri": base_uri}},
                      "results": results}]}
