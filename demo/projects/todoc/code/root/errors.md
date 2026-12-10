---
id: doc:projects/todoc/code/root/errors.md
title: "Модуль todoc.errors"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "root"]
derived_from: ["projects/todoc/records/code_modules/errors.json#/facts@sha256:cb37e93bacc7ea196eba71f764675748aaffa1b07aa13f386caf77c27858772b"]
---

# Модуль `todoc.errors`

## Ответственность

Стабильные коды выхода и классы ошибок операций.

Файл `src/todoc/errors.py` (строк кода: 51), слой `root`.

## Устройство

Публичные символы (первая строка докстроки):

- `TodocError` (класс) — Operation error with a stable exit code and machine-readable code.
- `ValidationError` (класс)
- `AccessError` (класс)
- `ConflictError` (класс)
- `IncompleteError` (класс)

Модулей todoc не импортирует.

## Инварианты

- Карта кодов выхода — часть контракта CLI: 0 успех, 1 ошибка операции, 2 синтаксис, 3 валидация, 4 доступ, 5 конфликт, 6 неполная генерация.
- Каждая ошибка несёт машинный `code`.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`generation.incomplete`](../../records/diagnostics/generation-incomplete.json).

## Связи

- Запись: [`code_module:todoc-errors`](../../records/code_modules/errors.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.adapters.filesystem.locks`](../../code/adapters/filesystem-locks.md), [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.adapters.history.store`](../../code/adapters/history-store.md), [`todoc.application.action_log`](../../code/application/action-log.md), [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.documents`](../../code/application/documents.md), [`todoc.application.filters`](../../code/application/filters.md), [`todoc.application.folderize`](../../code/application/folderize.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.interop`](../../code/application/interop.md), [`todoc.application.metadata_patch`](../../code/application/metadata-patch.md), [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.move`](../../code/application/move.md), [`todoc.application.move_rewrite`](../../code/application/move-rewrite.md), [`todoc.application.paging`](../../code/application/paging.md), [`todoc.application.plan_bind`](../../code/application/plan-bind.md), [`todoc.application.policy`](../../code/application/policy.md), [`todoc.application.project_admin`](../../code/application/project-admin.md), [`todoc.application.project_scope`](../../code/application/project-scope.md), [`todoc.application.query`](../../code/application/query.md), [`todoc.application.queue_bindings`](../../code/application/queue-bindings.md), [`todoc.application.queue_execution`](../../code/application/queue-execution.md), [`todoc.application.queue_model`](../../code/application/queue-model.md), [`todoc.application.queue_reads`](../../code/application/queue-reads.md), [`todoc.application.queues`](../../code/application/queues.md), [`todoc.application.registry`](../../code/application/registry.md), [`todoc.application.skills`](../../code/application/skills.md), [`todoc.application.source_commit`](../../code/application/source-commit.md), [`todoc.application.staleness`](../../code/application/staleness.md), [`todoc.application.state`](../../code/application/state.md), [`todoc.application.sync`](../../code/application/sync.md), [`todoc.application.tags`](../../code/application/tags.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.application.write_guard`](../../code/application/write-guard.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.composition`](../../code/root/composition.md), [`todoc.config`](../../code/root/config.md), [`todoc.output.capabilities`](../../code/output/capabilities.md), [`todoc.output.views`](../../code/output/views.md), [`todoc.sdk.session`](../../code/sdk/session.md), [`todoc.service`](../../code/root/service.md), [`todoc.typing_system.descriptors`](../../code/typing-system/descriptors.md), [`todoc.typing_system.document_metadata`](../../code/typing-system/document-metadata.md).
- Тесты: `tests/cli/test_archive_and_dir_type_docs.py`, `tests/cli/test_bugfixes.py`, `tests/cli/test_change_paths_posix.py`, `tests/cli/test_cli.py`, `tests/cli/test_cli_changes.py`, `tests/cli/test_cli_context_for.py`, `tests/cli/test_cli_coverage_gaps.py`, `tests/cli/test_cli_docs_suggest.py`, `tests/cli/test_cli_extra.py`, `tests/cli/test_cli_final.py`, `tests/cli/test_cli_folder_meta.py`, `tests/cli/test_cli_history.py`, `tests/cli/test_cli_identity.py`, `tests/cli/test_cli_interop.py`, `tests/cli/test_cli_project.py`, `tests/cli/test_cli_queues.py`, `tests/cli/test_cli_reanchor.py`, `tests/cli/test_cli_skills_attach.py`, `tests/cli/test_cli_skills_import.py`, `tests/cli/test_cli_skills_tree.py`, `tests/cli/test_cli_stale.py`, `tests/cli/test_cli_state.py`, `tests/cli/test_cli_status.py`, `tests/cli/test_cli_status_basis.py`, `tests/cli/test_cli_sync.py`, `tests/cli/test_cli_temporal.py`, `tests/cli/test_meta_tags_cli.py`, `tests/cli/test_project_init_layout_switch.py`, `tests/cli/test_saved_plan.py`, `tests/cli/test_skills_characterization.py`, `tests/cli/test_type_assets_cli.py`, `tests/cli/test_unified_e2e.py`, `tests/cli/test_unified_failures.py`, `tests/integration/test_e2e.py`, `tests/integration/test_queue_lifecycle.py`, `tests/unit/test_action_log_config.py`, `tests/unit/test_bugfixes_unit.py`, `tests/unit/test_changes.py`, `tests/unit/test_cli_helpers.py`, `tests/unit/test_config_envelope.py`, `tests/unit/test_coverage_extra.py`, `tests/unit/test_entity_catalog_coverage.py`, `tests/unit/test_flow_render.py`, `tests/unit/test_folder_config.py`, `tests/unit/test_folder_config_check.py`, `tests/unit/test_folderize.py`, `tests/unit/test_history_move.py`, `tests/unit/test_interop.py`, `tests/unit/test_link_fragments.py`, `tests/unit/test_mentions.py`, `tests/unit/test_meta_tags.py`, `tests/unit/test_metadata_predicates.py`, `tests/unit/test_migrate.py`, `tests/unit/test_modules.py`, `tests/unit/test_move.py`, `tests/unit/test_move_guards.py`, `tests/unit/test_move_overlay.py`, `tests/unit/test_operator_tree.py`, `tests/unit/test_policy.py`, `tests/unit/test_project_scope.py`, `tests/unit/test_query.py`, `tests/unit/test_queue_assets.py`, `tests/unit/test_queue_execution.py`, `tests/unit/test_queue_model.py`, `tests/unit/test_queue_write.py`, `tests/unit/test_reanchor.py`, `tests/unit/test_records_undo.py`, `tests/unit/test_records_within.py`, `tests/unit/test_relations_tree.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_scanner_registry.py`, `tests/unit/test_search_muted.py`, `tests/unit/test_search_write.py`, `tests/unit/test_skills_adapter.py`, `tests/unit/test_source_anchor.py`, `tests/unit/test_source_commit.py`, `tests/unit/test_stage16_deprecations.py`, `tests/unit/test_state.py`, `tests/unit/test_storage_contracts.py`, `tests/unit/test_sync.py`, `tests/unit/test_tags_catalog.py`, `tests/unit/test_type_assets.py`, `tests/unit/test_type_naming.py`, `tests/unit/test_wave_cli_helpers.py`, `tests/unit/test_write_usecases.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
