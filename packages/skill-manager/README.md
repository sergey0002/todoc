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
| `tree [--within S] [--query Q] [--all] [--max-depth N] [--text] [--role R]` | Slice of the vault; deeper sections fold with a cascading count. |
| `router [--parent S] [--all] [--role R]` | Direct children of a section: sections first, then skills (descriptions only). |
| `read --path P [--line-range N-M] [--budget N] [--role R]` | Hash-checked body of one skill, cut by lines and characters; a skill outside the role is `roles.skill_not_allowed` (exit 4). |
| `install --src DIR --into S [--skill N] [--adopt] [--update] [--prune] [--force-conflicts] [--fail-on LEVEL]` | Import skills; never overwrites; records `.skill-manager/lock.json`; runs configured scanners. |
| `check [--skill N]` | Read-only update status of every installed skill with `metadata.version` and the source `rev`; scans incoming updates. |
| `attach --package DIR --to DIR --name N [--set KEY=VALUE] [--force]` | Install a dispatcher skill into `.claude/skills`, `.agents/skills`, ... |
| `place --name N [--description D]` | Section candidates for a new skill; ties are `ambiguous`. |
| `index [--format markdown\|agents-md] [--write FILE] [--command C]` | Derived table of contents or an AGENTS.md block. |
| `validate [--index FILE] [--strict] [--lint] [--format json\|sarif\|agnix]` | Scanner findings, duplicates, a stale index; quality lint; SARIF 2.1.0 or the agnix report shape on request. |
| `project --target claude\|opencode\|kilo [--target ...] [--project-root DIR]` | Mount skills into harnesses by `.skill-manager/profile.json`; see below. |
| `role list`, `role show --name R` | Roles of the vault and the skills each may use. |
| `enable\|disable skill\|rule\|role NAME [--role R] [--target T]` | Switch an item in the profile; skill files stay untouched. |
| `variant add --skill X --label L [--from DIR]`, `variant list`, `variant activate X@L` | Alternative folders of a skill; `project` mounts the active one. |
| `rule list [--role R] [--conditional] [--all]`, `rule read --name N` | Rules of the vault; `--role R` gives the `always` rules of the project plus the rules of R. |
| `profile` | Effective state: disabled items (mutes as `source: mute`) and active variants. |
| `eval show --skill X`, `eval export --skill X --format agentskills\|skillgrade\|promptfoo [--variants main,b] --out DIR`, `eval import --skill X --report PATH [--variant L]` | Evaluation sets: check, export to an external runner, import its report with a recommendation. |

Writing commands (`install`, `attach`, `project`, `index --write`) show a plan with a
`plan_hash`; add `--apply --if-hash <plan_hash>` to write exactly what was
reviewed. A different hash stops with `write.hash_mismatch` (exit 5).

Exit codes: 0 success, 1 operation, 2 usage, 3 validation, 4 access,
5 conflict, 6 incomplete.

## Projection into harnesses

Frequent skills work best through the native mechanism of a harness:
the harness lists them, re-sends the list after compaction, offers `/name`,
honours `paths`, `context: fork` and subagent `skills:`. Rare skills stay
behind the dispatcher and cost nothing in the listing. The choice lives in
`<vault>/.skill-manager/profile.json`, never in `SKILL.md`, so the lock does
not see a local edit and updates from the source do not conflict:

```json
{"schema_version": 1,
 "read_command": "skill-manager read --vault {vault} --path {path}",
 "visibility": {"brainstorming": "user-only", "legacy-deploy": "off"},
 "targets": {"claude": {"mount": {"systematic-debugging": "copy", "brainstorming": "shim"}},
             "kilo":   {"dir": ".kilo/skills", "mount": {"systematic-debugging": "shim"}}}}
```

| Mount | What lands in `<dir>/<name>/` |
|---|---|
| `copy` | The skill folder without `evals/`. |
| `shim` | `SKILL.md` with `name`, `description` and a body that tells the agent to run `read_command` (`{vault}`, `{path}`, `{name}` are substituted). |
| `dispatch` (default) | Nothing; the dispatcher serves the skill. |

| Visibility | Claude Code (`.claude/settings.json`) | OpenCode / Kilo |
|---|---|---|
| `on` (default) | — | — |
| `name-only` | `skillOverrides: name-only` | not expressible: warning, mounted as `on` |
| `user-only` | `skillOverrides: user-invocable-only` | `disable-model-invocation: true` in the mounted `SKILL.md` |
| `off` | `skillOverrides: off` | `permission.skill: deny` (`opencode.json`, `.kilo/kilo.jsonc`) |

Default directories: `.claude/skills`, `.opencode/skills`, `.kilo/skills`;
`targets.<t>.dir` and `targets.<t>.config` override them. Every written file
and every config entry `project` owns is recorded in the lock section
`mounts`. A repeated run compares three hashes per file (lock, disk,
rendered): a file edited by hand is kept and reported as `local_edit`; a
folder that `project` did not write is `unmanaged` and left alone; a skill
switched back to `dispatch` is removed together with its config entries.
Config entries written by the user are never changed. A JSONC config loses
its comments when rewritten (warning `skills.config_comments`); the newer
OpenCode rule list `permissions: [...]` is not merged
(`skills.config_unmergeable`).

The result also reports the listing budget: characters of mounted names and
descriptions against the harness limit (Claude Code: about 1 % of
`context_tokens`, default 200 000, at four characters per token, and 1536
characters per description). Warnings: `skills.budget_exceeded`,
`skills.description_truncated`, `skills.mount_unknown_skill`,
`skills.mount_muted`, `skills.visibility_unsupported`,
`skills.mount_unmanaged`. The vault and the project usually share one
repository; a lock records one project root per target.

## Roles

A role is `<vault>/roles/<name>/ROLE.md`: front matter plus the role prompt
as the body. The link goes from the role to its skills, as in every harness;
`SKILL.md` may only hint at roles in `metadata.roles`.

```markdown
---
name: reviewer
description: Reviews changes for correctness, security and regressions.
mode: subagent              # primary | subagent
model: sonnet               # passed to the harness as is
skills: ["coding/review/*"] # allow masks over vault paths or skill names; absent = all
deny: ["coding/review/adr"] # deny wins
tools: [Read, Grep, Glob]   # passed to the harness as is (not to OpenCode V2)
targets: [claude, opencode] # default: every target of the run
---
Review the current changes. List findings by severity with file and line.
```

`tree --role`, `router --role` and `read --role` filter for the dispatcher (a
soft filter). The harness enforces access through the agent files `project`
writes next to the mounts:

| Target | Agent file | Skills of the role |
|---|---|---|
| Claude Code | `.claude/agents/<name>.md` | `skills:` preloads mounted role skills when there are at most 8; otherwise the body points to `tree --role` / `read --role` |
| OpenCode | `.opencode/agents/<name>.md` | `permissions:` — `skill * deny`, then `allow` for each role skill |
| Kilo | `.kilo/agent/<name>.md` | `permission.skill` — `"*": deny`, then `allow` for each role skill |

When some role skills stay behind the dispatcher, the agent body tells the
agent how to reach them (`tree_command`, `role_read_command` in the
profile), and the dispatcher skill named by `dispatcher` is allowed too.
Agent files are tracked in the lock like mounts: a hand edit is kept
(`local_edit`), a foreign file is left alone (`unmanaged`), a removed role
loses its file. `validate` reports broken roles (`roles.*` errors) and masks
that match nothing or unknown targets (warnings).

A starter set to copy and adapt (prompts are yours; the package ships none):

| Role | Mode | Typical `skills` |
|---|---|---|
| orchestrator | primary | routing and planning skills, the dispatcher |
| planner | subagent | `process/*plan*`, brainstorming |
| coder | subagent | `coding/*` without review |
| debugger | subagent | systematic debugging, test-driven development |
| reviewer | subagent | `coding/review/*` |
| kb-curator | subagent | knowledge-base skills (`kb/*`) |
| session-analyst | subagent | session mining and diagnostics skills |

## Rules

A rule is `rules/<name>/RULE.md`: `name`, `description`, `activation`
(`always` — default, `globs`, `description`, `manual`), `globs` (required for
`globs`), `roles` (a role-only rule) and `priority` (`must` — default, or
`should`); the body is the rule text. A role may also list rule names in
`ROLE.md` (`rules: [...]`).

`project` projects them natively:

| | Claude Code | OpenCode, Kilo |
|---|---|---|
| `always` | `.claude/rules/<name>.md` | `AGENTS.md` block |
| `globs` | `.claude/rules/<name>.md` with `paths:` | `AGENTS.md` block with «Applies to files matching …» (no masks there) |
| `description`, `manual` | listed in `.claude/rules/_catalog.md` | listed in the `AGENTS.md` block |
| role rules | agent file of the role, section «Rules» | agent file of the role, section «Rules» |

A listed rule says how to read it (`rule_read_command` of the profile,
default `skill-manager rule read --vault {vault} --name {name}`). The
`AGENTS.md` block sits between `<!-- skill-manager:rules -->` and
`<!-- /skill-manager:rules -->`; the rest of the file is never touched, a
block edited by hand is kept (`rules.block_edited`), and OpenCode and Kilo in
one run must agree on it (`rules.shared_block`). `disable rule NAME
[--role R] [--target T]` takes a rule out of `rule list` and of the
projection. `validate` checks rules: `rules.bad_name`,
`rules.missing_description`, `rules.bad_activation`, `rules.bad_priority`,
`rules.bad_list`, `rules.missing_globs`, `rules.missing_front_matter`, and
the warnings `rules.unknown_role` and `roles.unknown_rule`.

## State, versions and variants

State is kept apart from content. `disable` and `enable` edit the profile
list `disabled` (`{"kind", "name", "role"?, "target"?}`): a plain entry hides
the item everywhere, `--role` / `--target` narrow it. `tree` and `router` skip
disabled skills (`--all` shows them; `--role R` also applies entries for R);
`project` does not mount a disabled skill, leaves it out of role agents and
generates no agent for a disabled role; a disabled rule leaves `rule list` and the projection. The `!` mute stays the folder-level
switch: `profile` lists muted skills as disabled with `source: mute`, and
`enable` refuses them (`skills.muted`) — rename the folder instead. A path
may omit the mark on any segment: `coding/legacy` finds `coding/!legacy`
(an exact path wins).

Versions: `metadata.version` of a skill (a string, by the Agent Skills
specification) and the commit of the source checkout, which `install` records
as `source.rev` in the lock (read from `.git`, no `git` process). `check`
reports both.

Variants live in `<vault>/.skill-manager/variants/<skill>@<label>/`, outside
the scan: `variant add` copies the skill (or `--from DIR`), `variant activate
X@L` records the label in the profile (`X@main` returns to the vault folder),
and `project` mounts the active folder — a `shim` points `read` at the
variant path, which `read --path` accepts.

## Evaluations

skill-manager keeps and checks test sets; external runners execute them.
Files of a skill (in the lock, never mounted into harnesses):

- `evals/evals.json` — quality tests in the Agent Skills / skill-creator
  format: `skill_name` (the skill name), `evals[]` with integer `id`,
  `prompt`, `expected_output`, optional `files` (inside the skill folder) and
  `expectations` (skill-creator) or `assertions` (agentskills.io).
- `evals/triggers.json` — trigger phrases: `should`, `should_not` and
  `near_miss` (`{"query", "skill"}` — a phrase that belongs to a neighbouring
  skill); the skill-creator list `[{"query", "should_trigger"}]` is accepted
  too.

`validate` reports broken sets with the file and the field
(`location.field`, e.g. `evals[1].prompt`): `skills.evals_invalid`,
`skills.evals_duplicate`, `skills.evals_file_missing`,
`skills.evals_skill_name`; an unknown neighbour is the warning
`skills.evals_neighbour`.

`eval export` (preview first) writes a runner workspace with every variant
(`main` is the vault folder):

| Format | Workspace |
|---|---|
| `agentskills` | `variants/<label>/<skill>/`, `evals/` and `evals/eval_queries.json` for skill-creator / agentskills.io scripts. |
| `skillgrade` | `variants/<label>/eval.yaml` (one task per test, `llm_rubric` grader); trigger phrases only as `eval_queries.json` (`skills.evals_format_gap`). |
| `promptfoo` | `promptfooconfig.yaml` with one `anthropic:claude-agent-sdk` provider per variant (`working_dir: ./variants/<label>`) and one test per trigger phrase: `skill-used` for `should`, `not-skill-used` for `should_not` and `near_miss`; quality tests get `skill-used` plus `llm-rubric`. |

`eval import` reads a skill-creator `benchmark.json`
(`run_summary.with_skill.pass_rate.mean`, the `without_skill` baseline gives
`delta`), a promptfoo results file (pass rate per provider label
`<skill>@<label>`) or skillgrade reports (mean `pass_rate`), stores the
record in `.skill-manager/evals/<skill>/<date>-<format>-<hash>.json` on
`--apply` and recommends by the profile thresholds `"evals": {"keep": 0.7,
"rework": 0.5}`: `keep`, `rework` or `remove` per variant, and
`variant activate X@L` when the best variant is not the active one. Nothing
is activated automatically. Trigger tests make sense for `copy` and `shim`
mounts: a skill served through a dispatcher looks to runners like a CLI call.

## Scanners and lint

skill-manager has no security scanner of its own and calls no LLM. External
scanners that print SARIF 2.1.0 (for example Cisco `skill-scanner`) are
listed in the profile and run **only when configured** — without the list
`install` and `check` start no process:

```json
{"scanners": [{"name": "cisco", "timeout": 300,
               "cmd": ["skill-scanner", "scan", "{path}", "--format", "sarif"]}]}
```

`{path}` is the skill folder to scan; `{output}` is a temporary file for
scanners that write the report instead of printing it. `install` scans the
source folder of every skill in the plan and adds `findings` (scanner,
version, severity, rule, file relative to the skill, message) and `scans`
(per-skill summary: `verdict` `clean|findings|failed`, `max_severity`,
count) to the preview. Severity comes from `properties.severity`, then
`properties.security-severity` (CVSS score), then the SARIF `level`
(`error` → high, `warning` → medium, `note` → low); the scale is
`info < low < medium < high < critical`.

A finding is a signal, not a gate: `--apply` installs and records the
summaries in `LockEntry.scans`. `--fail-on LEVEL` with `--apply` refuses
when any finding reaches `LEVEL` (`skills.scan_blocked`, exit 5, nothing
written). A scanner that cannot start, times out or prints no SARIF is the
warning `skills.scan_failed` and the verdict `failed`; it never blocks.
`check` scans the incoming source of every skill with `update_available`.

`validate --lint` adds deterministic quality warnings (never errors):
`skills.lint_when` (the description does not say when to use the skill —
«Use when …» / «Используй, когда …»), `skills.lint_description_short`
(under 80 characters), `skills.lint_body_long` (over 500 lines) and
`skills.lint_no_example` (no «Example» heading and no code block). Muted
skills are skipped.

`validate --format agnix` prints the same diagnostics in the JSON report
shape of [agnix](https://github.com/agent-sh/agnix) (`version`,
`files_checked`, `diagnostics[{level, rule, file, line, column, message,
suggestion, category, applies_to_tool}]`, `summary`), so the two reports can
be merged; `--format json` keeps the skill-manager envelope.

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
               command="skill-manager", lint=False) -> list[Diagnostic]
to_agnix(diagnostics, *, version, files_checked) -> dict;  lint_skills(vault_root, skills) -> list[Diagnostic]
parse_sarif(data, scanner, folder) -> ScanResult;  run_scanners(scanners, folders) -> dict[str, list[ScanResult]]
load_profile(vault_root) -> Profile;  parse_profile(data) -> Profile
plan_project(vault_root, project_root, targets, *, profile=None, parse_front_matter=None,
             ignore=None) -> ProjectPlan
apply_project(plan) -> None
get_target(name) -> Target;  target_names() -> tuple[str, ...]
read_mounts(vault_root) -> dict;  write_mounts(vault_root, mounts) -> None
scan_roles(vault_root, *, parse_front_matter=None) -> tuple[list[Role], list[Diagnostic]]
find_role(roles, diagnostics, name) -> Role;  role_allows(role, skill) -> bool
filter_for_role(skills, role) -> list[SkillInfo];  ensure_allowed(role, skill) -> None
role_checks(roles, skills, known_targets) -> list[Diagnostic]
plan_profile_change(vault_root, mutate) -> ProfileChange;  apply_profile_change(change) -> None
list_variants(vault_root) -> dict[str, list[str]];  variant_info(vault_root, skill, label) -> SkillInfo
plan_variant_add(vault_root, skill, label, source=None) -> VariantPlan;  apply_variant_add(plan) -> None
git_rev(path) -> str | None
scan_rules(vault_root) -> tuple[list[Rule], list[Diagnostic]];  rules_for_role(rules, role, conditional=False)
load_evals(vault_root, skill, known_skills=()) -> tuple[EvalSet, list[Diagnostic]]
plan_export(vault_root, skill, fmt=, out=, labels=("main",)) -> ExportPlan;  apply_export(plan) -> None
plan_import(vault_root, skill_name, report, profile=, variant=None) -> ImportPlan;  apply_import(plan) -> None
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
derived index, validation and projection into harnesses. Knowledge-base work (documents, search, rules,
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
