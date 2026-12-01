# skill-manager

Management of an [Agent Skills](https://agentskills.io) vault: a folder tree
where every skill is a directory with a `SKILL.md` file. The package scans and
validates the vault, renders a tree with a router, reads a skill body with a
bounded budget, installs skills without overwriting (with a lock file and a
three-way update), attaches a dispatcher skill to a platform skills directory,
suggests a section for a new skill and renders a derived index.

Status: `0.1.0.dev0`, release candidate of `0.1.0`. Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## Principles

- Files are the source of truth: every call walks the vault live, there is no
  persistent skills index.
- Deterministic and offline: sorted traversal, sorted output, no network.
- The package never picks a skill for the agent and never executes `scripts/`.
- Writes are preview first: a plan carries a hash, and apply checks it.
- Self-contained: the package does not import its consumers. A host plugs in
  its own front matter parser and ignore rules through ports
  (`FrontMatterParser`, `IgnorePredicate` in `skill_manager.model`).

## Install

```bash
pip install skill-manager            # from PyPI, once released
# or from a checkout of this folder:
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/skill-manager --help
```

Python 3.11+, the only dependency is `click`.

## Command line

Every command prints one JSON document:
`{"ok": bool, "command": str, "result": ..., "diagnostics": [...]}`; a failure
prints `{"ok": false, "command", "error": {"code", "message", "kind"}}` and
exits with the code of its kind. The vault is `--vault PATH` (default `.`,
environment `SKILL_MANAGER_VAULT`).

| Command | What it does |
|---|---|
| `tree [--within S] [--query Q] [--all] [--max-depth N] [--text]` | Slice of the vault; deeper sections fold with a cascading count. |
| `router [--parent S] [--all]` | Direct children of a section: sections first, then skills (descriptions only). |
| `read --path P [--line-range N-M] [--budget N]` | Hash-checked body of one skill, cut by lines and characters. |
| `install --src DIR --into S [--skill N] [--adopt] [--update] [--prune] [--force-conflicts]` | Import skills; never overwrites; records `.skill-manager/lock.json`. |
| `check [--skill N]` | Read-only update status of every installed skill. |
| `attach --package DIR --to DIR --name N [--set KEY=VALUE] [--force]` | Install a dispatcher skill into `.claude/skills`, `.agents/skills`, ... |
| `place --name N [--description D]` | Section candidates for a new skill; ties are `ambiguous`. |
| `index [--format markdown\|agents-md] [--write FILE] [--command C]` | Derived table of contents or an AGENTS.md block. |
| `validate [--index FILE] [--strict] [--format json\|sarif]` | Scanner findings, duplicates, a stale index; SARIF 2.1.0 on request. |

Writing commands (`install`, `attach`, `index --write`) show a plan with a
`plan_hash`; add `--apply --if-hash <plan_hash>` to write exactly what was
reviewed. A different hash stops with `write.hash_mismatch` (exit 5).

Exit codes: 0 success, 1 operation, 2 usage, 3 validation, 4 access,
5 conflict, 6 incomplete.

## Python API

```python
from pathlib import Path

from skill_manager import (SkillError, check_duplicates, load_section_meta, plan_install, apply_install,
                           read_skill, resolve_skill, router, scan_vault, validate_vault)

vault = Path("skills")
skills, diagnostics = scan_vault(vault)                      # live walk, sorted
diagnostics += check_duplicates(skills)                      # skills.duplicate_name
children = router(skills, load_section_meta(vault), "coding")
body = read_skill(vault, resolve_skill(skills, diagnostics, "coding/code-review"), budget=4000)

plan = plan_install(Path("upstream"), vault / "imported", vault_root=vault)
print(plan.imported, plan.plan_hash)                         # nothing written yet
apply_install(plan)                                          # copy + lock file

try:
    ...
except SkillError as exc:
    print(exc.code, exc.kind, exc.exit_code)
```

Signatures of the public functions:

```python
scan_vault(vault_root, *, parse_front_matter=None, ignore=None, strict=False) -> (list[SkillInfo], list[Diagnostic])
check_duplicates(skills) -> list[Diagnostic]
load_section_meta(vault_root) -> dict[str, SectionMeta]
match_skills(skills, *, within=".", show_all=False, query=None, sections=None) -> list[SkillInfo]
filter_skills(skills, *, within=".", max_depth=6, show_all=False, query=None, sections=None) -> list[SkillInfo]
fold_sections(matched, within, max_depth, sections) -> list[dict]
router(skills, sections, parent=".", *, show_all=False) -> list[dict]
render_tree_text(rows, counts, truncated, sections, fields, *, cascade, collapsed, root_label="skills") -> str
resolve_skill(skills, findings, scope) -> SkillInfo
read_skill(vault_root, skill, *, line_range=None, budget=4000, parse_front_matter=None) -> SkillContent
plan_install(src, section_root, *, vault_root=None, skill=None, adopt=False, update=False, prune=False) -> InstallPlan
apply_install(plan, *, force_conflicts=False, record_lock=True, parse_front_matter=None, ignore=None) -> list[Diagnostic]
check_updates(vault_root, sources=None) -> list[dict]
read_lock(vault_root) -> dict[str, LockEntry];  write_lock(vault_root, entries) -> None
plan_attach(package_dir, to_dir, *, name, substitutions=None, force=False) -> AttachPlan
apply_attach(plan, *, force=False) -> None
suggest_sections(name, description, sections, skills) -> PlacementResult
render_index(skills, sections, *, show_all=False, fmt="markdown", command="skill-manager") -> str
splice_block(text, block) -> str
validate_vault(vault_root, *, index_file=None, parse_front_matter=None, ignore=None, strict=False,
               command="skill-manager") -> list[Diagnostic]
```

`scan_vault` accepts two ports: `parse_front_matter` (full text of `SKILL.md`
→ mapping; the default reads multiline YAML, `parse_yaml_lite` keeps flat
`key: value` semantics) and `ignore` (posix path of `SKILL.md` relative to
the vault → skip or not). Each diagnostic is a dict with `code`, `severity`,
`path`, `message`, `location`, `evidence` and `suggested_fixes`. Every path
the package reports is relative to the vault.

## Boundary

The package owns skill mechanics only: install and import, tree and router
descriptions, bounded read, attach, placement and duplicate checks, the
derived index and validation. Knowledge-base work (documents, search, rules,
folder types, history) belongs to its host application, and session analysis
belongs to a separate tool. A host depends on `skill-manager` as a library
and wraps its commands thinly; the package never imports a host, and its
tests prove it (`tests/test_boundary.py`, `tools/check_isolated.py`).

## Versioning

[Semantic Versioning](https://semver.org/): a **minor** release adds functions,
options or diagnostic codes; a **major** release changes a public signature,
removes a function or changes the meaning or kind of an existing error or
diagnostic code; a **patch** release fixes behaviour without changing the API.
Release tags are `skill-manager-vX.Y.Z` while the package lives inside its
host repository.

## Development

Local gates, rules for agents and the isolation check are described in
[AGENTS.md](AGENTS.md).

## License

MIT, see [LICENSE](LICENSE).
