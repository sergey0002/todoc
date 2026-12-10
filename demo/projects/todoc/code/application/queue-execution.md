---
id: doc:projects/todoc/code/application/queue-execution.md
title: "Модуль todoc.application.queue_execution"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-queue-execution.json#/facts@sha256:0eebbd5152103e570ac77fe5298959529573a8f13029391b399eb4eb97a102ed"]
---

# Модуль `todoc.application.queue_execution`

## Ответственность

Чистые детерминированные переходы очереди работ: выбор политики ошибок, попытки, решения, производные id.

Файл `src/todoc/application/queue_execution.py` (строк кода: 715), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `Transition` (класс)
- `derived_id` — Deterministic id from canonical parts; array positions never participate.
- `policy_hash`
- `select_policy` — Ordered exact match: node rules, queue rules, node default, queue default, builtin.
- `transition_queue` — Apply one request to a valid snapshot and return the candidate (§4.12 C).
- `latest_timestamp` — Maximum stored timestamp; apply-time ``now`` must not precede it (§4.12 J).
- `fill_slots` — Copy of ``value`` with every apply-time slot set to ``now``.
- `validation_copy` — Deterministic schema-valid copy for preview; never written or hashed.

Импортирует модули todoc: [`todoc.application.queue_assets`](../../code/application/queue-assets.md), [`todoc.application.queue_model`](../../code/application/queue-model.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- `transition_queue` не читает файлы, часы и случайность и ничего не исполняет: политика ошибки меняет только данные.
- Время применения внедряется через `now`; при `now=None` поля остаются `null` и перечислены в `Transition.slots`.
- Производные id не зависят от позиций в массивах.

## Подводные камни

- Агент на шаге `awaiting_user` получает `queue.human_required`.
- Время применения раньше последней метки очереди отклоняется.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`queue.confirmation_required`](../../records/diagnostics/queue-confirmation-required.json), [`queue.effect_unknown`](../../records/diagnostics/queue-effect-unknown.json), [`queue.evidence_missing`](../../records/diagnostics/queue-evidence-missing.json), [`queue.handler_unavailable`](../../records/diagnostics/queue-handler-unavailable.json), [`queue.human_required`](../../records/diagnostics/queue-human-required.json), [`queue.not_found`](../../records/diagnostics/queue-not-found.json), [`queue.precondition_failed`](../../records/diagnostics/queue-precondition-failed.json), [`queue.replan_required`](../../records/diagnostics/queue-replan-required.json), [`queue.request_invalid`](../../records/diagnostics/queue-request-invalid.json), [`queue.step_not_pending`](../../records/diagnostics/queue-step-not-pending.json), [`queue.task_readonly`](../../records/diagnostics/queue-task-readonly.json), [`queue.transition_invalid`](../../records/diagnostics/queue-transition-invalid.json).

## Связи

- Запись: [`code_module:todoc-application-queue-execution`](../../records/code_modules/application-queue-execution.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-flows-queues`](../../records/capabilities/todoc-flows-queues.json), спека — [flows-queues](../../specs/flows-queues/spec.md); [`capability:todoc-work-queues`](../../records/capabilities/todoc-work-queues.json), спека — [work-queues](../../specs/work-queues/spec.md).
- Используется в: [`todoc.application.queues`](../../code/application/queues.md).
- Тесты: `tests/unit/test_queue_execution.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
