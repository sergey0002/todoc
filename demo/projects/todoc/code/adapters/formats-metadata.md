---
id: doc:projects/todoc/code/adapters/formats-metadata.md
title: "Модуль todoc.adapters.formats.metadata"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "adapters"]
derived_from: ["projects/todoc/records/code_modules/adapters-formats-metadata.json#/facts@sha256:0f810e6c078b4e9dc8d9c2b1a3fd7dc072cbdb9d080c5d678ca2654bbb539776"]
---

# Модуль `todoc.adapters.formats.metadata`

## Ответственность

Единая точка получения метаданных документа из Markdown или JSON с указателем источника.

Файл `src/todoc/adapters/formats/metadata.py` (строк кода: 30), слой `adapters`.

## Устройство

Публичные символы (первая строка докстроки):

- `get_attributes` — Return metadata, its source pointer prefix and document-profile eligibility.

Модулей todoc не импортирует.

## Инварианты

- Возвращает и признак, подпадает ли документ под общую схему метаданных.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-adapters-formats-metadata`](../../records/code_modules/adapters-formats-metadata.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-formats`](../../records/capabilities/todoc-formats.json), спека — [formats](../../specs/formats/spec.md).
- Используется в: [`todoc.application.metadata_patch`](../../code/application/metadata-patch.md), [`todoc.application.move_rewrite`](../../code/application/move-rewrite.md), [`todoc.application.validator`](../../code/application/validator.md).
- Тесты: прямых тестовых файлов генератор не нашёл; модуль покрыт через вызывающих.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
