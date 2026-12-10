---
id: doc:projects/todoc/code/application/query.md
title: "Модуль todoc.application.query"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-query.json#/facts@sha256:632cd8ec2e9669c16f37b615087ffd60a68dfb2f93aa4e3cd1f5f67567396c06"]
---

# Модуль `todoc.application.query`

## Ответственность

Безопасные декларативные запросы и агрегаты по записям, обход графа связей и дерево связей.

Файл `src/todoc/application/query.py` (строк кода: 276), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `query_records` — ``as_of`` срезает выборку по времени правды: остаются записи, для которых ``valid_from <= T < valid_to`` и которые ещё не закрыты ``superseded_at``.
- `aggregate_records` — Sum a numeric field, optionally grouped.
- `graph_neighbors` — Traverse incident edges by distance and keep their original direction and occurrence.
- `build_tree` — Вложенное дерево связей (план entity-catalog З3/T11).
- `slice_relation_tree` — Select traversal occurrences while retaining ancestor context for each page.

Импортирует модули todoc: [`todoc.application.filters`](../../code/application/filters.md), [`todoc.application.__init__`](../../code/application/init.md), [`todoc.application.temporal`](../../code/application/temporal.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Без eval, SQL и shell.
- `as_of` отбирает записи по времени правды; агрегат возвращает единицы и происхождение.

## Подводные камни

- Сумма разных единиц — `query.unit_mismatch`; переполнение агрегата — `query.aggregate_overflow`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`query.aggregate_overflow`](../../records/diagnostics/query-aggregate-overflow.json), [`query.no_records`](../../records/diagnostics/query-no-records.json), [`query.unit_mismatch`](../../records/diagnostics/query-unit-mismatch.json), [`query.unknown_metric`](../../records/diagnostics/query-unknown-metric.json).

## Связи

- Запись: [`code_module:todoc-application-query`](../../records/code_modules/application-query.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-records-relations`](../../records/capabilities/todoc-records-relations.json), спека — [records-relations](../../specs/records-relations/spec.md); [`capability:todoc-records-ops`](../../records/capabilities/todoc-records-ops.json), спека — [records-ops](../../specs/records-ops/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md), [`todoc.sdk.session`](../../code/sdk/session.md).
- Тесты: `tests/unit/test_coverage_extra.py`, `tests/unit/test_coverage_final.py`, `tests/unit/test_entity_catalog_coverage.py`, `tests/unit/test_query.py`, `tests/unit/test_temporal.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
