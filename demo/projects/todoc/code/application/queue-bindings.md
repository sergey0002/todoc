---
id: doc:projects/todoc/code/application/queue-bindings.md
title: "Модуль todoc.application.queue_bindings"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-queue-bindings.json#/facts@sha256:a01f061cc59421948d5b313110253004aacd5613b4e247d4da8d4ba2dff5c900"]
---

# Модуль `todoc.application.queue_bindings`

## Ответственность

Резолвер ссылок очереди работ: статусы задач и ссылок (`resolved|missing|changed|unsupported`) для чистой модели и переходов.

Файл `src/todoc/application/queue_bindings.py` (строк кода: 159), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `collect_refs` — All local refs inside a queue/request value; opaque extensions/receipts are skipped.
- `resolve_queue_context` — Context for queue_status/transition_queue plus advisory/conformance reports.

Импортирует модули todoc: [`todoc.application.queue_model`](../../code/application/queue-model.md), [`todoc.application.skills`](../../code/application/skills.md), [`todoc.application.source_commit`](../../code/application/source-commit.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Читает только файлы внутри DATA_ROOT; сеть, процедуры и команды не запускаются.
- Только чтение: результат — контекст для `queue_status`/`transition_queue`.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-application-queue-bindings`](../../records/code_modules/application-queue-bindings.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.application.queue_reads`](../../code/application/queue-reads.md), [`todoc.application.queues`](../../code/application/queues.md).
- Тесты: `tests/unit/test_queue_bindings.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
