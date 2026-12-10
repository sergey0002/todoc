---
id: doc:projects/todoc/code/application/queues.md
title: "Модуль todoc.application.queues"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-queues.json#/facts@sha256:035acac0f26d3628a612d978c78c100f81c0e78df422fab29715af2435ddff8a"]
---

# Модуль `todoc.application.queues`

## Ответственность

Оркестрация очередей: установка типа, чтение, планирование перехода и применение под блокировкой очереди.

Файл `src/todoc/application/queues.py` (строк кода: 437), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `QueueFailure` (класс) — Queue failure with explicit local commit state for recovery/replay.
- `TypeBundle` (класс) — A packaged entity type installed as one immutable set of files (work_queue, agent_flow).
- `QueueInstallPlan` (класс)
- `plan_queue_type_install` — Read-only full-bundle preview using a freshly loaded registry.
- `apply_queue_type_install` — Install absent bundle, exact-match no-op, never overwrite a user bundle.
- `serialize_queue` — Canonical file bytes; fixed-width timestamps make preview size exact (§4.12 I).
- `request_digest`
- `queue_change_id`
- `QueuePlan` (класс)
- `read_queue` — Current queue value and source identity, read from bytes rather than the index.
- `plan_queue_operation` — Deterministic, side-effect-free plan of one queue request (§4.7, §4.12 I).
- `apply_queue_operation` — Recompute the plan under the queue lock, then commit one source change + one event (§4.8).

Импортирует модули todoc: [`todoc.adapters.filesystem.locks`](../../code/adapters/filesystem-locks.md), [`todoc.application.agent_flows`](../../code/application/agent-flows.md), [`todoc.application.fingerprint`](../../code/application/fingerprint.md), [`todoc.application.paging`](../../code/application/paging.md), [`todoc.application.queue_assets`](../../code/application/queue-assets.md), [`todoc.application.queue_bindings`](../../code/application/queue-bindings.md), [`todoc.application.queue_execution`](../../code/application/queue-execution.md), [`todoc.application.queue_model`](../../code/application/queue-model.md), [`todoc.application.source_commit`](../../code/application/source-commit.md), [`todoc.config`](../../code/root/config.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.service`](../../code/root/service.md).

## Инварианты

- Планирование детерминировано и без побочных эффектов (без блокировок, кэша, индекса, истории).
- Применение пересчитывает план под блокировкой, проставляет одно время UTC и коммитит одно изменение с одним событием истории.
- Идемпотентность — локальная, через квитанции, а не exactly-once внешних эффектов.

## Подводные камни

- Пользовательский бандл типа никогда не перезаписывается; совпадающий — no-op.
- Устаревший план — `queue.plan_stale`; сохранённый файл плана нужно удалять перед новым предпросмотром.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`queue.conformance_unverified`](../../records/diagnostics/queue-conformance-unverified.json), [`queue.file_too_large`](../../records/diagnostics/queue-file-too-large.json), [`queue.index_failed`](../../records/diagnostics/queue-index-failed.json), [`queue.not_found`](../../records/diagnostics/queue-not-found.json), [`queue.path_invalid`](../../records/diagnostics/queue-path-invalid.json), [`queue.plan_stale`](../../records/diagnostics/queue-plan-stale.json), [`queue.precondition_failed`](../../records/diagnostics/queue-precondition-failed.json), [`queue.request_conflict`](../../records/diagnostics/queue-request-conflict.json), [`queue.request_invalid`](../../records/diagnostics/queue-request-invalid.json), [`queue.type_missing`](../../records/diagnostics/queue-type-missing.json), [`source.hash_mismatch`](../../records/diagnostics/source-hash-mismatch.json), [`source.target_exists`](../../records/diagnostics/source-target-exists.json), [`usage.error`](../../records/diagnostics/usage-error.json).

## Связи

- Запись: [`code_module:todoc-application-queues`](../../records/code_modules/application-queues.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-flows-queues`](../../records/capabilities/todoc-flows-queues.json), спека — [flows-queues](../../specs/flows-queues/spec.md); [`capability:todoc-work-queues`](../../records/capabilities/todoc-work-queues.json), спека — [work-queues](../../specs/work-queues/spec.md).
- Используется в: [`todoc.application.queue_reads`](../../code/application/queue-reads.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/cli/test_cli_queues.py`, `tests/cli/test_flows_cli.py`, `tests/unit/test_queue_assets.py`, `tests/unit/test_queue_write.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
