---
id: doc:projects/todoc/code/adapters/formats-csvfmt.md
title: "Модуль todoc.adapters.formats.csvfmt"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "adapters"]
derived_from: ["projects/todoc/records/code_modules/adapters-formats-csvfmt.json#/facts@sha256:3adedcb38879aa15f6b545905e2ce0616c723bcfbdbaa07116a5f6d0920a5170"]
---

# Модуль `todoc.adapters.formats.csvfmt`

## Ответственность

Разбор CSV с явным диалектом: проверка заголовка и ширины строк, координаты строк для диагностик.

Файл `src/todoc/adapters/formats/csvfmt.py` (строк кода: 63), слой `adapters`.

## Устройство

Публичные символы (первая строка докстроки):

- `CsvDoc` (класс)
- `parse_csv`

Модулей todoc не импортирует.

## Инварианты

- Каждая строка проверяется на ширину заголовка.

## Подводные камни

- Диалект не угадывается: нестандартный разделитель даст ошибки разбора.

## Связи

- Запись: [`code_module:todoc-adapters-formats-csvfmt`](../../records/code_modules/adapters-formats-csvfmt.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-formats`](../../records/capabilities/todoc-formats.json), спека — [formats](../../specs/formats/spec.md).
- Используется в: [`todoc.adapters.formats.__init__`](../../code/adapters/formats-init.md), [`todoc.application.documents`](../../code/application/documents.md), [`todoc.application.validator`](../../code/application/validator.md).
- Тесты: `tests/unit/test_coverage_extra.py`, `tests/unit/test_csv_json.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
