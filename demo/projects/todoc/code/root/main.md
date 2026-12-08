---
id: doc:projects/todoc/code/root/main.md
title: "Модуль todoc.__main__"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "root"]
derived_from: ["projects/todoc/records/code_modules/main.json#/facts@sha256:2b138cf3730acaaea4d667bf68e03db7021aeb8ad214f501bdee64cde78f3b6a"]
---

# Модуль `todoc.__main__`

## Ответственность

Точка входа `python -m todoc`: вызывает `cli.main`.

Файл `src/todoc/__main__.py` (строк кода: 6), слой `root`.

## Устройство

Публичных функций и классов нет.

Импортирует модули todoc: [`todoc.cli`](../../code/root/cli.md).

## Инварианты

- Никакой логики, кроме вызова CLI.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-main`](../../records/code_modules/main.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Тесты: `tests/unit/test_coverage_final.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
