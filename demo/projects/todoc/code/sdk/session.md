---
id: doc:projects/todoc/code/sdk/session.md
title: "Модуль todoc.sdk.session"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "sdk"]
derived_from: ["projects/todoc/records/code_modules/sdk-session.json#/facts@sha256:e824c8cf92eed4feb41614e72b4ac042b6cd67ef24fa35fc54a898edee41b605"]
---

# Модуль `todoc.sdk.session`

## Ответственность

`DatasetSession`: сессия агента над датасетом — чтение, поиск, запросы и пакетные планы записи с CAS.

Файл `src/todoc/sdk/session.py` (строк кода: 675), слой `sdk`.

## Устройство

Публичные символы (первая строка докстроки):

- `DatasetSession` (класс) — Agent-facing session over one dataset root.
- `BatchPlanBuilder` (класс) — Builds a deterministic :class:`BatchPlan` without touching the corpus.
- `open_session` — Open a Python Agent API session over a dataset root.

Импортирует модули todoc: [`todoc.application.history`](../../code/application/history.md), [`todoc.application.query`](../../code/application/query.md), [`todoc.application.read`](../../code/application/read.md), [`todoc.application.search`](../../code/application/search.md), [`todoc.application.staleness`](../../code/application/staleness.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.sdk.types`](../../code/sdk/types.md), [`todoc.service`](../../code/root/service.md).

## Инварианты

- Сессия только для чтения никогда не публикует индекс и не пишет историю.
- Переиспользует application-слой как единственный источник логики.

## Подводные камни

- Пустой план — `plan.empty`; изменённый план — `plan.digest_mismatch`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`docs.empty_title`](../../records/diagnostics/docs-empty-title.json), [`docs.not_document`](../../records/diagnostics/docs-not-document.json), [`docs.target_exists`](../../records/diagnostics/docs-target-exists.json), [`metadata.protected`](../../records/diagnostics/metadata-protected.json), [`plan.digest_mismatch`](../../records/diagnostics/plan-digest-mismatch.json), [`plan.empty`](../../records/diagnostics/plan-empty.json), [`plan.history_failed`](../../records/diagnostics/plan-history-failed.json), [`plan.unsupported_op`](../../records/diagnostics/plan-unsupported-op.json), [`record.duplicate_id`](../../records/diagnostics/record-duplicate-id.json), [`record.invalid`](../../records/diagnostics/record-invalid.json), [`record.missing_field`](../../records/diagnostics/record-missing-field.json), [`record.not_found`](../../records/diagnostics/record-not-found.json), [`record.target_exists`](../../records/diagnostics/record-target-exists.json), [`record.unknown_entity_type`](../../records/diagnostics/record-unknown-entity-type.json), [`resolve.not_found`](../../records/diagnostics/resolve-not-found.json), [`session.invalid_mode`](../../records/diagnostics/session-invalid-mode.json), [`session.readonly`](../../records/diagnostics/session-readonly.json), [`staleness.not_document`](../../records/diagnostics/staleness-not-document.json), [`types.template_invalid`](../../records/diagnostics/types-template-invalid.json), [`types.unknown`](../../records/diagnostics/types-unknown.json), [`write.hash_mismatch`](../../records/diagnostics/write-hash-mismatch.json).

## Связи

- Запись: [`code_module:todoc-sdk-session`](../../records/code_modules/sdk-session.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.sdk.__init__`](../../code/sdk/init.md).
- Тесты: `tests/unit/test_sdk.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
