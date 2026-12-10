---
id: doc:projects/todoc/code/typing-system/descriptors.md
title: "Модуль todoc.typing_system.descriptors"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "typing-system"]
derived_from: ["projects/todoc/records/code_modules/typing-system-descriptors.json#/facts@sha256:903d926f67cc87c98ef724e74bb986b31ba00ce6e0374776769b5d2607d79531"]
---

# Модуль `todoc.typing_system.descriptors`

## Ответственность

Загрузка и проверка дескрипторов типов (dir/doc/entity/relation), реестр типов, фазы статусов.

Файл `src/todoc/typing_system/descriptors.py` (строк кода: 482), слой `typing_system`.

## Устройство

Публичные символы (первая строка докстроки):

- `validate_type_id_for_create` — Enforce 1–2 word lowercase ASCII snake_case on newly created types.
- `load_json_file` — Load a JSON file, raising ValidationError on syntax errors.
- `require_schema_version`
- `TypeRegistry` (класс) — In-memory registry of dir/doc/entity/relation type descriptors.
- `status_phase` — Phase of ``status`` under the descriptor's ``status_phases``; ``unknown`` otherwise.
- `terminal_statuses` — Statuses that need a recorded basis under the type's ``status_basis`` ([[design-q-terminal-status-guard]]).
- `type_kind_dir` — Dataset-configured directory name for a kind (falls back to defaults).
- `type_dir`
- `template_file` — Resolve the starter template of a type, or None when it declares none.
- `schema_file` — The JSON Schema of an entity type, kept in the type's own folder.
- `prompt_files` — Resolve declared CRUD prompts; undeclared operations default to prompts/<op>.md.
- `descriptor_diagnostics` — Structural diagnostics for one descriptor (unknown keys, shapes, missing files).
- `render_template` — Substitute ``{name}`` placeholders.
- `parse_heading_selector` — Split a section selector into (level, title).

Импортирует модули todoc: [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Все дескрипторы — версионированный JSON.
- Новые id типов — 1–2 слова в `snake_case`.
- Ключ `identity` типа документа проверяется `todoc.domain.identity.identity_config_problems`: `prefix` — строка или список вида `bug-`, `scope` — `project` или `dataset`, `duplicate_status` — из `allowed_statuses`.

## Подводные камни

- Дубль типа — `config.duplicate_type`; старый формат id — `config.legacy_type_id`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`config.duplicate_asset`](../../records/diagnostics/config-duplicate-asset.json), [`config.duplicate_type`](../../records/diagnostics/config-duplicate-type.json), [`config.invalid_json`](../../records/diagnostics/config-invalid-json.json), [`config.invalid_schema`](../../records/diagnostics/config-invalid-schema.json), [`config.invalid_type_id`](../../records/diagnostics/config-invalid-type-id.json), [`config.legacy_type_id`](../../records/diagnostics/config-legacy-type-id.json), [`config.prompt_missing`](../../records/diagnostics/config-prompt-missing.json), [`config.schema_missing`](../../records/diagnostics/config-schema-missing.json), [`config.template_missing`](../../records/diagnostics/config-template-missing.json), [`config.type_dir_mismatch`](../../records/diagnostics/config-type-dir-mismatch.json), [`config.unknown_field`](../../records/diagnostics/config-unknown-field.json), [`config.unknown_type`](../../records/diagnostics/config-unknown-type.json), [`config.unreadable`](../../records/diagnostics/config-unreadable.json), [`config.unsupported_version`](../../records/diagnostics/config-unsupported-version.json).

## Связи

- Запись: [`code_module:todoc-typing-system-descriptors`](../../records/code_modules/typing-system-descriptors.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-validation`](../../records/capabilities/todoc-validation.json), спека — [validation](../../specs/validation/spec.md); [`capability:todoc-type-guidance`](../../records/capabilities/todoc-type-guidance.json), спека — [type-guidance](../../specs/type-guidance/spec.md).
- Возможность: [`capability:todoc-types-config`](../../records/capabilities/todoc-types-config.json), спека — [types-config](../../specs/types-config/spec.md).
- Используется в: [`todoc.application.portfolio`](../../code/application/portfolio.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.config`](../../code/root/config.md), [`todoc.service`](../../code/root/service.md), [`todoc.typing_system.document_metadata`](../../code/typing-system/document-metadata.md), [`todoc.typing_system.__init__`](../../code/typing-system/init.md), [`todoc.typing_system.prompts`](../../code/typing-system/prompts.md).
- Тесты: `tests/cli/test_cli_status_basis.py`, `tests/unit/test_agent_flows.py`, `tests/unit/test_config_envelope.py`, `tests/unit/test_coverage_extra.py`, `tests/unit/test_identity.py`, `tests/unit/test_placement.py`, `tests/unit/test_queue_assets.py`, `tests/unit/test_status_phases.py`, `tests/unit/test_status_validation.py`, `tests/unit/test_sync_foundations.py`, `tests/unit/test_type_assets.py`, `tests/unit/test_type_naming.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
