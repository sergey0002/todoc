---
id: doc:projects/todoc/specs/projects/spec.md
title: "Спека: мульти-проектное пространство (projects)"
doc_type: spec_doc
lang: ru
created: 2026-12-06
updated: 2026-12-10
status: active
status_basis: "владелец: «переводи все» (ревью 14 спек, PR #219)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "projects", "capability"]
---

# Спека: мульти-проектное пространство (projects)

**Capability:** `capability:todoc-projects` · **Изменение:** — (спека текущего поведения)
**Источники:** [план мульти-проектного пространства](../../archive/plan/multi-project-workspace.md),
[контракт CLI](../../references/agent-contract.md), тесты `tests/unit/test_project_scope.py`,
`tests/cli/test_cli_project.py`, `tests/unit/test_scope_next_actions.py`,
`tests/integration/test_demo_migrate_flat.py`.

## Пользовательские истории

- **P1.** Как агент, я работаю с одним проектом большого датасета и не вижу чужих черновиков,
  но вижу общие скилы и глоссарий из `core`.
- **P1.** Как владелец, я переношу плоский датасет в проекты одной транзакцией с предпросмотром.
- **P2.** Как агент, я смотрю на все проекты сразу, не рискуя что-то в них записать.

## Требования

### Requirement: req-001 — раскладка определяется папкой `projects/`

Система SHALL считать датасет мульти-проектным (`layout: projects`), если в корне есть папка
`projects/` или `dataset.json` явно задаёт раскладку; иначе — плоским (`legacy_flat`), и флаги
окна на плоском датасете не меняют вывод.

- **Проверка:** `test_layout_detects_projects_dir`, `test_explicit_dataset_layout_wins`,
  `test_flat_dataset_output_has_no_scope_fields`.

### Requirement: req-002 — окно по умолчанию — только `core`

Система SHALL без флагов, переменных и стейта открывать только проект `core`; источник окна
выбирается в порядке «флаг CLI → `TODOC_PROJECT(S)` → стейт → умолчание».

- **Проверка:** `test_default_scope_is_core_only`, `test_env_overrides_state_and_cli_overrides_env`.

### Requirement: req-003 — фокус и `core` в окне

Система SHALL при `--project <slug>` делать проект фокусом и добавлять `core` в окно на чтение
последним (если не задан `--no-core`); списки группируются: фокус → прочие активные → `core`.

- **Проверка:** `test_core_is_always_last_and_focus_first`, `test_docs_list_orders_focus_then_others_then_core`.

### Requirement: req-004 — запись только в открытые проекты, `core` — по явному имени

Система SHALL отказывать в записи вне окна (`project.out_of_scope`), в `core` без явного
`--project core` или `--projects 'core|…'` (`project.core_readonly`) и при `--all-projects`
(`project.all_projects_readonly`).

- **Проверка:** `test_write_window_rules`, `test_project_remove_core_is_refused`.

### Requirement: req-005 — чтение вне окна отклоняется

Система SHALL отклонять чтение документа закрытого проекта и явный `--within` в закрытый проект,
а относительный `--within` разворачивать в активные проекты.

- **Проверка:** `test_read_out_of_scope_is_refused`, `test_explicit_within_closed_project_is_refused`,
  `test_relative_within_expands_to_active_projects`.

### Requirement: req-006 — записи проекта получают префикс

Система SHALL при создании записи в проекте добавлять к локальной части `record_id` префикс
`<project>-` ровно один раз (`task:0001` → `task:billing-0001`).

- **Проверка:** `test_namespace_record_id_adds_project_once`.

### Requirement: req-007 — перенос плоского датасета одной транзакцией

Система SHALL выполнять `project migrate-flat --into <slug> [--extract-core]` как предпросмотр с
`plan_hash`, а применять только с `--apply --if-hash <plan_hash>`; `project init` в плоском
датасете, который сменил бы раскладку, отказывает `project.layout_switch`.

- **Проверка:** `tests/integration/test_demo_migrate_flat.py`, проба [[bug-project-init-flat-layout-hides-corpus]] в `tools/bug_acceptance.py`.

### Requirement: req-008 — подсказки сохраняют окно

Система SHALL дописывать флаги окна вызова (`--project`, `--projects`, `--all-projects`,
`--no-core`) в каждую подсказку `next_actions` с командой `todoc …`, которая принимает эти флаги
и не задаёт своих; справочные argv (`--help`, `--fields-help`) не меняются.

- **Проверка:** `tests/unit/test_scope_next_actions.py` ([[bug-next-actions-drop-project-scope]]).

### Requirement: req-009 — проектная геометрия в производных представлениях

Система SHALL считать глубину `docs tree` целого дерева от папки проекта и относить JSON-файлы
`projects/<slug>/records/` к зеркалам записей, а не к авторским документам.

- **Проверка:** `test_docs_tree_depth_counts_from_the_project_folder` ([[bug-docs-tree-depth-counts-from-dataset-root]]),
  `test_document_origin_sees_record_mirrors_inside_projects` ([[bug-record-mirrors-in-projects-counted-as-documents]]).

## Сценарии

#### Scenario: работа агента в проекте

- **WHEN** агент вызывает `todoc docs list --root demo --project todoc`
- **THEN** в ответе `meta.scope.active_projects = ["todoc", "core"]`, группы идут в порядке
  `todoc`, `core`, а документов других проектов нет.

#### Scenario: попытка записи в core

- **WHEN** агент вызывает `todoc sync --apply --root demo --project todoc projects/core/HOME.md`
- **THEN** запись отклоняется с `project.core_readonly`; с `--project core` — проходит.

#### Scenario: повтор подсказки

- **WHEN** `docs read --project todoc --budget 120` возвращает подсказку с полными полями
- **THEN** её `argv` оканчивается на `--project todoc`, и повтор как есть завершается с exit 0.

## Критерии успеха

- Все требования req-001…req-009 имеют записи `requirement` с ребром `verifies` от
  `test_suite` (волна 3, задача 14).
- `tools/bug_acceptance.py` по [[bug-project-init-flat-layout-hides-corpus]], [[bug-record-mirrors-in-projects-counted-as-documents]], [[bug-next-actions-drop-project-scope]], [[bug-docs-tree-depth-counts-from-dataset-root]] — `fixed`.

## Открытые вопросы

- Флаги окна есть не у всех команд чтения (`status`, `tags list`, `plan portfolio`) —
  [bug-scope-flags-inconsistent](../../bugs/bug-scope-flags-inconsistent.md); требование появится после решения.
- Предпросмотр `docs move` не проверяет окно записи —
  [bug-move-preview-ignores-write-scope](../../bugs/bug-move-preview-ignores-write-scope.md).
