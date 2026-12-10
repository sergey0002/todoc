---
id: doc:projects/todoc/code/application/history.md
title: "Модуль todoc.application.history"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-history.json#/facts@sha256:6853b90b1d9737d0503bc8a0e1fd5539b3d1a5aa8620bf7512f7b28ea9806a9a"]
---

# Модуль `todoc.application.history`

## Ответственность

История: события записи, снимки «до», журнал, `log`/`blame`/`show`, откат ревизии и файла, уплотнение и сборка мусора.

Файл `src/todoc/application/history.py` (строк кода: 864), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `configured_backend`
- `open_backend`
- `changed_ranges` — Изменённые диапазоны строк (1-based, включительно).
- `record_write` — Пишет одно событие записи.
- `refs_path`
- `read_refs`
- `write_refs`
- `set_head`
- `add_tag`
- `content_at` — Содержимое файла на ревизии ``rev``.
- `relation_identity` — Идентичность ребра = type_id + target.id (план entity-catalog З4, T3).
- `previous_relation_state` — Прежнее состояние ребра по журналу (план entity-catalog З4, T3).
- `resolve_rev` — Разрешает имя тега в ``rev``; сам ``rev`` возвращается как есть.
- `log`
- `before_content` — Образ «до» конкретного события — то, что восстанавливает откат.
- `first_before` — Read the image before the earliest event for the path.
- `show`
- `diff_texts`
- `blame` — Кто и когда менял файл (или раздел) — по одному событию на диапазон.
- `scope_diagnostics` — Warnings for a ``blame``/``log`` path or section that cannot match anything.
- `revert_plan` — План отката события ``rev``: вернуть файлу образ «до» этого события.
- `history_unavailable_error` — Read-history error: text says what happened, code from the plan (§8).
- `revert_warnings` — Warnings for a revert plan: a range conflict is surfaced, not decided.
- `observe_external_changes` — Режим ``observed``: внешняя правка фиксируется событием, а не теряется молча.
- `gc` — Plan or apply event retention and snapshot cleanup.
- `adopt` — Миграция: снимок текущего состояния как точка отсчёта ``rev=baseline``.
- `export` — Бэкап истории для бэкенда ``embedded``: копирует журнал, снимки и refs.
- `journal_diagnostics`
- `record_event` — Record an exact multi-path operation; existing files always get snapshots.
- `plan_revert_event` — Build a read-only, whole-corpus-bound inverse of one exact move or folderize event.
- `revert_event`

Импортирует модули todoc: [`todoc.adapters.filesystem.locks`](../../code/adapters/filesystem-locks.md), [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.action_log`](../../code/application/action-log.md), [`todoc.application.folderize`](../../code/application/folderize.md), [`todoc.application.move`](../../code/application/move.md), [`todoc.application.paging`](../../code/application/paging.md), [`todoc.application.storage`](../../code/application/storage.md), [`todoc.composition`](../../code/root/composition.md), [`todoc.domain.models`](../../code/domain/models.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Единица истории — событие записи, а не запуск команды; хук стоит в трёх функциях `application/write.py`.
- Журнал только дописывается; откат — новое событие.
- Связи с изменением (`change_id`) и релизом (`tag`) хранятся рядом с хронологией, не смешиваясь с ней.
- Пустой ответ `blame` и `log --path` отличим от опечатки: путь, которого нет ни в датасете, ни в журнале, — warning `history.path_not_found` (с подсказкой пути от DATA_ROOT), раздел, которого нет в текущем файле, — `history.section_not_found`; удалённый файл с событиями в журнале — законный ответ без предупреждения ([[bug-blame-silent-empty-for-missing-path]]).

## Подводные камни

- Оборванная последняя строка журнала — `history.journal_truncated_line`.
- После `history gc` старые ревизии могут стать нечитаемыми (`history.object_missing`).

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`access.outside_data_root`](../../records/diagnostics/access-outside-data-root.json), [`history.adopt_refs_failed`](../../records/diagnostics/history-adopt-refs-failed.json), [`history.cleanup_incomplete`](../../records/diagnostics/history-cleanup-incomplete.json), [`history.journal_truncated_line`](../../records/diagnostics/history-journal-truncated-line.json), [`history.journal_unreadable`](../../records/diagnostics/history-journal-unreadable.json), [`history.metadata_invalid`](../../records/diagnostics/history-metadata-invalid.json), [`history.object_missing`](../../records/diagnostics/history-object-missing.json), [`history.path_not_found`](../../records/diagnostics/history-path-not-found.json), [`history.range_conflict`](../../records/diagnostics/history-range-conflict.json), [`history.revision_unknown`](../../records/diagnostics/history-revision-unknown.json), [`history.section_not_found`](../../records/diagnostics/history-section-not-found.json), [`history.tagged_revision`](../../records/diagnostics/history-tagged-revision.json), [`move.plan_stale`](../../records/diagnostics/move-plan-stale.json), [`move.revert_ambiguous`](../../records/diagnostics/move-revert-ambiguous.json), [`move.revert_conflict`](../../records/diagnostics/move-revert-conflict.json), [`move.revert_not_found`](../../records/diagnostics/move-revert-not-found.json), [`move.revert_unsupported`](../../records/diagnostics/move-revert-unsupported.json), [`usage.error`](../../records/diagnostics/usage-error.json), [`write.hash_mismatch`](../../records/diagnostics/write-hash-mismatch.json).

## Связи

- Запись: [`code_module:todoc-application-history`](../../records/code_modules/application-history.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-history`](../../records/capabilities/todoc-history.json), спека — [history](../../specs/history/spec.md); [`capability:todoc-history-ops`](../../records/capabilities/todoc-history-ops.json), спека — [history-ops](../../specs/history-ops/spec.md).
- Используется в: [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.context`](../../code/application/context.md), [`todoc.application.source_commit`](../../code/application/source-commit.md), [`todoc.application.sync`](../../code/application/sync.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.sdk.session`](../../code/sdk/session.md), [`todoc.service`](../../code/root/service.md).
- Тесты: `tests/unit/test_action_log_metrics.py`, `tests/unit/test_changes.py`, `tests/unit/test_context.py`, `tests/unit/test_entity_catalog_coverage.py`, `tests/unit/test_folderize.py`, `tests/unit/test_history.py`, `tests/unit/test_history_move.py`, `tests/unit/test_ignore_integration.py`, `tests/unit/test_migrate.py`, `tests/unit/test_move.py`, `tests/unit/test_move_guards.py`, `tests/unit/test_queue_write.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_sdk.py`, `tests/unit/test_source_commit.py`, `tests/unit/test_storage_contracts.py`, `tests/unit/test_temporal.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
