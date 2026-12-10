---
id: doc:projects/todoc/code/application/queue-reads.md
title: "Модуль todoc.application.queue_reads"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-queue-reads.json#/facts@sha256:1b1d9641e2c4b94265608125498f20a017957ad5abc5da3b09ee4d981675ed6b"]
---

# Модуль `todoc.application.queue_reads`

## Ответственность

Сторона чтения `todoc queues`: ограниченные бюджетом выборки очередей, шагов, событий без побочных эффектов.

Файл `src/todoc/application/queue_reads.py` (строк кода: 260), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `QueueView` (класс)
- `load_view`
- `bounded` — Newest ``budget`` items (lists are append-only, so the tail is the news).
- `queue_read`
- `list_queues` — Summary rows of every work_queue (file order) and the snapshot fingerprint.
- `step_rows`
- `step_read`
- `explain_next` — Why ``next`` is empty: a concrete reason, ids and the decision to take (§4.9).
- `queue_history` — Events of one queue: semantic transitions plus other writes of its file (sync, move).
- `validate_one` — Structural/semantic findings, binding warnings and the shared validator for one queue file.

Импортирует модули todoc: [`todoc.application.fingerprint`](../../code/application/fingerprint.md), [`todoc.application.paging`](../../code/application/paging.md), [`todoc.application.queue_bindings`](../../code/application/queue-bindings.md), [`todoc.application.queue_model`](../../code/application/queue-model.md), [`todoc.application.queues`](../../code/application/queues.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.service`](../../code/root/service.md).

## Инварианты

- Чтение не перестраивает индекс, не пишет историю и кэши.
- Отпечаток просканированных источников привязывает курсоры к снимку.

## Подводные камни

- Из списков append-only при бюджете возвращаются самые новые элементы (хвост).

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`queue.branch_unresolved`](../../records/diagnostics/queue-branch-unresolved.json), [`queue.conformance_unverified`](../../records/diagnostics/queue-conformance-unverified.json), [`queue.not_found`](../../records/diagnostics/queue-not-found.json).

## Связи

- Запись: [`code_module:todoc-application-queue-reads`](../../records/code_modules/application-queue-reads.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-work-queues`](../../records/capabilities/todoc-work-queues.json), спека — [work-queues](../../specs/work-queues/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/cli/test_cli_queues.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
