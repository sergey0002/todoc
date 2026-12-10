---
id: doc:projects/todoc/code/application/queue-assets.md
title: "Модуль todoc.application.queue_assets"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-queue-assets.json#/facts@sha256:2cf91bb61442179bc165c9008b47dd39928cec3baf42c9d583428d5af811a35b"]
---

# Модуль `todoc.application.queue_assets`

## Ответственность

Чтение упакованного бандла типа `work_queue` из ресурсов пакета для `init` нового датасета.

Файл `src/todoc/application/queue_assets.py` (строк кода: 18), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `queue_assets`

Модулей todoc не импортирует.

## Инварианты

- Без импортов `service`/`config`: иначе цикл инициализации config → service → очереди.
- Существующие датасеты получают тип только через транзакционный установщик, не через этот модуль.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-application-queue-assets`](../../records/code_modules/application-queue-assets.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-work-queues`](../../records/capabilities/todoc-work-queues.json), спека — [work-queues](../../specs/work-queues/spec.md).
- Используется в: [`todoc.application.queue_execution`](../../code/application/queue-execution.md), [`todoc.application.queue_model`](../../code/application/queue-model.md), [`todoc.application.queues`](../../code/application/queues.md), [`todoc.config`](../../code/root/config.md).
- Тесты: `tests/unit/test_queue_assets.py`, `tests/unit/test_queue_bindings.py`, `tests/unit/test_queue_model.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
