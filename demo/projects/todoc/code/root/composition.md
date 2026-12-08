---
id: doc:projects/todoc/code/root/composition.md
title: "Модуль todoc.composition"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "root"]
derived_from: ["projects/todoc/records/code_modules/composition.json#/facts@sha256:f0368337f4b9230d2a075b8440f61520629fafa44aaefa39246c1f05a39131f6"]
---

# Модуль `todoc.composition`

## Ответственность

Подключение хранилищ по умолчанию: индекс, кэш разбора, хранилище и бэкенд истории.

Файл `src/todoc/composition.py` (строк кода: 103), слой `root`.

## Устройство

Публичные символы (первая строка докстроки):

- `default_index`
- `default_parse_cache`
- `default_history_store`
- `open_history_backend`
- `default_history_backend`
- `open_git` — Read-only git access for ``stale --git-range`` regardless of the configured history backend.
- `ServiceBundle` (класс) — The wired-together services for one data root.
- `build_service` — Composition root: wire the services for ``root`` from ``config``.

Импортирует модули todoc: [`todoc.adapters.history.backends`](../../code/adapters/history-backends.md), [`todoc.adapters.history.store`](../../code/adapters/history-store.md), [`todoc.application.modules`](../../code/application/modules.md), [`todoc.application.registry`](../../code/application/registry.md), [`todoc.application.storage`](../../code/application/storage.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.ports.history`](../../code/ports/history.md).

## Инварианты

- Единственное место, где application получает конкретные адаптеры хранилища.

## Подводные камни

- Неверная конфигурация бэкенда — `config.invalid`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`config.invalid`](../../records/diagnostics/config-invalid.json).

## Связи

- Запись: [`code_module:todoc-composition`](../../records/code_modules/composition.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.temporal`](../../code/application/temporal.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.service`](../../code/root/service.md).
- Тесты: `tests/unit/test_modules.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
