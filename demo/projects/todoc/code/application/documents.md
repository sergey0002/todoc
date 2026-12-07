---
id: doc:projects/todoc/code/application/documents.md
title: "Модуль todoc.application.documents"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-documents.json#/facts@sha256:eaae91ada83024f728e278390ac3f264d3bfda5428f087052d0c7872a504a9a3"]
---

# Модуль `todoc.application.documents`

## Ответственность

Выборка страницы метаданных документов из одного снимка: окна `--within`, фильтры тегов и атрибутов, проекция полей, чтение фрагментов.

Файл `src/todoc/application/documents.py` (строк кода: 383), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `document_origin` — Distinguish authored documents from JSON mirrors under records/ (also inside a project).
- `normalize_scope`
- `normalize_scopes`
- `within_any`
- `matching_documents`
- `tag_filter_terms` — ``(any_tags, required_tags)`` of ``--tag``/``--tag-in``/``--tag-all`` for ``tag_matches``.
- `folders_with_documents` — Folders that are a scope root or an ancestor of at least one of ``paths`` (D8).
- `select_document_attributes`
- `list_documents` — One page of document metadata.
- `within_depth`
- `folder_tree` — Attach page rows while restoring only the ancestors needed for navigation.
- `project_document` — Project a document's content by format and the requested selectors.
- `errors_csv` — First CSV parse error message (helper for projection diagnostics).
- `parse_line_range` — Parse ``N`` or ``N-M`` into a 1-based inclusive range.
- `check_line_start` — A range starting after the last line is a bad selector, not an empty success.

Импортирует модули todoc: [`todoc.adapters.formats.csvfmt`](../../code/adapters/formats-csvfmt.md), [`todoc.adapters.formats.jsonfmt`](../../code/adapters/formats-jsonfmt.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.filters`](../../code/application/filters.md), [`todoc.application.paging`](../../code/application/paging.md), [`todoc.application.project_scope`](../../code/application/project-scope.md), [`todoc.application.visibility`](../../code/application/visibility.md), [`todoc.domain.projects`](../../code/domain/projects.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Все страницы одной выборки берутся из одного снимка индекса.
- JSON-зеркала в `records/` отличаются от авторских документов (`document_origin`).

## Подводные камни

- Неверный селектор фрагмента — `docs.invalid_selector`; несуществующий раздел или указатель — `docs.section_not_found` / `docs.pointer_not_found`.
- Бюджет применим не ко всем видам чтения — `docs.budget_not_applicable`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`docs.budget_not_applicable`](../../records/diagnostics/docs-budget-not-applicable.json), [`docs.invalid_csv`](../../records/diagnostics/docs-invalid-csv.json), [`docs.invalid_json`](../../records/diagnostics/docs-invalid-json.json), [`docs.invalid_scope`](../../records/diagnostics/docs-invalid-scope.json), [`docs.invalid_selector`](../../records/diagnostics/docs-invalid-selector.json), [`docs.pointer_not_found`](../../records/diagnostics/docs-pointer-not-found.json), [`docs.section_not_found`](../../records/diagnostics/docs-section-not-found.json), [`usage.invalid_line_range`](../../records/diagnostics/usage-invalid-line-range.json).

## Связи

- Запись: [`code_module:todoc-application-documents`](../../records/code_modules/application-documents.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.application.portfolio`](../../code/application/portfolio.md), [`todoc.application.read`](../../code/application/read.md), [`todoc.application.skills`](../../code/application/skills.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_cli_helpers.py`, `tests/unit/test_operator_tree.py`, `tests/unit/test_project_scope.py`, `tests/unit/test_release_contracts.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
