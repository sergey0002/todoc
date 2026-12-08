---
id: doc:projects/todoc/code/application/filters.md
title: "Модуль todoc.application.filters"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-filters.json#/facts@sha256:3c2eff985a6e5de6db3be32f983635a8ac2f2dac649929420d41c77d5ac2faea"]
---

# Модуль `todoc.application.filters`

## Ответственность

Декларативные фильтры коллекций документов и записей: условия `поле/оператор/значение`, скоуп архива, фильтр `dir_type`, разбор значений через `|`.

Файл `src/todoc/application/filters.py` (строк кода: 473), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `parse_pipe_filter` — Split ``|``-separated CLI filter values, validating non-empty items and optional ``allowed`` set.
- `resolve_archive_scope` — Resolve effective archive visibility scope and reject conflicting ``--scope`` combinations.
- `matches_scope` — Return True when ``is_archived`` matches ``scope`` (``active`` | ``archive`` | ``all``).
- `matches_dir_types` — Match effective ``dir_type`` (plus ``archive`` ancestor flag) against ``--dir-type`` filter.
- `split_values`
- `field_value`
- `matches_conditions`
- `Condition` (класс) — A leaf node: one (field, operator, operand) match.
- `And` (класс) — Logical conjunction of sub-expressions.
- `Or` (класс) — Logical disjunction of sub-expressions.
- `Not` (класс) — Logical negation of a sub-expression.
- `schema_field`
- `compile_conditions` — Resolve operands once before matching, then canonicalize for the cursor.
- `filter_file_expression` — Return the parsed operator expression from a filter file, or None.
- `compile_expression` — Compile an operator-tree (AND/OR/NOT) into a normalized AST.
- `matches_expression` — Evaluate a compiled operator-tree (AND/OR/NOT) against one row.
- `tag_matches`

Импортирует модули todoc: [`todoc.adapters.formats.jsonfmt`](../../code/adapters/formats-jsonfmt.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Никакого eval: только заранее объявленные операторы.
- Скоуп архива `active | archive | all` проверяется на конфликт с другими флагами.

## Подводные камни

- Пустой фильтр — `usage.empty_filter`; конфликт `--scope` с другими флагами — `usage.scope_conflict`.
- Неизвестное значение перечисления — `usage.unknown_value`, а не пустой результат.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`filter.invalid`](../../records/diagnostics/filter-invalid.json), [`usage.empty_filter`](../../records/diagnostics/usage-empty-filter.json), [`usage.scope_conflict`](../../records/diagnostics/usage-scope-conflict.json), [`usage.unknown_value`](../../records/diagnostics/usage-unknown-value.json).

## Связи

- Запись: [`code_module:todoc-application-filters`](../../records/code_modules/application-filters.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-search-read`](../../records/capabilities/todoc-search-read.json), спека — [search-read](../../specs/search-read/spec.md).
- Используется в: [`todoc.application.documents`](../../code/application/documents.md), [`todoc.application.query`](../../code/application/query.md), [`todoc.application.search`](../../code/application/search.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/cli/test_archive_and_dir_type_docs.py`, `tests/unit/test_metadata_predicates.py`, `tests/unit/test_operator_tree.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
