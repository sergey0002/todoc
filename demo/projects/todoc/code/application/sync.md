---
id: doc:projects/todoc/code/application/sync.md
title: "Модуль todoc.application.sync"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-sync.json#/facts@sha256:3c0fd2bdeaa66ace8e59272abd674878a28f7234bccf4ae2725828ebd9981874"]
---

# Модуль `todoc.application.sync`

## Ответственность

`todoc sync`: финализация прямой правки — бамп `updated`, событие истории, обновление индекса и проверка.

Файл `src/todoc/application/sync.py` (строк кода: 262), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `normalize_sync_path` — Resolve ``raw_path`` (root-relative, cwd-relative, or absolute) inside ``DATA_ROOT``.
- `detect_dirty_paths` — Return sorted relative paths of created, modified, or deleted data files.
- `sync_files` — Synchronize directly edited files: bump ``updated``, record history, refresh index & validate.

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.project_scope`](../../code/application/project-scope.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.service`](../../code/root/service.md), [`todoc.typing_system.resolver`](../../code/typing-system/resolver.md).

## Инварианты

- Чистый application-модуль: без `click` и консольного ввода-вывода.
- Пути принимаются относительными к корню, к cwd или абсолютными, но всегда внутри DATA_ROOT.

## Подводные камни

- Прямая правка производного файла отклоняется — `docs.derived_edited_directly`.
- Путь в `.todoc/` — `sync.internal_path`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`access.outside_data_root`](../../records/diagnostics/access-outside-data-root.json), [`docs.derived_edited_directly`](../../records/diagnostics/docs-derived-edited-directly.json), [`sync.derived_view_blocked`](../../records/diagnostics/sync-derived-view-blocked.json), [`sync.empty_path`](../../records/diagnostics/sync-empty-path.json), [`sync.if_hash_multi_target`](../../records/diagnostics/sync-if-hash-multi-target.json), [`sync.internal_path`](../../records/diagnostics/sync-internal-path.json), [`sync.root_path`](../../records/diagnostics/sync-root-path.json), [`sync.validation_failed`](../../records/diagnostics/sync-validation-failed.json), [`write.hash_mismatch`](../../records/diagnostics/write-hash-mismatch.json).

## Связи

- Запись: [`code_module:todoc-application-sync`](../../records/code_modules/application-sync.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-write-sync`](../../records/capabilities/todoc-write-sync.json), спека — [write-sync](../../specs/write-sync/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_action_log_metrics.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_storage_contracts.py`, `tests/unit/test_sync.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
