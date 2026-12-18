---
id: doc:projects/todoc/code/application/changes.md
title: "Модуль todoc.application.changes"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-18
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-changes.json#/facts@sha256:c613c7ff139de65a80cab28cbb4d1f8101135572d110ce03d8c5940db64f6afa"]
---

# Модуль `todoc.application.changes`

## Ответственность

Записи изменений (`change`) и дельты (`delta`): жизненный цикл, проверка применимости, применение и откат, архивирование.

Файл `src/todoc/application/changes.py` (строк кода: 824), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `changes_dir`
- `changes_dirs` — Every folder that holds changes: ``changes/`` and ``projects/<slug>/changes/`` (multi-project task 13).
- `slugify` — Идентификатор изменения из заголовка: только ``[a-z0-9-]``, детерминированно.
- `archive_dir`
- `require_change_id` — Reject identifiers that cannot name a change folder before touching the filesystem.
- `change_dir` — Папка изменения: активная, а после архивации — в ``changes/archive/`` (§4).
- `deltas_dir`
- `contained_delta_target` — Resolve a delta target inside ``root``; ``None`` when it escapes the dataset.
- `record_path`
- `change_id_for` — Идентификатор изменения по заголовку.
- `open_change` — Создаёт запись изменения и папку для дельт.
- `load_change`
- `list_changes` — Read legacy change listings, skipping broken records.
- `list_change_entries` — Read active and archived records with their source paths.
- `set_status`
- `parse_delta` — Разбирает дельту на операции.
- `apply_ops` — Применяет операции к тексту.
- `collect_deltas` — Дельты изменения, отсортированные по ``order``, затем по имени файла.
- `validate_change` — Проверяет применимость дельт к **живому состоянию**, а не формат дельты.
- `verify_change` — Детерминированный аналог ``converge``: три измерения, без модели (план §17.3).
- `plan_apply` — План применения: что и как изменится.
- `apply_change` — Применяет дельты изменения одной транзакцией.
- `archive_change` — Переводит изменение в ``archived``, уносит папку в ``changes/archive/`` (§4) и опционально ставит метку на последнее событие.
- `revert_change` — Откат применения: файлы возвращаются к состоянию на момент открытия.

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.adapters.formats.jsonfmt`](../../code/adapters/formats-jsonfmt.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.policy`](../../code/application/policy.md), [`todoc.application.project_scope`](../../code/application/project-scope.md), [`todoc.application.storage`](../../code/application/storage.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.application.write_guard`](../../code/application/write-guard.md), [`todoc.composition`](../../code/root/composition.md), [`todoc.domain.models`](../../code/domain/models.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.service`](../../code/root/service.md).

## Инварианты

- Изменение — обычная запись `entity_type: change`: схема, запросы и граф `blocked_by` работают без особых случаев.
- Дельта — markdown с операциями `ADDED/MODIFIED/REMOVED: <якорь>`; цель дельты обязана лежать внутри DATA_ROOT.
- Применение сверяет базовый хэш цели (`change.base_hash_mismatch`) и повторно валидирует результат.

## Подводные камни

- Повторное применение — `change.already_applied`; неразрешённые `blocked_by` — `change.blocked_by_unresolved`.
- Неоднозначный порядок дельт к одному файлу — `change.apply_order_ambiguous`.
- Откат изменения без изменившихся артефактов — честный no-op (`no_changes: true`, статус `reverted`, файлы не трогаются и история не требуется).

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`change.already_applied`](../../records/diagnostics/change-already-applied.json), [`change.apply_order_ambiguous`](../../records/diagnostics/change-apply-order-ambiguous.json), [`change.base_hash_mismatch`](../../records/diagnostics/change-base-hash-mismatch.json), [`change.blocked_by_unresolved`](../../records/diagnostics/change-blocked-by-unresolved.json), [`change.delta_anchor_missing`](../../records/diagnostics/change-delta-anchor-missing.json), [`change.delta_target_missing`](../../records/diagnostics/change-delta-target-missing.json), [`change.delta_target_outside_root`](../../records/diagnostics/change-delta-target-outside-root.json), [`change.id_invalid`](../../records/diagnostics/change-id-invalid.json), [`change.not_found`](../../records/diagnostics/change-not-found.json), [`change.post_apply_invalid`](../../records/diagnostics/change-post-apply-invalid.json), [`change.target_outside_root`](../../records/diagnostics/change-target-outside-root.json), [`change.unreadable`](../../records/diagnostics/change-unreadable.json), [`history.object_missing`](../../records/diagnostics/history-object-missing.json), [`history.revision_unknown`](../../records/diagnostics/history-revision-unknown.json), [`usage.invalid_id`](../../records/diagnostics/usage-invalid-id.json), [`write.hash_mismatch`](../../records/diagnostics/write-hash-mismatch.json).

## Связи

- Запись: [`code_module:todoc-application-changes`](../../records/code_modules/application-changes.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-changes`](../../records/capabilities/todoc-changes.json), спека — [changes](../../specs/changes/spec.md).
- Используется в: [`todoc.application.context`](../../code/application/context.md), [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.move_rewrite`](../../code/application/move-rewrite.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_changes.py`, `tests/unit/test_context.py`, `tests/unit/test_release_contracts.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
