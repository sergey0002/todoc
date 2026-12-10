---
id: doc:projects/todoc/specs/records-ops/spec.md
title: "Спека: чтение, статус, правка и агрегирование записей"
doc_type: spec_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
status: active
status_basis: "владелец: «да делай» — ревью 9 черновиков (PR #222)"
audience: [agent, developer]
diataxis: reference
tags: ["specs", "spec-doc", "capability", "records-ops"]
---

# Спека: чтение, статус, правка и агрегирование записей

**Capability:** `capability:todoc-records-ops` · **Изменение:** — (спека текущего поведения)
**Источники:** [справочник CLI](../../state/03-cli-reference.md), [спека records-relations](../records-relations/spec.md), [модуль `query`](../../code/application/query.md).

## Пользовательские истории

- **P1.** Как агент, я читаю запись целиком и меняю её статус, не трогая остальные поля.
- **P2.** Как агент, я правлю запись структурированно и получаю отказ, если результат нарушит схему.
- **P2.** Как аналитик, я считаю сумму метрики по группам с единицами и источниками.

## Требования

### Requirement: req-001 — чтение записи

`records read --id ID [--view V]` SHALL возвращать запись целиком (`data`), её путь и ссылки на источники; неизвестный вид представления — ошибка синтаксиса, противоречивые `--view` и `--record-view` — `view.conflict`, неизвестная запись — exit 3; заглушённая запись помечается, а не скрывается.

- **Проверка:** `test_records_list_query_aggregate_read`, `test_records_read_missing`, `test_records_read_view` и ещё 3 (`tests/cli/test_cli.py`, `tests/cli/test_cli_extra.py`, `tests/cli/test_cli_final.py`, `tests/cli/test_disabled_selection.py`, `tests/cli/test_unified_failures.py`).

### Requirement: req-002 — смена только статуса

`records status --id ID` SHALL читать поле `status`, а с `--set S` (предпросмотр, затем `--apply --if-hash`) менять только его — остальные поля сохраняются по значению, ответ несёт `new_hash`; значение вне перечисления схемы типа — `records.status_not_allowed`, у типа без схемы допустимо любое значение; значение с пробелами по краям — `usage.error`; нет записи — `records.not_found`.

- **Проверка:** `test_records_status_get_and_set_only_status_changes`, `test_records_status_set_outside_enum`, `test_records_status_not_found` и ещё 2 (`tests/cli/test_cli_status.py`).

### Requirement: req-003 — структурная правка

`records edit --id ID --patch-file F` SHALL применять структурированную правку по схеме предпросмотр → `--apply --if-hash`: результат проверяется схемой типа (`document.schema_violation`), нет записи — `records.not_found`; запись с семантическим владельцем (`work_queue`) правится только своими командами.

- **Проверка:** `test_records_edit_requires_an_existing_record_and_honors_its_schema`, `test_records_metadata_filters_and_review_first_edit`, `test_generic_record_routes_cannot_bypass_transition` (`tests/cli/test_unified_failures.py`, `tests/cli/test_unified_docs.py`, `tests/cli/test_cli_queues.py`).

### Requirement: req-004 — агрегирование метрики

`records aggregate --metric M --entity-type T [--group-by F]` SHALL суммировать числовое поле, объявленное метрикой типа, по группам с единицами (`units`, `group_units`), формулой (`sum(M)`), инструкцией метрики (`prompt`), источниками (`incoming_ids`) и полнотой; необъявленная, нечисловая или бесконечная метрика — `query.unknown_metric`, разные единицы в одной группе — `query.unit_mismatch`, переполнение суммы — `query.aggregate_overflow`.

- **Проверка:** `test_aggregate_sum`, `test_aggregate_group_by`, `test_aggregate_unknown_metric` и ещё 5 (`tests/unit/test_query.py`).

## Сценарии

#### Scenario: статус требования

- **WHEN** `records status --id requirement:todoc-changes-001`, затем `--set nonsense`
- **THEN** `status: active`; попытка — `records.status_not_allowed`, exit 3, файл не изменён.

#### Scenario: метрика без объявления

- **WHEN** `records aggregate --metric loc --entity-type code_module --group-by layer`
- **THEN** `query.unknown_metric`: `loc` — факт генератора, а не объявленная метрика типа.

## Критерии успеха

- Каждое требование req-001…req-004 — запись `requirement` с ребром `verifies` от `test_suite`; `gen_code_docs.py coverage` не показывает требований без проверки.

## Открытые вопросы

- `records read --id requirement:todoc-…` без фокус-проекта отказывает `project.out_of_scope` (exit 4), а `records status` по тому же id читает (проверено вживую); `records aggregate` `--project` не принимает. Решение владельца (2026-12-10): `--project` — во все команды; исправление — по репорту [bug-scope-flags-inconsistent](../../bugs/bug-scope-flags-inconsistent.md).
