---
id: doc:projects/todoc/code/application/read.md
title: "Модуль todoc.application.read"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-08
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-read.json#/facts@sha256:74725e256ad73fa4c09a51d61a8bb1e73bc3ab9ff41aa10edee1718553543dd1"]
---

# Модуль `todoc.application.read`

## Ответственность

Use-case чтения: построение дерева документов, порт `Retriever` и лексический поиск по умолчанию, описание типа пути.

Файл `src/todoc/application/read.py` (строк кода: 244), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `Retriever` (класс) — Search backend port: lexical baseline now, future ranker/bm25 behind it.
- `LexicalRetriever` (класс) — Default Retriever implementation: deterministic lexical search.
- `document_read_failures` — Read-failure diagnostics: error diagnostics inside the given scope.
- `build_tree_items` — Build the flat tree item list (folders + documents) for docs tree.
- `ancestor_fields` — Nearest own ``.config.json`` metadata for a path's ancestor chain.
- `explain_path_info` — Resolve the type/rule description for a path (folder or document).
- `relations_tree_text` — Compact text rendering of a relation tree (entity-catalog §3/T11).
- `audit_links` — Audit broken local Markdown links with source coordinates.
- `search_items_bytes` — UTF-8 bytes of the serialized result items (envelope excluded).
- `trim_first_search_item` — Largest snippet prefix whose item still fits ``budget``; ``None`` if even metadata does not.
- `fit_search_items` — Keep the highest-ranked hits that fit; trim only the first one when it alone overflows.

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.documents`](../../code/application/documents.md), [`todoc.application.folder_config`](../../code/application/folder-config.md), [`todoc.application.placement`](../../code/application/placement.md), [`todoc.application.search`](../../code/application/search.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.domain.models`](../../code/domain/models.md).

## Инварианты

- Построитель дерева чистый: из payload индекса, скоупа и глубины — плоский список и диагностики.
- Обработчики CLI только разбирают аргументы и рендерят результат.

## Подводные камни

- `explain_path_info` возвращает `rule_source`, а `title` — заголовок папки, а не правила.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`file.permission_denied`](../../records/diagnostics/file-permission-denied.json), [`file.unreadable`](../../records/diagnostics/file-unreadable.json), [`file.unsupported`](../../records/diagnostics/file-unsupported.json), [`markdown.front_matter.yaml_unsafe`](../../records/diagnostics/markdown-front-matter-yaml-unsafe.json).

## Связи

- Запись: [`code_module:todoc-application-read`](../../records/code_modules/application-read.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-search-read`](../../records/capabilities/todoc-search-read.json), спека — [search-read](../../specs/search-read/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md), [`todoc.sdk.session`](../../code/sdk/session.md).
- Тесты: `tests/unit/test_coverage_extra.py`, `tests/unit/test_operator_tree.py`, `tests/unit/test_read.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
