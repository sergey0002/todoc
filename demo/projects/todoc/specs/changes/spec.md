---
id: doc:projects/todoc/specs/changes/spec.md
title: "Спека: изменения и дельты"
doc_type: spec_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
status: active
status_basis: "владелец: «1 да» — ревью 3 черновиков (PR #221)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "changes"]
---

# Спека: изменения и дельты

**Capability:** `capability:todoc-changes` · **Изменение:** — (спека текущего поведения)
**Источники:** [справочник CLI](../../state/03-cli-reference.md), [записи и отношения](../../state/08-records-and-relations.md), [модуль `changes`](../../code/application/changes.md).

## Пользовательские истории

- **P1.** Как агент, я открываю изменение с базовой линией, описываю правки дельтами и применяю их все сразу или ни одной.
- **P1.** Как агент, я до применения узнаю, применимы ли дельты к живому состоянию, а после — закрыты ли задачи и совпадает ли результат с дельтами.
- **P2.** Как владелец, я откатываю применённое изменение и убираю закрытое в архив с меткой в журнале.

## Требования

### Requirement: req-001 — открытие изменения

`change open --title T [--artifact P …] [--blocked-by ID …]` SHALL без `--apply` показывать план с `plan_hash` и ничего не писать, а с `--apply --if-hash` создавать запись `change` (`status: proposed`) с базовой линией артефактов, папку `deltas/`, `proposal.md` и `tasks.md` в `changes/<id>/` фокус-проекта; `id` — детерминированный слаг заголовка с транслитерацией и префиксом проекта; повтор заголовка — `change.id_invalid`.

- **Проверка:** `test_open_reports_path_and_status`, `test_open_preview_does_not_write_and_detects_changed_artifact`, `test_open_cyrillic_title_is_transliterated` и ещё 9 (`tests/cli/test_cli_changes.py`, `tests/unit/test_changes.py`, `tests/cli/test_cli_project.py`).

### Requirement: req-002 — список, показ и форма идентификатора

`change list [--status S]` SHALL фильтровать активные и архивные изменения до пагинации и привязывать курсор к полному снимку; `change show ID` — запись и разобранные дельты; неизвестное изменение — `change.not_found`, идентификатор, который не может назвать папку (`..`, `/`), отклоняется `usage.invalid_id` до обращения к файлам.

- **Проверка:** `test_list_and_filter`, `test_list_does_not_leak_baseline`, `test_show_returns_record_and_deltas` и ещё 10 (`tests/cli/test_cli_changes.py`, `tests/unit/test_changes.py`, `tests/cli/test_change_paths_posix.py`).

### Requirement: req-003 — применимость дельт к живому состоянию

`change validate ID` SHALL проверять каждую дельту (`target` в шапке, операции `ADDED|MODIFIED|REMOVED: <якорь>`) против текущих файлов: цель вне DATA_ROOT — `change.delta_target_outside_root`, нет цели — `change.delta_target_missing`, нет якоря — `change.delta_anchor_missing`, цель ушла от базовой линии — `change.base_hash_mismatch`, две дельты к одному файлу без `order` — `change.apply_order_ambiguous`, неразрешённый `blocked_by` — `change.blocked_by_unresolved`; документ после применения проверяется на структуру и схему своего типа (`change.post_apply_invalid`).

- **Проверка:** `test_validate_detects_missing_anchor`, `test_validate_detects_base_hash_mismatch`, `test_validate_detects_missing_target` и ещё 12 (`tests/unit/test_changes.py`, `tests/cli/test_cli_changes.py`).

### Requirement: req-004 — применение одной транзакцией

`change apply ID` SHALL без `--apply` возвращать план и ничего не писать; с `--apply` — записывать все цели или ни одной, писать событие журнала и переводить изменение в `applied`; `--if-hash PATH=sha256:…` отказывает `write.hash_mismatch`, если файл ушёл; повторное применение — `change.already_applied`.

- **Проверка:** `test_apply_preview_writes_nothing`, `test_apply_writes_and_records_history`, `test_apply_twice_is_refused` и ещё 9 (`tests/cli/test_cli_changes.py`, `tests/unit/test_changes.py`).

### Requirement: req-005 — детерминированная проверка результата

`change verify ID` SHALL без модели и воспроизводимо отдавать находки трёх измерений: `completeness` — незакрытые задачи `tasks.md` (error) и артефакт, не менявшийся с открытия (warning); `correctness` — после применения цель и якоря совпадают с дельтами; `coherence` — новые диагностики относительно базовой линии; `clean: true`, когда находок нет.

- **Проверка:** `test_verify_flags_unchecked_tasks`, `test_verify_flags_untouched_artifact`, `test_verify_correctness_reports_missing_anchor` и ещё 8 (`tests/unit/test_changes.py`, `tests/cli/test_cli_changes.py`).

### Requirement: req-006 — откат и архив

`change revert ID` SHALL работать только для `applied` и возвращать файлы к базовой линии открытия (без `--apply` — план), статус — `reverted`; `change archive ID [--tag T]` переводит изменение в `archived`, переносит папку в `changes/archive/<дата>-<id>/`, где `change show` её находит, и с `--tag` ставит метку на последнее событие журнала.

- **Проверка:** `test_revert_restores_original`, `test_revert_requires_applied`, `test_archive_with_tag` и ещё 6 (`tests/cli/test_cli_changes.py`, `tests/unit/test_changes.py`).

## Сценарии

#### Scenario: полный цикл

- **WHEN** `change open --apply` с артефактом, дельта `MODIFIED: ## Итог`, `change validate`, `change apply --apply`
- **THEN** `applicable: true`; после применения раздел заменён, `change verify` → `clean: true`, повторный `apply` — `change.already_applied`.

#### Scenario: файл ушёл

- **WHEN** `change apply ID --apply --if-hash P=sha256:<устаревший>`
- **THEN** отказ `write.hash_mismatch`, ни один файл не изменён.

#### Scenario: откат и архив

- **WHEN** `change revert ID --apply`, затем `change archive ID --tag T --apply --if-hash H`
- **THEN** текст цели как до применения, статус `archived`, папка в `changes/archive/`, `context --tag T` находит событие.

## Критерии успеха

- Каждое требование req-001…req-006 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- `change validate|verify|apply|show|revert` не принимают `--project`: фокус берётся из `TODOC_PROJECT` или стейта, а `change open` и `change archive` флаг принимают — единообразие флагов окна в [bug-scope-flags-inconsistent](../../bugs/bug-scope-flags-inconsistent.md).
