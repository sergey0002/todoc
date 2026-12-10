---
id: doc:projects/todoc/code/typing-system/document-metadata.md
title: "Модуль todoc.typing_system.document_metadata"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "typing-system"]
derived_from: ["projects/todoc/records/code_modules/typing-system-document-metadata.json#/facts@sha256:67b9150ac084a38af6fe5348ecb340390e924cfe6a47753f22ef08cb9eab8862"]
---

# Модуль `todoc.typing_system.document_metadata`

## Ответственность

Общая для датасета схема метаданных Markdown и JSON и нормализация скаляров YAML-lite.

Файл `src/todoc/typing_system/document_metadata.py` (строк кода: 80), слой `typing_system`.

## Устройство

Публичные символы (первая строка докстроки):

- `default_metadata_schema`
- `load_metadata_schema`
- `metadata_errors`
- `normalize_markdown_attributes` — Interpret YAML-lite scalar strings using declared metadata types.

Импортирует модули todoc: [`todoc.errors`](../../code/root/errors.md), [`todoc.typing_system.descriptors`](../../code/typing-system/descriptors.md).

## Инварианты

- Схема необязательна; без неё применяется схема по умолчанию.

## Подводные камни

- Неверная схема — `metadata.invalid_schema`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`metadata.invalid_schema`](../../records/diagnostics/metadata-invalid-schema.json).

## Связи

- Запись: [`code_module:todoc-typing-system-document-metadata`](../../records/code_modules/typing-system-document-metadata.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-types-config`](../../records/capabilities/todoc-types-config.json), спека — [types-config](../../specs/types-config/spec.md); [`capability:todoc-type-guidance`](../../records/capabilities/todoc-type-guidance.json), спека — [type-guidance](../../specs/type-guidance/spec.md).
- Используется в: [`todoc.application.metadata_patch`](../../code/application/metadata-patch.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.config`](../../code/root/config.md).
- Тесты: `tests/unit/test_demo_agent_roles.py`, `tests/unit/test_metadata_predicates.py`, `tests/unit/test_release_contracts.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
