---
id: doc:projects/todoc/code/application/queue-model.md
title: "Модуль todoc.application.queue_model"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-queue-model.json#/facts@sha256:5a16793a5db96831d8909b5e229a6e126d92ae460815b6f1e5b9ed02aa14c3e2"]
---

# Модуль `todoc.application.queue_model`

## Ответственность

Инварианты очереди работ и готовность шагов DAG: проверка схемы и снимка, статус активации и завершения.

Файл `src/todoc/application/queue_model.py` (строк кода: 448), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `reference_key` — Canonical key for context.references; includes an optional pinned hash.
- `validate_queue` — Schema and snapshot invariants; no claim of authenticating past actions.
- `queue_status` — Explain all step activation/readiness and independent finish conditions.
- `ready_steps`

Импортирует модули todoc: [`todoc.application.queue_assets`](../../code/application/queue-assets.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Без чтения файлов, мутаций и исполнения команд; контекст подаёт резолвер.
- Схема пакета загружается один раз при импорте, а не из изменяемой папки типов датасета.

## Подводные камни

- `validate_queue` проверяет согласованность снимка, но не подлинность прошлых действий.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`queue.attempt_open`](../../records/diagnostics/queue-attempt-open.json), [`queue.branch_unresolved`](../../records/diagnostics/queue-branch-unresolved.json), [`queue.conformance_unverified`](../../records/diagnostics/queue-conformance-unverified.json), [`queue.dependency_incomplete`](../../records/diagnostics/queue-dependency-incomplete.json), [`queue.incident_unresolved`](../../records/diagnostics/queue-incident-unresolved.json), [`queue.reference_missing`](../../records/diagnostics/queue-reference-missing.json), [`queue.required_incomplete`](../../records/diagnostics/queue-required-incomplete.json), [`queue.step_inactive`](../../records/diagnostics/queue-step-inactive.json), [`queue.step_not_pending`](../../records/diagnostics/queue-step-not-pending.json), [`queue.task_readonly`](../../records/diagnostics/queue-task-readonly.json), [`queue.task_status_unknown`](../../records/diagnostics/queue-task-status-unknown.json), [`queue.terminal`](../../records/diagnostics/queue-terminal.json).

## Связи

- Запись: [`code_module:todoc-application-queue-model`](../../records/code_modules/application-queue-model.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-flows-queues`](../../records/capabilities/todoc-flows-queues.json), спека — [flows-queues](../../specs/flows-queues/spec.md).
- Используется в: [`todoc.application.queue_bindings`](../../code/application/queue-bindings.md), [`todoc.application.queue_execution`](../../code/application/queue-execution.md), [`todoc.application.queue_reads`](../../code/application/queue-reads.md), [`todoc.application.queues`](../../code/application/queues.md), [`todoc.application.validator`](../../code/application/validator.md).
- Тесты: `tests/unit/test_queue_bindings.py`, `tests/unit/test_queue_execution.py`, `tests/unit/test_queue_model.py`, `tests/unit/test_queue_model_invariants.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
