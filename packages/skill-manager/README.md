# skill-manager

Management of an [Agent Skills](https://agentskills.io) vault: a folder tree
where every skill is a directory with a `SKILL.md` file. The package scans and
validates the vault, renders a tree with a router, reads a skill body with a
bounded budget, installs skills without overwriting and attaches a dispatcher
skill to a platform skills directory.

Status: `0.1.0.dev0`, skeleton. Commands are stubs that fail with
`usage.not_implemented`; each one gets its body in a later release step (see
[CHANGELOG.md](CHANGELOG.md)).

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
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/skill-manager --help
```

## Python API

```python
from pathlib import Path

from skill_manager import SkillError, check_duplicates, scan_vault

skills, diagnostics = scan_vault(Path("skills"))            # live walk, sorted
diagnostics += check_duplicates(skills)                      # skills.duplicate_name
strict = scan_vault(Path("skills"), strict=True)[1]          # + specification checks

try:
    ...
except SkillError as exc:
    print(exc.code, exc.kind, exc.exit_code)
```

`scan_vault` accepts two ports: `parse_front_matter` (full text of `SKILL.md`
→ mapping; the default reads multiline YAML, `parse_yaml_lite` keeps flat
`key: value` semantics) and `ignore` (posix path of `SKILL.md` relative to
the vault → skip or not). Each diagnostic is a dict with `code`, `severity`,
`path`, `message`, `location`, `evidence` and `suggested_fixes`.

Exit codes: 0 success, 1 operation, 2 usage, 3 validation, 4 access,
5 conflict, 6 incomplete.

## Development

Local gates, rules for agents and the isolation check are described in
[AGENTS.md](AGENTS.md).

## License

MIT, see [LICENSE](LICENSE).
