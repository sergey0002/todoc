---
id: doc:projects/todoc/code/application/write.md
title: "Модуль todoc.application.write"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-12
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-write.json#/facts@sha256:808962e8e720fefb14147b01b86aa4ea4555b68d64c4e7594ee22163d2832a0b"]
---

# Модуль `todoc.application.write`

## Ответственность

Запись по схеме review-first: `WritePlan`, создание записей и документов, `fix`, `edit`, правка атрибутов, хук истории.

Файл `src/todoc/application/write.py` (строк кода: 824), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `slugify` — File slug from a title ([[bug-cyrillic-slug-docs-new]]): Cyrillic translit, [a-z0-9-], latin.
- `utc_date` — UTC calendar date for the ``{date}`` template placeholder (per day).
- `rel_todoc` — Path as the user sees it: ``.todoc/...`` when inside DATA_ROOT, else absolute.
- `load_patch_file` — Load a patch JSON object from ``path`` (validation happens in the plan).
- `execute_metadata_patch` — Preview or apply a metadata patch through the review-first write path.
- `resolve_document_template` — Resolve (doc_type_id, template_text, source) for ``docs new``.
- `plan_document_creation` — Build a creation WritePlan and the normalized metadata for ``docs new``.
- `portable_name` — Make a value substituted into a path template safe to create everywhere.
- `create_record_plan` — Build a WritePlan for a new JSON record (create-only, no-overwrite).
- `apply_write_plan` — Apply a WritePlan atomically.
- `apply_fix` — Replace one link target in a Markdown file (review-first fix).
- `bump_front_matter_updated` — Bump ``updated: YYYY-MM-DD`` inside closed YAML front matter when older than ``today``.
- `plan_edit_ops` — Plan line-based edit ops ([[bug-docs-edit-line-ops]]: не только замена).
- `apply_edit_ops`
- `plan_undo_relation` — План точечного отката ребра /relations/N из ревизий журнала (план entity-catalog З4, T3).
- `apply_undo_relation` — Применить откат ребра: сплайс элемента, atomic_write, событие журнала, CAS.
- `load_input_record`
- `create_document_plan` — Build a WritePlan for a new Markdown document from its type's starter template.
- `structure_violations` — Error-level structure findings for rendered Markdown against a doc_type.

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.adapters.formats.jsonfmt`](../../code/adapters/formats-jsonfmt.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.history`](../../code/application/history.md), [`todoc.application.metadata_patch`](../../code/application/metadata-patch.md), [`todoc.application.policy`](../../code/application/policy.md), [`todoc.application.project_scope`](../../code/application/project-scope.md), [`todoc.application.storage`](../../code/application/storage.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.application.write_guard`](../../code/application/write-guard.md), [`todoc.composition`](../../code/root/composition.md), [`todoc.domain.models`](../../code/domain/models.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.output.envelope`](../../code/output/envelope.md), [`todoc.typing_system.descriptors`](../../code/typing-system/descriptors.md), [`todoc.typing_system.document_metadata`](../../code/typing-system/document-metadata.md).

## Инварианты

- Любая запись — предпросмотр с хэшем, затем `--apply` с CAS.
- Слаг файла из заголовка транслитерируется в `[a-z0-9-]`.

## Подводные камни

- Существующая цель — `docs.target_exists` (exit 5); небезопасный путь — `docs.unsafe_path`.
- Поле CAS-хэша называется по-разному в разных командах ([[bug-if-hash-token-differs-per-command]]).
- `create_record_plan` у `flow` и `agent_flow` гоняет структурные проверки графа `agent_flows.graph_findings` ещё до записи (`_check_graph`): ошибка графа — отказ с её кодом `agent_flow.*`, предупреждения остаются `validate` ([аудит](../../audits/process-skills-limits.md), находки 5–6).
- В проекте id новой записи получает префикс проекта; `relation.dangling_target` подсказывает такой id, если цель без префикса не найдена (находка 1).

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`access.outside_data_root`](../../records/diagnostics/access-outside-data-root.json), [`docs.empty_title`](../../records/diagnostics/docs-empty-title.json), [`docs.status_not_allowed`](../../records/diagnostics/docs-status-not-allowed.json), [`docs.target_exists`](../../records/diagnostics/docs-target-exists.json), [`docs.unsafe_path`](../../records/diagnostics/docs-unsafe-path.json), [`document.schema_violation`](../../records/diagnostics/document-schema-violation.json), [`edit.expect_mismatch`](../../records/diagnostics/edit-expect-mismatch.json), [`edit.file_missing`](../../records/diagnostics/edit-file-missing.json), [`edit.file_unreadable`](../../records/diagnostics/edit-file-unreadable.json), [`edit.invalid_patch`](../../records/diagnostics/edit-invalid-patch.json), [`edit.line_out_of_range`](../../records/diagnostics/edit-line-out-of-range.json), [`edit.op_unknown`](../../records/diagnostics/edit-op-unknown.json), [`edit.relation_missing`](../../records/diagnostics/edit-relation-missing.json), [`edit.section_not_found`](../../records/diagnostics/edit-section-not-found.json), [`fix.file_missing`](../../records/diagnostics/fix-file-missing.json), [`fix.target_not_found`](../../records/diagnostics/fix-target-not-found.json), [`history.revision_missing`](../../records/diagnostics/history-revision-missing.json), [`metadata.invalid_patch`](../../records/diagnostics/metadata-invalid-patch.json), [`record.duplicate_id`](../../records/diagnostics/record-duplicate-id.json), [`record.invalid_input`](../../records/diagnostics/record-invalid-input.json), [`record.invalid_json`](../../records/diagnostics/record-invalid-json.json), [`record.missing_field`](../../records/diagnostics/record-missing-field.json), [`record.missing_id`](../../records/diagnostics/record-missing-id.json), [`record.schema_violation`](../../records/diagnostics/record-schema-violation.json), [`record.target_exists`](../../records/diagnostics/record-target-exists.json), [`record.unknown_entity_type`](../../records/diagnostics/record-unknown-entity-type.json), [`record.unreadable_input`](../../records/diagnostics/record-unreadable-input.json), [`record.unsafe_path`](../../records/diagnostics/record-unsafe-path.json), [`relation.dangling_target`](../../records/diagnostics/relation-dangling-target.json), [`relation.unknown_type`](../../records/diagnostics/relation-unknown-type.json), [`types.template_invalid`](../../records/diagnostics/types-template-invalid.json), [`types.template_missing`](../../records/diagnostics/types-template-missing.json), [`types.unknown`](../../records/diagnostics/types-unknown.json), [`usage.error`](../../records/diagnostics/usage-error.json), [`write.create_failed`](../../records/diagnostics/write-create-failed.json), [`write.hash_mismatch`](../../records/diagnostics/write-hash-mismatch.json), [`write.history_failed`](../../records/diagnostics/write-history-failed.json), [`write.target_exists`](../../records/diagnostics/write-target-exists.json), [`write.target_missing`](../../records/diagnostics/write-target-missing.json).

## Связи

- Запись: [`code_module:todoc-application-write`](../../records/code_modules/application-write.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-records-relations`](../../records/capabilities/todoc-records-relations.json), спека — [records-relations](../../specs/records-relations/spec.md).
- Возможность: [`capability:todoc-write-sync`](../../records/capabilities/todoc-write-sync.json), спека — [write-sync](../../specs/write-sync/spec.md).
- Используется в: [`todoc.application.__init__`](../../code/application/init.md), [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.move`](../../code/application/move.md), [`todoc.application.move_rewrite`](../../code/application/move-rewrite.md), [`todoc.application.plan_bind`](../../code/application/plan-bind.md), [`todoc.application.staleness`](../../code/application/staleness.md), [`todoc.application.sync`](../../code/application/sync.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.sdk.session`](../../code/sdk/session.md).
- Тесты: `tests/cli/test_cli_coverage_gaps.py`, `tests/unit/test_bugfixes_unit.py`, `tests/unit/test_coverage_extra.py`, `tests/unit/test_entity_catalog_coverage.py`, `tests/unit/test_meta_tags.py`, `tests/unit/test_move_spans.py`, `tests/unit/test_policy.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_search_write.py`, `tests/unit/test_storage_contracts.py`, `tests/unit/test_sync_foundations.py`, `tests/unit/test_type_assets.py`, `tests/unit/test_wave_cli_helpers.py`, `tests/unit/test_write_usecases.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
