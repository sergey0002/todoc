---
id: doc:projects/todoc/code/application/registry.md
title: "Модуль todoc.application.registry"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-registry.json#/facts@sha256:ed2ec3a684f5e59f80f9558d79905bc82893c38b7c02f59bc5744de841a92185"]
---

# Модуль `todoc.application.registry`

## Ответственность

Переносимый реестр: один атомарный снимок индекса в `.todoc/index/` и кэш разбора по документам.

Файл `src/todoc/application/registry.py` (строк кода: 319), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `RegistryStore` (класс) — File-backed index under .todoc/index/ (derived, rebuildable).
- `parse_cache_key` — Имя записи кэша — только от пути.
- `parse_cache_path`
- `write_parse_cache` — Положить разбор файла в кэш.
- `read_parse_cache` — Разбор файла из кэша либо None.
- `invalidate_parse_cache` — Сбросить кэш парсинга одного файла.
- `JsonParseCache` (класс) — Dataset-scoped adapter for disposable parsed documents.

Импортирует модули todoc: [`todoc.adapters.filesystem.locks`](../../code/adapters/filesystem-locks.md), [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.fingerprint`](../../code/application/fingerprint.md), [`todoc.application.storage`](../../code/application/storage.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Индекс производный и пересобирается из файлов.
- Имя записи кэша зависит только от пути; ошибка записи кэша не фатальна.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-application-registry`](../../records/code_modules/application-registry.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-types-config`](../../records/capabilities/todoc-types-config.json), спека — [types-config](../../specs/types-config/spec.md).
- Используется в: [`todoc.application.__init__`](../../code/application/init.md), [`todoc.composition`](../../code/root/composition.md).
- Тесты: `tests/unit/test_coverage_extra.py`, `tests/unit/test_coverage_final.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_scanner_registry.py`, `tests/unit/test_search_write.py`, `tests/unit/test_storage_contracts.py`, `tests/unit/test_storage_fakes.py`, `tests/unit/test_sync_foundations.py`, `tests/unit/test_validator.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
