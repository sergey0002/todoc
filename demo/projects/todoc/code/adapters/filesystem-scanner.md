---
id: doc:projects/todoc/code/adapters/filesystem-scanner.md
title: "Модуль todoc.adapters.filesystem.scanner"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-16
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "adapters"]
derived_from: ["projects/todoc/records/code_modules/adapters-filesystem-scanner.json#/facts@sha256:4f0ba5b88f26557301a779100122ad872352d4c3e5e8130a842b816383834cf9"]
---

# Модуль `todoc.adapters.filesystem.scanner`

## Ответственность

Детерминированный рекурсивный обход DATA_ROOT, хэши файлов, проверка вложенности и атомарная запись байтов.

Файл `src/todoc/adapters/filesystem/scanner.py` (строк кода: 197), слой `adapters`.

## Устройство

Публичные символы (первая строка докстроки):

- `file_hash`
- `is_within_root`
- `read_verified_text` — Read and verify a source against the snapshot before exposing its text.
- `atomic_write` — Publish complete bytes atomically, optionally requiring an absent target.
- `ScannedFile` (класс)
- `ScannedFolder` (класс)
- `scan_dataset` — Walk root deterministically (sorted).

Импортирует модули todoc: [`todoc.adapters.filesystem.ignore`](../../code/adapters/filesystem-ignore.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Обход отсортирован — одинаковое дерево даёт одинаковый порядок.
- Hard-excludes (включая служебную папку `.skill-manager` с профилем) и проверка вложенности применяются до классификации.
- `atomic_write` публикует файл целиком (временный файл + замена), опционально требуя отсутствия цели.

## Подводные камни

- `read_verified_text` сверяет хэш со снимком: изменение файла во время чтения — `read.changed`, а не тихо новые байты.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`file.unreadable`](../../records/diagnostics/file-unreadable.json), [`read.changed`](../../records/diagnostics/read-changed.json).

## Связи

- Запись: [`code_module:todoc-adapters-filesystem-scanner`](../../records/code_modules/adapters-filesystem-scanner.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-storage-index`](../../records/capabilities/todoc-storage-index.json), спека — [storage-index](../../specs/storage-index/spec.md); [`capability:todoc-dataset-health`](../../records/capabilities/todoc-dataset-health.json), спека — [dataset-health](../../specs/dataset-health/spec.md).
- Используется в: [`todoc.adapters.filesystem.__init__`](../../code/adapters/filesystem-init.md), [`todoc.adapters.history.journal`](../../code/adapters/history-journal.md), [`todoc.adapters.history.objects`](../../code/adapters/history-objects.md), [`todoc.adapters.history.store`](../../code/adapters/history-store.md), [`todoc.application.action_log`](../../code/application/action-log.md), [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.context`](../../code/application/context.md), [`todoc.application.folder_config`](../../code/application/folder-config.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.move`](../../code/application/move.md), [`todoc.application.policy`](../../code/application/policy.md), [`todoc.application.read`](../../code/application/read.md), [`todoc.application.registry`](../../code/application/registry.md), [`todoc.application.search`](../../code/application/search.md), [`todoc.application.skills`](../../code/application/skills.md), [`todoc.application.source_commit`](../../code/application/source-commit.md), [`todoc.application.state`](../../code/application/state.md), [`todoc.application.storage`](../../code/application/storage.md), [`todoc.application.sync`](../../code/application/sync.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.config`](../../code/root/config.md), [`todoc.service`](../../code/root/service.md).
- Тесты: `tests/cli/test_cli_stale.py`, `tests/unit/test_changes.py`, `tests/unit/test_context.py`, `tests/unit/test_coverage_extra.py`, `tests/unit/test_coverage_final.py`, `tests/unit/test_entity_catalog_coverage.py`, `tests/unit/test_flow_render.py`, `tests/unit/test_folderize.py`, `tests/unit/test_formats_hardened.py`, `tests/unit/test_ignore_integration.py`, `tests/unit/test_metadata_predicates.py`, `tests/unit/test_migrate.py`, `tests/unit/test_move.py`, `tests/unit/test_move_guards.py`, `tests/unit/test_records_undo.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_scanner_registry.py`, `tests/unit/test_search_write.py`, `tests/unit/test_source_commit.py`, `tests/unit/test_status_validation.py`, `tests/unit/test_storage_contracts.py`, `tests/unit/test_sync.py`, `tests/unit/test_type_assets.py`, `tests/unit/test_validator.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
