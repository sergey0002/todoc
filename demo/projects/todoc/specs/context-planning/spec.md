---
id: doc:projects/todoc/specs/context-planning/spec.md
title: "Спека: контекст-пакеты, привязка планов и чтение стейта"
doc_type: spec_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
status: active
status_basis: "владелец: «да делай» — ревью 9 черновиков (PR #222)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "context-planning"]
---

# Спека: контекст-пакеты, привязка планов и чтение стейта

**Capability:** `capability:todoc-context-planning` · **Изменение:** — (спека текущего поведения)
**Источники:** [справочник CLI](../../state/03-cli-reference.md), [спека state-context](../state-context/spec.md), [модуль `context_pack`](../../code/application/context-pack.md).

## Пользовательские истории

- **P1.** Как оркестратор, я собираю для субагента пакет контекста к задаче, багу, плану или проекту в пределах бюджета.
- **P2.** Как планировщик, я привязываю идеи к плану волны одним вызовом и не теряю якоря при правке идей.
- **P2.** Как агент, я читаю переменные своего стейта, не трогая датасет.

## Требования

### Requirement: req-001 — черновик контекст-пакета

`context --for SUBJECT [--purpose task|review|research|onboarding|handoff] [--recipient ROLE] [--budget N]` SHALL собирать черновик пакета `task_context` к документу, записи или проекту: разделы по типу субъекта (постановка, цель и критерий готовности, где смотреть, как проверить, принятые решения, термины), атрибуты `subject`, `purpose`, `prepared_by`/`prepared_for` (роль получателя — из задачи, по `--purpose` или `--recipient`) и путь будущего файла; хвост сверх бюджета отрезается с `truncated: true` и строкой «Не вошло в бюджет»; в датасете без типа разделы помечаются «ЗАПОЛНИ».

- **Проверка:** `test_draft_for_plan`, `test_draft_for_task`, `test_draft_for_bug` и ещё 4 (`tests/cli/test_cli_context_for.py`).

### Requirement: req-002 — запись пакета и отказы

`context --for … --write` SHALL создавать документ `task_context` как `docs new` (предпросмотр с `target_path`, затем `--apply --if-hash`, иначе `write.hash_mismatch`); неразрешимый субъект — `context.subject_unresolved`, субъект вне окна проектов — `project.out_of_scope`, недопустимые сочетания флагов — `usage.error`; в датасете без типа `task_context` запись — `types.unknown`.

- **Проверка:** `test_write_preview_apply`, `test_usage_errors`, `test_unknown_subject` и ещё 2 (`tests/cli/test_cli_context_for.py`).

### Requirement: req-003 — привязка идей к плану

`plan bind --plan P --idea I … [--section S] [--set-status S]` SHALL одним вызовом добавлять идеи в `covers` плана, якоря `derived_from` на разделы идей и менять статус идей (предпросмотр со списком `files`, затем `--apply --if-hash`); повторный вызов ничего не меняет, а сдвинувшийся якорь заменяется (`anchors_replaced`); повтор идеи или `--preview` с `--apply` — `usage.error`, нет документа — `docs.not_found`, цель — не план (`plan.bind_not_plan`), «идея» — не документ идеи (`plan.bind_not_idea`), нет раздела — `staleness.anchor_unresolved`, недопустимый статус — `docs.status_not_allowed`.

- **Проверка:** `test_plan_bind_preview_apply_and_noop`, `test_plan_bind_replaces_drifted_anchor`, `test_plan_bind_errors` и ещё 2 (`tests/unit/test_wave_cli_helpers.py`).

### Requirement: req-004 — чтение стейта

`state get KEY` SHALL возвращать значение разрешённого ключа (`null`, если не задано), неизвестный ключ — `state.unknown_key` (exit 3); `state list [--prefix P]` перечисляет заданные переменные стейта датасета; файл стейта лежит вне DATA_ROOT, чтение датасет не меняет.

- **Проверка:** `test_state_set_get_roundtrip`, `test_state_get_missing_returns_null`, `test_state_unknown_key_json_diagnostic` и ещё 2 (`tests/cli/test_cli_state.py`).

## Сценарии

#### Scenario: пакет к спеке

- **WHEN** `context --project todoc --for projects/todoc/specs/changes/spec.md --budget 1500`
- **THEN** черновик `purpose: task` для `coder` с путём `projects/todoc/contexts/spec-task.md`, `truncated: true`; действие — тот же вызов с `--write --preview`.

#### Scenario: стейт

- **WHEN** `state get flow.active`, затем `state get nope.key`
- **THEN** `value: null`; `state.unknown_key`, exit 3.

#### Scenario: привязка без идеи

- **WHEN** `plan bind --plan projects/todoc/plan/code-documentation-sdd.md --idea nope`
- **THEN** `docs.not_found`, exit 3, файлы не изменены.

## Критерии успеха

- Каждое требование req-001…req-004 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- Путь пакета строится из имени файла субъекта: все спеки называются `spec.md`, поэтому пакеты к разным спекам получают один путь `contexts/spec-task.md` (проверено вживую); `plan bind` не принимает `--project`. Решение владельца (2026-12-10): путь не менять, а отказ `docs.target_exists` снабдить подсказкой и действием с другим `--purpose` — [bug-context-for-spec-docs-share-one-path](../../bugs/bug-context-for-spec-docs-share-one-path.md). Решение владельца (2026-12-10): `--project` — во все команды; исправление — по репорту [bug-scope-flags-inconsistent](../../bugs/bug-scope-flags-inconsistent.md).
