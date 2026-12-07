---
id: doc:projects/todoc/code/adapters/formats-init.md
title: "Модуль todoc.adapters.formats.__init__"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "adapters"]
derived_from: ["projects/todoc/records/code_modules/adapters-formats-init.json#/facts@sha256:2e4f1613e266f63c386632331dbe05196f0575416923842aecd3b179e0ce9d6e"]
---

# Модуль `todoc.adapters.formats.__init__`

## Ответственность

Маркер пакета: докстрока описывает назначение подпакета, кода нет.

Файл `src/todoc/adapters/formats/__init__.py` (строк кода: 7), слой `adapters`.

## Устройство

Публичных функций и классов нет.

Импортирует модули todoc: [`todoc.adapters.formats.csvfmt`](../../code/adapters/formats-csvfmt.md), [`todoc.adapters.formats.jsonfmt`](../../code/adapters/formats-jsonfmt.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md).

## Инварианты

- Не содержит логики.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-adapters-formats-init`](../../records/code_modules/adapters-formats-init.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Тесты: `tests/unit/test_csv_json.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
