---
id: doc:projects/todoc/code/output/views.md
title: "Модуль todoc.output.views"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "output"]
derived_from: ["projects/todoc/records/code_modules/output-views.json#/facts@sha256:1cbce079d4c59126fa9e7fbc51ea688f144af344b6fd63ce44988b58ca1d8937"]
---

# Модуль `todoc.output.views`

## Ответственность

Общие правила проекции результатов: выбор полей и безопасный Mermaid.

Файл `src/todoc/output/views.py` (строк кода: 43), слой `output`.

## Устройство

Публичные символы (первая строка докстроки):

- `selected_fields`
- `project_fields`
- `mermaid_graph` — Render graph labels as Mermaid text without allowing input to insert syntax.

Импортирует модули todoc: [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Метки Mermaid экранируются: ввод не может вставить синтаксис.

## Подводные камни

- `--fields` и `--exclude-fields` вместе — `fields.conflict`; неизвестное поле — `fields.unknown`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`fields.conflict`](../../records/diagnostics/fields-conflict.json), [`fields.unknown`](../../records/diagnostics/fields-unknown.json).

## Связи

- Запись: [`code_module:todoc-output-views`](../../records/code_modules/output-views.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/cli/test_unified_relations.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
