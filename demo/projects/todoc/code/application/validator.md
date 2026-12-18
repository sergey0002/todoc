---
id: doc:projects/todoc/code/application/validator.md
title: "Модуль todoc.application.validator"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-12
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-validator.json#/facts@sha256:5b01807546a9aa8981bad7401e66738079c05a03aba33177d0f6343854f30d95"]
---

# Модуль `todoc.application.validator`

## Ответственность

Валидация датасета: разбор, схемы типов, обязательные разделы, ссылки и связи → диагностики; индекс упоминаний.

Файл `src/todoc/application/validator.py` (строк кода: 1237), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `stable_id` — Deterministic id for a finding.
- `prefer_markdown` — A short link without an extension means its one Markdown candidate over record twins ([[bug-docs-move-wikilink-ambiguous-record-twin]]).
- `build_mentions` — Плоский индекс упоминаний md → цели (план entity-catalog З2, T8).
- `is_skill_source` — A file of a skill package: flat ``skills/``/``skill/`` or a project ``harness/`` vault (task 15).
- `validate_tag_list` — One rule for a tag set: front matter validation and ``tags set`` call it alike.
- `validate_dataset` — Validate all scanned files.
- `entries_outside_projects` — Top-level data entries that do not belong to ``projects/`` (sorted by name).
- `skills_lint_diagnostics` — Quality warnings ``skills.lint_*`` of every skills vault, as diagnostic dicts (``validate --lint``).
- `validate_relations` — Check relations: declared type_id must exist, target must exist.
- `flow_roles` — ``project -> role name -> mode`` of ``agent_role`` documents in ``harness/agents/`` (``""`` — a flat dataset).

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.adapters.formats.csvfmt`](../../code/adapters/formats-csvfmt.md), [`todoc.adapters.formats.jsonfmt`](../../code/adapters/formats-jsonfmt.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.adapters.formats.metadata`](../../code/adapters/formats-metadata.md), [`todoc.application.agent_flows`](../../code/application/agent-flows.md), [`todoc.application.folder_config`](../../code/application/folder-config.md), [`todoc.application.__init__`](../../code/application/init.md), [`todoc.application.project_scope`](../../code/application/project-scope.md), [`todoc.application.queue_model`](../../code/application/queue-model.md), [`todoc.application.skills`](../../code/application/skills.md), [`todoc.application.storage`](../../code/application/storage.md), [`todoc.application.temporal`](../../code/application/temporal.md), [`todoc.composition`](../../code/root/composition.md), [`todoc.domain.models`](../../code/domain/models.md), [`todoc.domain.projects`](../../code/domain/projects.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.typing_system.descriptors`](../../code/typing-system/descriptors.md), [`todoc.typing_system.document_metadata`](../../code/typing-system/document-metadata.md), [`todoc.typing_system.resolver`](../../code/typing-system/resolver.md).

## Инварианты

- Каждая находка получает детерминированный `stable_id`.
- Проверяются все просканированные файлы; результат — диагностики и сведения о документах.
- Коды `identity.*` (типы с `identity` в `type.json`) считаются после основного цикла по `doc_info` и разбору того же прохода — файлы не перечитываются; логика — в `todoc.application.identity`.
- `doc_info[path]["body_chars"]` — длина текста без шапки — есть только у видов `BODY_CHARS_DOC_TYPES` (`task_context`, волна 18): кэш разбора текста не хранит, длина стоит чтения файла. Там же `doc_info[path]["placeholder_lines"]` — номера строк с `PLACEHOLDER_MARK` (`<!-- ЗАПОЛНИ`, волна 19, `context.placeholder`).

## Подводные камни

- Неоднозначное правило типа — `config.ambiguous_rule`; статус вне перечня типа — `docs.status_not_allowed`.
- Проверки графа (`agent_flows.graph_findings`) идут и по `tree` бизнес-флоу `flow`, не только `agent_flow`; ребро `supersedes` на запись со `status: active` — предупреждение `relation.superseded_target_active` ([аудит](../../audits/process-skills-limits.md), находки 2 и 6).
- Самый большой модуль application-слоя (≈1160 строк) — правка требует прогона тестов валидатора целиком.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`agent_flow.type_flow_unknown`](../../records/diagnostics/agent-flow-type-flow-unknown.json), [`config.ambiguous_rule`](../../records/diagnostics/config-ambiguous-rule.json), [`docs.status_not_allowed`](../../records/diagnostics/docs-status-not-allowed.json), [`document.metadata_conflict`](../../records/diagnostics/document-metadata-conflict.json), [`document.metadata_type`](../../records/diagnostics/document-metadata-type.json), [`document.schema_violation`](../../records/diagnostics/document-schema-violation.json), [`file.permission_denied`](../../records/diagnostics/file-permission-denied.json), [`file.unreadable`](../../records/diagnostics/file-unreadable.json), [`file.unsupported`](../../records/diagnostics/file-unsupported.json), [`folder.config.unknown_harness_id`](../../records/diagnostics/folder-config-unknown-harness-id.json), [`layout.outside_projects`](../../records/diagnostics/layout-outside-projects.json), [`markdown.anchor_not_found`](../../records/diagnostics/markdown-anchor-not-found.json), [`markdown.link.target_ignored`](../../records/diagnostics/markdown-link-target-ignored.json), [`markdown.link.target_missing`](../../records/diagnostics/markdown-link-target-missing.json), [`markdown.pointer_invalid`](../../records/diagnostics/markdown-pointer-invalid.json), [`markdown.record_not_found`](../../records/diagnostics/markdown-record-not-found.json), [`markdown.related_invalid`](../../records/diagnostics/markdown-related-invalid.json), [`markdown.section.empty`](../../records/diagnostics/markdown-section-empty.json), [`markdown.section.missing`](../../records/diagnostics/markdown-section-missing.json), [`markdown.tags_invalid`](../../records/diagnostics/markdown-tags-invalid.json), [`markdown.unreadable`](../../records/diagnostics/markdown-unreadable.json), [`record.duplicate_id`](../../records/diagnostics/record-duplicate-id.json), [`record.missing_entity_type`](../../records/diagnostics/record-missing-entity-type.json), [`record.schema_violation`](../../records/diagnostics/record-schema-violation.json), [`relation.dangling_target`](../../records/diagnostics/relation-dangling-target.json), [`relation.malformed`](../../records/diagnostics/relation-malformed.json), [`relation.missing_target`](../../records/diagnostics/relation-missing-target.json), [`relation.superseded_target_active`](../../records/diagnostics/relation-superseded-target-active.json), [`relation.unknown_type`](../../records/diagnostics/relation-unknown-type.json), [`status.basis_missing`](../../records/diagnostics/status-basis-missing.json).

## Связи

- Запись: [`code_module:todoc-application-validator`](../../records/code_modules/application-validator.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-validation`](../../records/capabilities/todoc-validation.json), спека — [validation](../../specs/validation/spec.md).
- Используется в: [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.__init__`](../../code/application/init.md), [`todoc.application.move_rewrite`](../../code/application/move-rewrite.md), [`todoc.application.placement`](../../code/application/placement.md), [`todoc.application.project_admin`](../../code/application/project-admin.md), [`todoc.application.read`](../../code/application/read.md), [`todoc.application.sync`](../../code/application/sync.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.service`](../../code/root/service.md).
- Тесты: `tests/unit/test_agent_flows.py`, `tests/unit/test_bugfixes_unit.py`, `tests/unit/test_cli_helpers.py`, `tests/unit/test_coverage_extra.py`, `tests/unit/test_coverage_final.py`, `tests/unit/test_entity_catalog_coverage.py`, `tests/unit/test_formats_hardened.py`, `tests/unit/test_move_guards.py`, `tests/unit/test_move_rewrite.py`, `tests/unit/test_search_write.py`, `tests/unit/test_status_validation.py`, `tests/unit/test_tags_catalog.py`, `tests/unit/test_temporal.py`, `tests/unit/test_type_assets.py`, `tests/unit/test_validator.py`, `tests/unit/test_validator_folder_config.py`, `tests/unit/test_validator_skills.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
