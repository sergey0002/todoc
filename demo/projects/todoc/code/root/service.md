---
id: doc:projects/todoc/code/root/service.md
title: "Модуль todoc.service"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "root"]
derived_from: ["projects/todoc/records/code_modules/service.json#/facts@sha256:d0304e20294759706a41564d4ad0563d10a8a0e438659fff24852a3de1eb375d"]
---

# Модуль `todoc.service`

## Ответственность

Оркестрация датасета для команд CLI: `DatasetContext` (снимок, реестр типов, индекс), запись истории, разрешение корней.

Файл `src/todoc/service.py` (строк кода: 456), слой `root`.

## Устройство

Публичные символы (первая строка докстроки):

- `is_archived_path` — Return True if ``rel_path`` (or any ancestor folder) has ``dir_type == 'archive'``.
- `effective_dir_type` — Nearest non-'unknown' ancestor ``dir_type`` for a document or record path.
- `HistoryRecorder` (класс) — Пишет событие журнала на каждую запись файла.
- `DatasetContext` (класс)
- `resolve_roots`
- `todoc_root_is_used` — True when the process resolves DATA_ROOT via the deprecated ``TODOC_ROOT``.

Импортирует модули todoc: [`todoc.adapters.filesystem.ignore`](../../code/adapters/filesystem-ignore.md), [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.action_log`](../../code/application/action-log.md), [`todoc.application.fingerprint`](../../code/application/fingerprint.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.__init__`](../../code/application/init.md), [`todoc.application.placement`](../../code/application/placement.md), [`todoc.application.planning`](../../code/application/planning.md), [`todoc.application.project_scope`](../../code/application/project-scope.md), [`todoc.application.storage`](../../code/application/storage.md), [`todoc.application.temporal`](../../code/application/temporal.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.composition`](../../code/root/composition.md), [`todoc.config`](../../code/root/config.md), [`todoc.domain.models`](../../code/domain/models.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.typing_system.descriptors`](../../code/typing-system/descriptors.md), [`todoc.typing_system.resolver`](../../code/typing-system/resolver.md).

## Инварианты

- Индекс публикуется из живых файлов; изменение файла во время чтения — `read.changed`.
- Эффективный `dir_type` — ближайший предок с известным типом.
- Вид папки по главному файлу (волна 18): полный обход берёт вид одноимённого `<папка>/<имя>.md` из уже разобранных документов (`placement.main_doc_types`), а `placement_preview` и `DatasetContext.main_doc_type` читают шапку главного файла с диска; нечитаемый файл — вида нет.
- Проверки папки плана и контекст-пакетов (`planning_diagnostics`, AD-26, AD-27) идут после записей и связей; длины текста и строки подсказок пакетов берутся из `doc_info[path]["body_chars"]` и `["placeholder_lines"]`.

## Подводные камни

- Сбой публикации индекса или истории — `index.publish_failed` / `index.history_failed`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`config.ambiguous_rule`](../../records/diagnostics/config-ambiguous-rule.json), [`index.history_failed`](../../records/diagnostics/index-history-failed.json), [`index.publish_failed`](../../records/diagnostics/index-publish-failed.json), [`index.stats_failed`](../../records/diagnostics/index-stats-failed.json), [`read.changed`](../../records/diagnostics/read-changed.json), [`usage.missing_root`](../../records/diagnostics/usage-missing-root.json).

## Связи

- Запись: [`code_module:todoc-service`](../../records/code_modules/service.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.move`](../../code/application/move.md), [`todoc.application.project_admin`](../../code/application/project-admin.md), [`todoc.application.queue_reads`](../../code/application/queue-reads.md), [`todoc.application.queues`](../../code/application/queues.md), [`todoc.application.source_commit`](../../code/application/source-commit.md), [`todoc.application.sync`](../../code/application/sync.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.sdk.session`](../../code/sdk/session.md).
- Тесты: `tests/cli/test_cli_changes.py`, `tests/cli/test_cli_docs_move.py`, `tests/cli/test_cli_final.py`, `tests/cli/test_cli_queues.py`, `tests/cli/test_cli_trace.py`, `tests/cli/test_unified_docs.py`, `tests/cli/test_unified_e2e.py`, `tests/cli/test_unified_failures.py`, `tests/cli/test_unified_lists.py`, `tests/integration/test_queue_lifecycle.py`, `tests/unit/test_action_log_metrics.py`, `tests/unit/test_agent_flows.py`, `tests/unit/test_archive_snapshot.py`, `tests/unit/test_coverage_extra.py`, `tests/unit/test_demo_placement.py`, `tests/unit/test_demo_todocignore.py`, `tests/unit/test_folderize.py`, `tests/unit/test_formats_hardened.py`, `tests/unit/test_history_move.py`, `tests/unit/test_ignore_integration.py`, `tests/unit/test_meta_tags.py`, `tests/unit/test_migrate.py`, `tests/unit/test_move.py`, `tests/unit/test_move_guards.py`, `tests/unit/test_move_overlay.py`, `tests/unit/test_move_rewrite.py`, `tests/unit/test_project_scope.py`, `tests/unit/test_queue_assets.py`, `tests/unit/test_queue_model.py`, `tests/unit/test_queue_write.py`, `tests/unit/test_records_undo.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_scanner_registry.py`, `tests/unit/test_skills_usecases.py`, `tests/unit/test_source_commit.py`, `tests/unit/test_staleness.py`, `tests/unit/test_storage_contracts.py`, `tests/unit/test_sync.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
