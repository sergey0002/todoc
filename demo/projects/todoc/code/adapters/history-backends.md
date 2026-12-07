---
id: doc:projects/todoc/code/adapters/history-backends.md
title: "Модуль todoc.adapters.history.backends"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "adapters"]
derived_from: ["projects/todoc/records/code_modules/adapters-history-backends.json#/facts@sha256:de1cc05b1c07f9bed43c4ff593c6009da4d10f81eb398f0b8fc77a529a56459c"]
---

# Модуль `todoc.adapters.history.backends`

## Ответственность

Реализации порта истории: `embedded` (свои снимки) и `git` (прошлое из репозитория, свои снимки только для пробелов).

Файл `src/todoc/adapters/history/backends.py` (строк кода: 121), слой `adapters`.

## Устройство

Публичные символы (первая строка докстроки):

- `EmbeddedBackend` (класс) — Снимки всегда пишутся в ``.todoc/history/objects/``.
- `GitBackend` (класс) — Содержимое «до» берётся из репозитория; свои снимки — только для пробелов.
- `detect_backend` — ``git`` внутри репозитория, иначе ``embedded``.
- `resolve_backend` — Возвращает ``(backend, degradation_reason)``.

Импортирует модули todoc: [`todoc.adapters.history.__init__`](../../code/adapters/history-init.md), [`todoc.adapters.history.objects`](../../code/adapters/history-objects.md), [`todoc.ports.history`](../../code/ports/history.md).

## Инварианты

- Бэкенд определяется один раз при `init` и пишется в `dataset.json`.
- Исчезновение git не ломает запись: деградация в `embedded` с причиной.

## Подводные камни

- Перенос датасета в другой репозиторий не меняет записанный бэкенд автоматически.

## Связи

- Запись: [`code_module:todoc-adapters-history-backends`](../../records/code_modules/adapters-history-backends.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-history`](../../records/capabilities/todoc-history.json), спека — [history](../../specs/history/spec.md).
- Используется в: [`todoc.composition`](../../code/root/composition.md).
- Тесты: `tests/unit/test_history.py`, `tests/unit/test_sync_foundations.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
