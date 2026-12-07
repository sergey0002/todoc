---
id: doc:projects/todoc/code/application/context.md
title: "Модуль todoc.application.context"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-context.json#/facts@sha256:60569ab9e02705909144c010bba8daab6ce9d07a9cd506756568d06dc2c7a963"]
---

# Модуль `todoc.application.context`

## Ответственность

`todoc context`: контекст задачи (изменение, дельты, затронутые файлы, их история) одним вызовом в пределах бюджета.

Файл `src/todoc/application/context.py` (строк кода: 146), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `build_context` — Собирает контекст задачи.

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.__init__`](../../code/application/init.md), [`todoc.application.storage`](../../code/application/storage.md).

## Инварианты

- Ответ укладывается в бюджет; при обрезке выставлен флаг `truncated`.
- Только чтение.

## Подводные камни

- Неизвестный id изменения — `change.not_found`.
- У команды нет `--path`: контекст строится вокруг изменения, не файла.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`change.not_found`](../../records/diagnostics/change-not-found.json).

## Связи

- Запись: [`code_module:todoc-application-context`](../../records/code_modules/application-context.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-state-context`](../../records/capabilities/todoc-state-context.json), спека — [state-context](../../specs/state-context/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_context.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
