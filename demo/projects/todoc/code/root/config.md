---
id: doc:projects/todoc/code/root/config.md
title: "Модуль todoc.config"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "root"]
derived_from: ["projects/todoc/records/code_modules/config.json#/facts@sha256:eb5b0cc76412efcf95b73f365467b0ac9582c8545d4a46da79c74f6de90544b5"]
---

# Модуль `todoc.config`

## Ответственность

Загрузка конфигурации датасета и переносимый `init`: `dataset.json`, правила, каркасы типов.

Файл `src/todoc/config.py` (строк кода: 377), слой `root`.

## Устройство

Публичные символы (первая строка докстроки):

- `default_dataset`
- `default_directory_rules`
- `default_document_rules`
- `build_type_scaffold` — Build relative_path -> content map for creating a new type descriptor bundle.
- `init_dataset` — Create .todoc/ control files.
- `load_dataset`
- `load_rules`

Импортирует модули todoc: [`todoc.adapters.filesystem.ignore`](../../code/adapters/filesystem-ignore.md), [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.application.action_log`](../../code/application/action-log.md), [`todoc.application.agent_flows`](../../code/application/agent-flows.md), [`todoc.application.queue_assets`](../../code/application/queue-assets.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.typing_system.descriptors`](../../code/typing-system/descriptors.md), [`todoc.typing_system.document_metadata`](../../code/typing-system/document-metadata.md), [`todoc.typing_system.prompts`](../../code/typing-system/prompts.md).

## Инварианты

- `init` создаёт только `.todoc/` и не сканирует и не двигает данные.
- `init` по умолчанию — предпросмотр.
- `init` пишет в описатели зарезервированных видов папок `allowed_doc_types` из `DEFAULT_ALLOWED_DOC_TYPES`; вид без списка не ограничен.
- Волна 18: `init` добавляет правила `default-plan-folder` (папка с одноимённым главным планом → `plan_folder`), `default-tasks` (`tasks/` → `tasks`, без списка) и `default-agents` (`**/harness/agents` → `agents`, только `agent_role`).
- Волна 19 (AD-27): правило `default-contexts` (`contexts/` → `contexts`, только `task_context`) — контекст-пакеты вне папки плана.

## Подводные камни

- Повторный init — `config.already_initialized`; нет `dataset.json` — `config.missing_dataset`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`config.already_initialized`](../../records/diagnostics/config-already-initialized.json), [`config.invalid_schema`](../../records/diagnostics/config-invalid-schema.json), [`config.missing_dataset`](../../records/diagnostics/config-missing-dataset.json), [`metadata.schema_exists`](../../records/diagnostics/metadata-schema-exists.json).

## Связи

- Запись: [`code_module:todoc-config`](../../records/code_modules/config.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-types-config`](../../records/capabilities/todoc-types-config.json), спека — [types-config](../../specs/types-config/spec.md).
- Используется в: [`todoc.application.queues`](../../code/application/queues.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.service`](../../code/root/service.md).
- Тесты: `tests/cli/test_cli.py`, `tests/cli/test_cli_docs_move.py`, `tests/cli/test_cli_extra.py`, `tests/cli/test_cli_placement.py`, `tests/cli/test_cli_project.py`, `tests/cli/test_cli_queues.py`, `tests/cli/test_disabled_selection.py`, `tests/cli/test_flows_cli.py`, `tests/cli/test_folderize_cli.py`, `tests/cli/test_project_init_layout_switch.py`, `tests/cli/test_records_create_path.py`, `tests/cli/test_relations_search_cli.py`, `tests/cli/test_tree_cli.py`, `tests/cli/test_unified_failures.py`, `tests/cli/test_validate_skill_package.py`, `tests/integration/test_queue_lifecycle.py`, `tests/unit/test_action_log_config.py`, `tests/unit/test_action_log_metrics.py`, `tests/unit/test_agent_flows.py`, `tests/unit/test_config_envelope.py`, `tests/unit/test_coverage_extra.py`, `tests/unit/test_coverage_final.py`, `tests/unit/test_demo_todocignore.py`, `tests/unit/test_folderize.py`, `tests/unit/test_migrate.py`, `tests/unit/test_move.py`, `tests/unit/test_project_rules.py`, `tests/unit/test_project_scope.py`, `tests/unit/test_queue_builder_skill.py`, `tests/unit/test_records_within.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_scope_next_actions.py`, `tests/unit/test_search_write.py`, `tests/unit/test_skills_usecases.py`, `tests/unit/test_status_validation.py`, `tests/unit/test_sync.py`, `tests/unit/test_type_assets.py`, `tests/unit/test_validator.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
