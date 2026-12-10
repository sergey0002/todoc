---
id: doc:projects/todoc/code/adapters/filesystem-init.md
title: "Модуль todoc.adapters.filesystem.__init__"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "adapters"]
derived_from: ["projects/todoc/records/code_modules/adapters-filesystem-init.json#/facts@sha256:7bf99e6ceb00eb3d2d9f3a41e158cb9395749cd76573d3d92ae0fc09187e91d5"]
---

# Модуль `todoc.adapters.filesystem.__init__`

## Ответственность

Маркер пакета: докстрока описывает назначение подпакета, кода нет.

Файл `src/todoc/adapters/filesystem/__init__.py` (строк кода: 10), слой `adapters`.

## Устройство

Публичных функций и классов нет.

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md).

## Инварианты

- Не содержит логики.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-adapters-filesystem-init`](../../records/code_modules/adapters-filesystem-init.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-dataset-health`](../../records/capabilities/todoc-dataset-health.json), спека — [dataset-health](../../specs/dataset-health/spec.md).
- Тесты: `tests/unit/test_changes.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
