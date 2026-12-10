---
id: doc:projects/todoc/specs/flows-authoring/spec.md
title: "Спека: агентные флоу: выбор, обход, витрина, клон"
doc_type: spec_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
status: active
status_basis: "владелец: «да делай» — ревью 9 черновиков (PR #222)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "flows-authoring"]
---

# Спека: агентные флоу: выбор, обход, витрина, клон

**Capability:** `capability:todoc-flows-authoring` · **Изменение:** — (спека текущего поведения)
**Источники:** [справочник CLI](../../state/03-cli-reference.md), [спека flows-queues](../flows-queues/spec.md), [модуль `flow_view`](../../code/application/flow-view.md).

## Пользовательские истории

- **P1.** Как агент, я выбираю флоу по назначению и типу документа, не открывая каждый.
- **P2.** Как аналитик, я прохожу дерево решений и получаю витрину флоу, которая сама сообщает об устаревании.
- **P2.** Как владелец, я делаю агентный флоу из бизнес-флоу и ставлю пакет типа в старый датасет.

## Требования

### Requirement: req-001 — выбор флоу

`flows tree [--within P] [--query Q] [--for-type T]` SHALL перечислять агентные флоу с назначением (`description`), числом узлов, типами, к которым флоу относится (`for_types`), и признаком `enabled`; заглушённые скрыты без `--include-disabled` (`--disabled-only` — только они, оба флага вместе — `usage.error`); выборка детерминированно пагинируется.

- **Проверка:** `test_tree_filters`, `test_records_list_query_and_flows_tree_modes`, `test_offered_flows_skip_muted_flows` и ещё 1 (`tests/cli/test_flows_cli.py`, `tests/cli/test_disabled_selection.py`).

### Requirement: req-002 — обход дерева решений

`docs flow walk --id F [--at NODE] [--all-paths]` SHALL без записи проходить дерево решений `flow` или `agent_flow`: по умолчанию — путь по ветвям минимального приоритета до терминала, `--at` — от узла, `--all-paths` — пути до каждого терминала; цикл разрывается; неизвестный флоу — ошибка валидации (exit 3); следующим действием предлагается `docs flow render`.

- **Проверка:** `test_walk_default_path_to_terminal`, `test_walk_all_paths_covers_every_terminal`, `test_walk_from_node` и ещё 4 (`tests/unit/test_flow_render.py`, `tests/cli/test_flows_cli.py`).

### Requirement: req-003 — витрина флоу

`docs flow render --id F [--section S]` SHALL собирать детерминированную витрину (жизненный цикл в Mermaid, шаги, таблица решений); `--write P` без `--apply` — план с `plan_hash`, с `--apply` — производный документ с `derived_from` и пометкой «не править руками»; ручной файл не перезаписывается (exit 5), путь вне DATA_ROOT отклоняется; витрина агентного флоу получает тип `agentflow_doc`, бизнес-флоу — без `doc_type`; правка витрины напрямую — `docs.derived_edited_directly`.

- **Проверка:** `test_view_sections_present_and_deterministic`, `test_cli_render_envelope`, `test_cli_render_write_refuses_manual_file` и ещё 4 (`tests/unit/test_flow_render.py`, `tests/cli/test_flows_cli.py`).

### Requirement: req-004 — клон и установка пакета типа

`flows clone --from F --to agent_flow:ID [--path P]` SHALL делать агентный флоу из бизнес-флоу или копию агентного по плану (предпросмотр с `target_path`, затем `--apply --if-hash`); идентификатор получает префикс фокус-проекта (`agent_flow:<проект>-<ID>`), без фокус-проекта — `project.not_selected`; цель не `agent_flow:` или `--apply` без хеша — `usage.error`, нет источника — `flows.not_found`. `flows types install` SHALL ставить пакет типа `agent_flow` по плану (уже установлен — `already_installed`, пустые `next_actions`); устаревший хеш — `flows.plan_stale`, чужой пакет на месте — `flows.bundle_conflict`.

- **Проверка:** `test_clone_preview_apply_and_refusals`, `test_types_install_preview_apply_and_refusals`, `test_fresh_init_installs_the_bundle` (`tests/cli/test_flows_cli.py`, `tests/unit/test_agent_flows.py`).

## Сценарии

#### Scenario: все пути бизнес-флоу

- **WHEN** `docs flow walk --id flow:order-placement --all-paths`
- **THEN** пути от `start` до каждого терминала; действие `docs flow render --id flow:order-placement`.

#### Scenario: клон в проект

- **WHEN** `flows clone --project todoc --from agent_flow:doc-intake-one --to agent_flow:probe-copy`
- **THEN** план с `target_path: projects/todoc/records/agent_flows/todoc-probe-copy.json` и id `agent_flow:todoc-probe-copy`; без `--project` и фокуса — `project.not_selected`.

## Критерии успеха

- Каждое требование req-001…req-004 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- `docs flow render|walk` и `flows types install` не принимают `--project`, а `flows clone` без фокус-проекта отказывает (проверено вживую); префикс проекта в id клона не виден из `--to`. Решение владельца (2026-12-10): `--project` — во все команды; исправление — по репорту [bug-scope-flags-inconsistent](../../bugs/bug-scope-flags-inconsistent.md).
