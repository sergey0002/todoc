---
id: doc:projects/todoc/code/application/source-commit.md
title: "Модуль todoc.application.source_commit"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-source-commit.json#/facts@sha256:88fb354642cb7223072a7eb40c6c38bc94394cf9d5e312d0ffa6b675ad4b16e9"]
---

# Модуль `todoc.application.source_commit`

## Ответственность

Точный коммит исходников для use-case: публикация байтов и одного события истории с откатом до публикации события.

Файл `src/todoc/application/source_commit.py` (строк кода: 173), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `SourceChange` (класс)
- `SourceCommitFailure` (класс) — A handled failure carrying source-of-truth commit/recovery state.
- `checked_source_path` — Lexical and component checks, including dangling parent symlinks.
- `commit_sources` — Publish exact bytes and one event, with rollback before event publication.
- `publish_sources` — Publish derivatives of an already committed operation; never roll it back.

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.write_guard`](../../code/application/write-guard.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.service`](../../code/root/service.md).

## Инварианты

- Блокировку операции держит вызывающий; модуль берёт только транзакцию истории, один раз.
- Точка коммита — дописывание события истории; публикация кэша и индекса — отдельный шаг, который не откатывает коммит.

## Подводные камни

- Цель-симлинк или зарезервированное имя отклоняется (`source.target_symlink`, `source.target_reserved`).

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`source.duplicate_path`](../../records/diagnostics/source-duplicate-path.json), [`source.hash_mismatch`](../../records/diagnostics/source-hash-mismatch.json), [`source.path_invalid`](../../records/diagnostics/source-path-invalid.json), [`source.target_exists`](../../records/diagnostics/source-target-exists.json), [`source.target_reserved`](../../records/diagnostics/source-target-reserved.json), [`source.target_symlink`](../../records/diagnostics/source-target-symlink.json).

## Связи

- Запись: [`code_module:todoc-application-source-commit`](../../records/code_modules/application-source-commit.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.move`](../../code/application/move.md), [`todoc.application.project_admin`](../../code/application/project-admin.md), [`todoc.application.queue_bindings`](../../code/application/queue-bindings.md), [`todoc.application.queues`](../../code/application/queues.md).
- Тесты: `tests/unit/test_migrate.py`, `tests/unit/test_queue_write.py`, `tests/unit/test_source_commit.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
