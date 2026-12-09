---
id: doc:skill-manager-ref-cli
title: "Справочник CLI skill-manager"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-09
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник CLI skill-manager

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Команд: 23.

## `skill-manager attach`

Install a dispatcher skill into a platform skills directory.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--package` | path | да | — | Folder of the dispatcher skill to install. |
| `--to` | path | да | — | Platform skills directory (.claude/skills, .agents/skills, ...). |
| `--name` | text | да | — | Folder name of the installed skill. |
| `--set` | text … |  | — | Substitution in SKILL.md files: KEY=VALUE (repeatable). |
| `--force` | boolean |  | — | Update an existing installation. |
| `--apply` | boolean |  | — | Write; without it only the plan is shown. |
| `--if-hash` | text |  | — | Apply only if the plan still has this hash. |

Запись: `cli_command:skill-manager-attach`.

## `skill-manager check`

Dry-run an update of installed skills against the lock file.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--skill` | text |  | — | Only this skill. |

Запись: `cli_command:skill-manager-check`.

## `skill-manager disable`

Disable a skill, rule or role in the profile without touching its files (preview first).

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `kind` | choice: skill\|rule\|role | да | — | — |
| `name` | text | да | — | — |
| `--role` | text |  | — | Only for this role. |
| `--target` | choice: claude\|kilo\|opencode |  | — | Only for this target. |
| `--apply` | boolean |  | — | Write; without it only the plan is shown. |
| `--if-hash` | text |  | — | Apply only if the plan still has this hash. |

Запись: `cli_command:skill-manager-disable`.

## `skill-manager enable`

Enable a skill, rule or role in the profile (preview first).

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `kind` | choice: skill\|rule\|role | да | — | — |
| `name` | text | да | — | — |
| `--role` | text |  | — | Only for this role. |
| `--target` | choice: claude\|kilo\|opencode |  | — | Only for this target. |
| `--apply` | boolean |  | — | Write; without it only the plan is shown. |
| `--if-hash` | text |  | — | Apply only if the plan still has this hash. |

Запись: `cli_command:skill-manager-enable`.

## `skill-manager eval export`

Write a runner workspace with the variants and the tests of a skill.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--skill` | text | да | — | — |
| `--format` | choice: agentskills\|skillgrade\|promptfoo | да | — | — |
| `--variants` | text |  | main | Comma-separated labels; main is the vault folder. |
| `--out` | directory | да | — | New or empty folder for the workspace. |
| `--apply` | boolean |  | — | Write; without it only the plan is shown. |
| `--if-hash` | text |  | — | Apply only if the plan still has this hash. |

Запись: `cli_command:skill-manager-eval-export`.

## `skill-manager eval import`

Read a runner report, store it and recommend what to do with each variant.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--skill` | text | да | — | — |
| `--report` | file | да | — | skill-creator benchmark.json, promptfoo results JSON or skillgrade report(s). |
| `--variant` | text |  | — | Label of a single-configuration report (default: the active one). |
| `--apply` | boolean |  | — | Write; without it only the plan is shown. |
| `--if-hash` | text |  | — | Apply only if the plan still has this hash. |

Запись: `cli_command:skill-manager-eval-import`.

## `skill-manager eval show`

Test cases and trigger phrases of a skill with their diagnostics.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--skill` | text | да | — | — |

Запись: `cli_command:skill-manager-eval-show`.

## `skill-manager index`

Render a derived table of contents of the vault.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--format` | choice: markdown\|agents-md |  | markdown | — |
| `--write` | file |  | — | File to write (agents-md: the marked block is spliced in). |
| `--all` | boolean |  | — | Include muted skills. |
| `--command` | text |  | skill-manager | CLI prefix of the tree/read hints in the AGENTS.md block. |
| `--apply` | boolean |  | — | Write; without it only the plan is shown. |
| `--if-hash` | text |  | — | Apply only if the plan still has this hash. |

Запись: `cli_command:skill-manager-index`.

## `skill-manager install`

Import skills into the vault (preview first).

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--src` | path | да | — | A skill folder or a repository. |
| `--into` | text | да | — | Vault section to install into. |
| `--skill` | text |  | — | Only this skill (folder name without `!`). |
| `--adopt` | boolean |  | — | Record skills already in the vault in the lock file. |
| `--update` | boolean |  | — | Patch installed skills (three-way, local edits kept). |
| `--prune` | boolean |  | — | With --update: delete files removed upstream. |
| `--force-conflicts` | boolean |  | — | Apply the rest and leave conflicting files untouched. |
| `--fail-on` | choice: info\|low\|medium\|high\|critical |  | — | With --apply: refuse when a configured scanner reports a finding at or above this severity. |
| `--apply` | boolean |  | — | Write; without it only the plan is shown. |
| `--if-hash` | text |  | — | Apply only if the plan still has this hash. |

Запись: `cli_command:skill-manager-install`.

## `skill-manager place`

Suggest sections for a new skill.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--name` | text | да | — | — |
| `--description` | text |  | — | — |

Запись: `cli_command:skill-manager-place`.

## `skill-manager profile`

Show the effective profile: disabled items (mutes included) and active variants.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |

Запись: `cli_command:skill-manager-profile`.

## `skill-manager project`

Mount vault skills and role agents into harnesses by the profile (preview first).

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--project-root` | directory |  | — | Folder the target directories and configs are relative to. |
| `--target` | choice: claude\|kilo\|opencode … | да | — | Harness to project into (repeatable). |
| `--apply` | boolean |  | — | Write; without it only the plan is shown. |
| `--if-hash` | text |  | — | Apply only if the plan still has this hash. |

Запись: `cli_command:skill-manager-project`.

## `skill-manager read`

Read the body of one skill with a bounded budget.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--path` | text | да | — | Skill folder (or its SKILL.md) relative to the vault. |
| `--line-range` | text |  | — | N, N-M or N-. |
| `--budget` | integer range 1– |  | 4000 | — |
| `--role` | text |  | — | Only skills this role may use. |

Запись: `cli_command:skill-manager-read`.

## `skill-manager role list`

List the roles of the vault.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |

Запись: `cli_command:skill-manager-role-list`.

## `skill-manager role show`

Show one role with the skills it may use.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--name` | text | да | — | — |

Запись: `cli_command:skill-manager-role-show`.

## `skill-manager router`

List the direct children of a section: sections first, then skills.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--parent` | text |  | . | — |
| `--all` | boolean |  | — | Include muted skills. |
| `--role` | text |  | — | Only skills this role may use. |

Запись: `cli_command:skill-manager-router`.

## `skill-manager rule list`

Rules of the vault; --role R: the always rules of the project plus the rules of R.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--role` | text |  | — | Rules this role always gets. |
| `--conditional` | boolean |  | — | With --role: also the project rules loaded by globs or on request. |
| `--all` | boolean |  | — | Also the rules the profile disables. |

Запись: `cli_command:skill-manager-rule-list`.

## `skill-manager rule read`

Read one rule: its fields and text.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--name` | text | да | — | — |

Запись: `cli_command:skill-manager-rule-read`.

## `skill-manager tree`

Show the vault as a tree of sections and skills.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--within` | text |  | . | Section to slice. |
| `--query` | text |  | — | Substring of names, descriptions, paths or section metadata. |
| `--all` | boolean |  | — | Include muted skills. |
| `--max-depth` | integer range 1– |  | 6 | — |
| `--text` | boolean |  | — | Print the ASCII tree instead of JSON. |
| `--role` | text |  | — | Only skills this role may use. |

Запись: `cli_command:skill-manager-tree`.

## `skill-manager validate`

Validate the vault against the Agent Skills specification.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--index` | file |  | — | Derived index to compare with the vault. |
| `--strict` | boolean |  | — | Add specification checks beyond the host scanner. |
| `--lint` | boolean |  | — | Add deterministic quality warnings (skills.lint_*). |
| `--format` | choice: json\|sarif\|agnix |  | json | json: the skill-manager envelope; agnix: the agnix JSON report shape. |
| `--command` | text |  | skill-manager | CLI prefix expected in the AGENTS.md block hints. |

Запись: `cli_command:skill-manager-validate`.

## `skill-manager variant activate`

Make SKILL@LABEL the variant `project` mounts (LABEL main: the vault folder).

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `spec` | text | да | — | — |
| `--apply` | boolean |  | — | Write; without it only the plan is shown. |
| `--if-hash` | text |  | — | Apply only if the plan still has this hash. |

Запись: `cli_command:skill-manager-variant-activate`.

## `skill-manager variant add`

Copy a skill (or --from DIR) as a new variant.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--skill` | text | да | — | — |
| `--label` | text | да | — | — |
| `--from` | directory |  | — | Folder of the variant; default: the current vault folder of the skill. |
| `--apply` | boolean |  | — | Write; without it only the plan is shown. |
| `--if-hash` | text |  | — | Apply only if the plan still has this hash. |

Запись: `cli_command:skill-manager-variant-add`.

## `skill-manager variant list`

Variants of every skill (or one) with the active label.

| Параметр | Тип | Обяз. | По умолчанию | Описание |
|---|---|---|---|---|
| `--vault` | directory |  | — | Vault root (env SKILL_MANAGER_VAULT). |
| `--skill` | text |  | — | — |

Запись: `cli_command:skill-manager-variant-list`.
