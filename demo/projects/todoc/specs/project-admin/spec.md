---
id: doc:projects/todoc/specs/project-admin/spec.md
title: "Спека: управление проектами и окном"
doc_type: spec_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
status: active
status_basis: "владелец: «1 да» — ревью 3 черновиков (PR #221)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "project-admin"]
---

# Спека: управление проектами и окном

**Capability:** `capability:todoc-project-admin` · **Изменение:** — (спека текущего поведения)
**Источники:** [план мульти-проектного пространства](../../archive/plan/multi-project-workspace.md), [спека projects](../projects/spec.md), [модуль `project_admin`](../../code/application/project-admin.md).

## Пользовательские истории

- **P1.** Как агент, я вижу, какие проекты есть, какие из них в окне и какой в фокусе, и одной командой меняю окно.
- **P2.** Как владелец, я создаю новый проект заготовкой, не трогая остальные.

## Требования

### Requirement: req-001 — инвентарь и сводка окна

`project list` SHALL отдавать строку на каждый существующий проект с паспортом (`title`, `description`, `related_projects`), отметками `focus`/`active`/`core` и числом документов; `project show` — раскладку, фокус, активные проекты, источник окна (`scope_source`: `env`, `state`, `default`) и связанные проекты, которых окно ещё не видит; `TODOC_PROJECT` перекрывает стейт.

- **Проверка:** `test_project_show_reports_scope`, `test_project_show_on_flat_dataset`, `test_project_list_markers_and_counts` и ещё 3 (`tests/cli/test_cli_project.py`).

### Requirement: req-002 — создание проекта

`project init SLUG [--title] [--description]` SHALL быть create-only: предпросмотр перечисляет `projects/<slug>/.config.json` и `HOME.md` с `plan_hash`, `--apply` пишет их одним событием журнала и публикует индекс; занятый слаг — `project.exists`, недопустимый — `project.invalid_slug`; смена раскладки плоского датасета требует `--allow-layout-switch` (иначе `project.layout_switch`, см. [projects req-007](../projects/spec.md)).

- **Проверка:** `test_project_init_preview_then_apply`, `test_project_init_apply_without_hash`, `test_project_init_is_create_only` и ещё 5 (`tests/cli/test_cli_project.py`, `tests/cli/test_project_init_layout_switch.py`).

### Requirement: req-003 — команды окна

`project use|add|remove|focus SLUG…` SHALL без `--apply` показывать новое окно с `plan_hash` и не писать стейт, а с `--apply --if-hash` записывать `context.current_project`/`context.projects` одной атомарной записью файла стейта вне DATA_ROOT; устаревший хеш — `write.hash_mismatch`; неизвестный проект — `project.not_found`; `remove core` — `project.core_protected`; удаление фокуса переносит фокус на следующий активный проект; `use --with-related` подключает `related_projects` первого проекта.

- **Проверка:** `test_project_use_preview_does_not_write`, `test_project_use_sets_focus_and_active`, `test_project_use_stale_hash_is_refused` и ещё 5 (`tests/cli/test_cli_project.py`).

## Сценарии

#### Scenario: смена окна

- **WHEN** `project use todoc --apply --if-hash H`, затем `project add shop-demo`, `project focus shop-demo`, `project remove shop-demo` (каждая — предпросмотр и `--apply`)
- **THEN** окно `[todoc, core]` → `[todoc, shop-demo, core]` → фокус `shop-demo` → после удаления фокус снова `todoc`; повтор первой команды с тем же `H` — `write.hash_mismatch`.

#### Scenario: защита core

- **WHEN** `project remove core`
- **THEN** отказ `project.core_protected`, стейт не меняется.

## Критерии успеха

- Каждое требование req-001…req-003 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Нет.
