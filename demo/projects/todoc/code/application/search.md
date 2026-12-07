---
id: doc:projects/todoc/code/application/search.md
title: "Модуль todoc.application.search"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-search.json#/facts@sha256:359a1fd887e5e85b4d5eb9e23155517d66e698b10b987348bfd507b195c11ed5"]
---

# Модуль `todoc.application.search`

## Ответственность

Детерминированный офлайн лексический поиск по документам реестра.

Файл `src/todoc/application/search.py` (строк кода: 256), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `tokenize`
- `search_documents` — Return (hits, total, truncated).

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.filters`](../../code/application/filters.md), [`todoc.application.folder_config`](../../code/application/folder-config.md), [`todoc.application.ranker`](../../code/application/ranker.md), [`todoc.application.visibility`](../../code/application/visibility.md), [`todoc.domain.models`](../../code/domain/models.md).

## Инварианты

- Ранжирование детерминировано, равенство разрешается по id.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-application-search`](../../records/code_modules/application-search.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-search-read`](../../records/capabilities/todoc-search-read.json), спека — [search-read](../../specs/search-read/spec.md).
- Используется в: [`todoc.application.folder_config`](../../code/application/folder-config.md), [`todoc.application.__init__`](../../code/application/init.md), [`todoc.application.read`](../../code/application/read.md), [`todoc.sdk.session`](../../code/sdk/session.md).
- Тесты: `tests/cli/test_archive_and_dir_type_docs.py`, `tests/unit/test_coverage_extra.py`, `tests/unit/test_meta_tags.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_search_folder_boost.py`, `tests/unit/test_search_write.py`, `tests/unit/test_visibility.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
