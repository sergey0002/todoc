# Changelog

All notable changes of `skill-manager` are recorded here. Versions follow
[Semantic Versioning](https://semver.org/); release tags are
`skill-manager-vX.Y.Z` while the package lives inside its host repository.

## [Unreleased] — 0.1.0.dev0

### Added

- Scanners and lint (phase D): external SARIF scanners from the profile
  (`scanners: [{name, cmd, timeout}]`, `{path}` / `{output}` placeholders)
  run in `install` and `check` only when configured; the preview shows
  `findings` and `scans`, `LockEntry.scans` keeps the summaries,
  `install --apply --fail-on LEVEL` refuses with `skills.scan_blocked`
  (exit 5), a broken scanner is the warning `skills.scan_failed`.
  `validate --lint` adds `skills.lint_when`, `skills.lint_description_short`,
  `skills.lint_body_long` and `skills.lint_no_example` warnings;
  `validate --format agnix` prints the agnix JSON report shape.
- A skill path may omit the `!` mute mark on any segment, not only the
  first: `read --path coding/legacy` and `enable skill coding/legacy` find
  `coding/!legacy`; an exact path still wins.
- Rules (phase D): `rules/<name>/RULE.md` with `activation`
  (`always|globs|description|manual`), `globs`, `roles`, `priority`;
  `rule list [--role R]` (the `always` rules plus the rules of the role) and
  `rule read`; `project` writes `.claude/rules/<name>.md` (`paths:` for
  masks, `_catalog.md` for rules on request), the `AGENTS.md` marker block
  for OpenCode and Kilo (scope note instead of masks) and a «Rules» section
  in role agent files; `validate` checks rules (`rules.*`); `disable rule`
  needs an existing rule.
- Evaluations (phase D): `evals/evals.json` (skill-creator `expectations`
  or agentskills `assertions`) and `evals/triggers.json` checks in
  `validate` with the field in `location.field` (`skills.evals_*`);
  `eval show`, `eval export --format agentskills|skillgrade|promptfoo`
  (promptfoo: one test per trigger phrase with `skill-used` /
  `not-skill-used`), `eval import` of skill-creator `benchmark.json`,
  promptfoo results and skillgrade reports into `.skill-manager/evals/` with
  a threshold recommendation (profile `evals.keep` / `evals.rework`).
- State, versions and variants (phase D): `enable|disable skill|rule|role`
  with `--role` / `--target` scopes in the profile list `disabled` (skill
  files untouched; `tree`, `router` and `project` honour it; mutes show as
  `source: mute`, `skills.muted` on enable), `profile`, `metadata.version` and
  `source.rev` (commit read from `.git`) in `check`, variants in
  `.skill-manager/variants/<skill>@<label>/` with `variant add|list|activate`
  and mounting of the active variant; `read` accepts variant paths. Codes
  `skills.muted`, `skills.variant_label`, `skills.variant_not_found`.
- Roles (phase D): `<vault>/roles/<name>/ROLE.md` with allow/deny masks,
  `role list|show`, `tree|router|read --role` (`roles.skill_not_allowed`,
  exit 4), role checks in `validate` (`roles.*`), and agent files from
  `project`: `.claude/agents` (`skills:` preload for small sets),
  `.opencode/agents` (V2 `permissions`), `.kilo/agent` (`permission.skill`).
  Profile keys `dispatcher`, `tree_command`, `role_read_command`,
  `targets.<t>.agents_dir`.
- Projection into harnesses (phase D): `project --target claude|opencode|kilo`
  mounts skills by `.skill-manager/profile.json` as `copy`, `shim` or
  `dispatch`, projects four visibility states into `skillOverrides`
  (Claude Code), `permission.skill` and `disable-model-invocation`
  (OpenCode, Kilo), reports the listing budget and records written files and
  owned config entries in the lock section `mounts`. Local edits are kept
  (`local_edit`), foreign folders are left alone (`unmanaged`). New modules:
  `profile`, `project`, `jsonc`, `targets/` (one module per harness); new
  codes `skills.profile_invalid`, `skills.unknown_target` and the warnings
  listed in the README.

- Package skeleton: `SkillError` with stable codes and exit codes by kind,
  data model `SkillInfo` / `SectionMeta`, ports `FrontMatterParser` and
  `IgnorePredicate`.
- Vault scanner `scan_vault` and duplicate check `check_duplicates`, word for
  word compatible with the host scanner when run with `parse_yaml_lite`.
  Strict mode (`strict=True`) adds `skills.long_compatibility`,
  `skills.bad_metadata`, `skills.bad_allowed_tools`, `skills.long_body` and
  `skills.missing_reference` (the last two are warnings).
- Front matter parsers: `parse_yaml_lite` (host semantics) and the default
  `parse_front_matter` with block scalars, lists and one-level maps.
- The scanner always skips `.skill-manager/` service directories.
- Tree and router: `match_skills` (slice: `within`, mute, `query` over names,
  descriptions, paths and section title, description, aliases and tags),
  `filter_skills` (slice limited by depth), `vault_counts`, `skills_fold` /
  `fold_sections` (cascading counts, folded sections on the depth boundary),
  `router` (direct children of a node, descriptions only) and
  `render_tree_text`, which matches the host text tree byte for byte.
- `load_section_meta`: lenient reader of section `.config.json` files.
- Verified bounded read: `resolve_skill` (scanner findings become the error,
  `skills.not_found` otherwise), `read_skill` (hash first, bytes must still
  match, `name`/`description` must not drift → `read.changed`; line range
  `N`/`N-M`/`N-`, character budget, `truncated`), `parse_line_range`.
- `file_hash`, `canonical_hash` (the host plan-hash formula), `read_verified`
  (LF-normalized text) and `atomic_write` (optionally exclusive).
- Install with preview: `plan_install` / `apply_install` copy only folders
  with `SKILL.md`, never overwrite (`skills.path_exists`), refuse symlinks and
  special files, adopt skills already in the vault (`adopt=True`) and report
  findings of the installed skills only — compatible with the host
  `skills import`; all reported paths are relative to the vault.
- Lock file `<vault>/.skill-manager/lock.json` (`LockEntry`, `read_lock`,
  `write_lock`, `skills.lock_invalid`) with the source and per-file hashes.
- Three-way update (`update=True`, `prune=True`): local edits are kept,
  upstream changes are applied file by file, conflicts stop the apply
  (`skills.update_conflict`), every write re-checks the planned hash
  (`write.hash_mismatch`). `check_updates` reports `update_available`,
  `local_edit`, `conflict`, `up_to_date` or `source_missing` per lock entry.
- Dispatcher installer: `plan_attach` / `apply_attach` copy the package a
  consumer hands over into `<platform skills dir>/<name>`, apply
  substitutions (such as `{ROOT}`) to `SKILL.md` files only, refuse symlinks,
  never overwrite without `force` (`attach.exists`) and re-check every target
  hash on apply (`write.hash_mismatch`) — compatible with `todoc skills attach`.
- Placement: `suggest_sections` ranks sections for a new skill by token
  overlap with aliases and tags, title, description and sibling skill names,
  reports ties as `ambiguous` and an existing name as `duplicate_of`; it never
  picks a section on its own.
- Derived index: `render_index` renders a Markdown table of contents or an
  AGENTS.md block (top-level sections, `tree` / `read` hints, skills listed
  only up to 30); `splice_block` replaces the marked block or appends it
  (`skills.index_markers` for broken markers).
- `validate_vault`: scanner findings, duplicate names and a stale derived
  index (`skills.index_stale`; a file with the AGENTS.md markers is compared by
  its block); `to_sarif` exports diagnostics as SARIF 2.1.0.
- Standalone CLI `skill-manager` with commands `tree`, `router`, `read`,
  `install`, `check`, `attach`, `place`, `index` and `validate`: one JSON
  document per call (`ok`, `command`, `result`, `diagnostics` or `error`),
  exit codes by error kind, preview first with `--apply --if-hash` for writes,
  `validate --format sarif`.
- Local gates and `tools/check_isolated.py`, which installs a copy of the
  package into a fresh virtual environment outside the repository.
