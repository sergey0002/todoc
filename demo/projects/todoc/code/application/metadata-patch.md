---
id: doc:projects/todoc/code/application/metadata-patch.md
title: "Модуль todoc.application.metadata_patch"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-metadata-patch.json#/facts@sha256:17bb6e1ec4f1e9768f0fd38779d8afcec82a30118cc4d3d8eaf6c189d5d62d40"]
---

# Модуль `todoc.application.metadata_patch`

## Ответственность

Планирование правки атрибутов документа или записи без изменения тела источника.

Файл `src/todoc/application/metadata_patch.py` (строк кода: 146), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `patch_attributes`
- `rewrite_markdown_attributes`
- `plan_metadata_patch`

Импортирует модули todoc: [`todoc.adapters.formats.jsonfmt`](../../code/adapters/formats-jsonfmt.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.adapters.formats.metadata`](../../code/adapters/formats-metadata.md), [`todoc.application.policy`](../../code/application/policy.md), [`todoc.domain.models`](../../code/domain/models.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.typing_system.document_metadata`](../../code/typing-system/document-metadata.md).

## Инварианты

- Меняются только атрибуты; тело markdown сохраняется байт в байт.
- Результат проверяется схемой до записи.

## Подводные камни

- Неверный патч — `metadata.invalid_patch`; устаревший хэш — `write.hash_mismatch`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`document.schema_violation`](../../records/diagnostics/document-schema-violation.json), [`metadata.invalid_patch`](../../records/diagnostics/metadata-invalid-patch.json), [`write.hash_mismatch`](../../records/diagnostics/write-hash-mismatch.json).

## Связи

- Запись: [`code_module:todoc-application-metadata-patch`](../../records/code_modules/application-metadata-patch.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-write-sync`](../../records/capabilities/todoc-write-sync.json), спека — [write-sync](../../specs/write-sync/spec.md); [`capability:todoc-records-ops`](../../records/capabilities/todoc-records-ops.json), спека — [records-ops](../../specs/records-ops/spec.md).
- Используется в: [`todoc.application.plan_bind`](../../code/application/plan-bind.md), [`todoc.application.tags`](../../code/application/tags.md), [`todoc.application.write`](../../code/application/write.md).
- Тесты: `tests/unit/test_metadata_predicates.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_write_usecases.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
