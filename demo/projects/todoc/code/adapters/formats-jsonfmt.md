---
id: doc:projects/todoc/code/adapters/formats-jsonfmt.md
title: "Модуль todoc.adapters.formats.jsonfmt"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "adapters"]
derived_from: ["projects/todoc/records/code_modules/adapters-formats-jsonfmt.json#/facts@sha256:88d380333e9a3a0fa5d039abc3275e7d5069ed9b3d761848a333cc163f739181"]
---

# Модуль `todoc.adapters.formats.jsonfmt`

## Ответственность

Строгий разбор JSON: отказ от дублей ключей и `NaN`/`Infinity`, итеративный контроль глубины, JSON Pointer и проверка по JSON Schema 2020-12.

Файл `src/todoc/adapters/formats/jsonfmt.py` (строк кода: 286), слой `adapters`.

## Устройство

Публичные символы (первая строка докстроки):

- `DuplicateKeyError` (класс) — Повторный ключ.
- `JsonError` (класс) — Parse error that also carries a source position.
- `parse_json` — Return (value, errors).
- `resolve_pointer` — Resolve an RFC 6901 JSON Pointer.
- `validate_against_schema` — Validate instance against a JSON Schema (2020-12).

Модулей todoc не импортирует.

## Инварианты

- `parse_json` возвращает `(value, errors)`, ошибки — строки `код: сообщение`.
- Глубина считается итеративно, без рекурсии ([[adr-strict-json]]).

## Подводные камни

- `resolve_pointer` бросает `KeyError`/`IndexError` на промахе — вызывающий переводит их в `docs.pointer_not_found`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`json.syntax_error`](../../records/diagnostics/json-syntax-error.json).

## Связи

- Запись: [`code_module:todoc-adapters-formats-jsonfmt`](../../records/code_modules/adapters-formats-jsonfmt.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-formats`](../../records/capabilities/todoc-formats.json), спека — [formats](../../specs/formats/spec.md).
- Используется в: [`todoc.adapters.formats.__init__`](../../code/adapters/formats-init.md), [`todoc.adapters.history.store`](../../code/adapters/history-store.md), [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.documents`](../../code/application/documents.md), [`todoc.application.filters`](../../code/application/filters.md), [`todoc.application.folder_config`](../../code/application/folder-config.md), [`todoc.application.metadata_patch`](../../code/application/metadata-patch.md), [`todoc.application.staleness`](../../code/application/staleness.md), [`todoc.application.tags`](../../code/application/tags.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_coverage_extra.py`, `tests/unit/test_csv_json.py`, `tests/unit/test_formats_hardened.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
