---
id: doc:projects/todoc/code/application/project-scope.md
title: "Модуль todoc.application.project_scope"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-project-scope.json#/facts@sha256:885ff4df8fe9331a4ac7466113cc69fb7347a26aa08d30e85157bd110fd44b74"]
---

# Модуль `todoc.application.project_scope`

## Ответственность

Мультипроектный скоуп: определение раскладки и вычисление эффективного окна видимых проектов.

Файл `src/todoc/application/project_scope.py` (строк кода: 383), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `dataset_layout` — Explicit ``dataset.json`` ``layout`` wins; otherwise a ``projects/`` folder means projects.
- `list_projects` — Existing project slugs: valid-slug folders directly under ``projects/`` (sorted).
- `parse_projects` — Split ``a|b|c``: trims, drops empties and duplicates, checks every slug.
- `EffectiveScope` (класс)
- `resolve_scope` — Resolve the effective scope of one dataset (read-only).
- `scope_allows`
- `resolve_new_path` — Where a new source lands (plan multi-project, task 13).
- `new_record_project` — Project that owns a newly created record (§4.1 J): ``None`` for a flat dataset.
- `namespace_record_id` — ``task:0001`` → ``task:billing-0001`` (idempotent; ``None`` keeps the id).
- `place_in_project` — Prefix a template result with ``projects/<project>/`` unless it already names a project.
- `scoped_link_candidates` — Short-link candidates seen from ``source_path`` (§4.1 H, task 16).
- `ensure_writable` — Refuse a write outside the writable window (§4.1 E, G).
- `armed_write_scope`
- `check_write_paths` — :func:`ensure_writable` for every path against the armed window (no-op when unarmed).
- `project_rank` — Sort key: focus → other active (by slug) → core → outside any project.
- `group_by_project` — Non-empty groups in rank order; items keep their order inside a group.
- `scope_meta` — Fields added to ``meta.scope`` of a scoped command.
- `plan_scope_change` — New ``context.*`` values for ``project use|add|remove|focus`` (pure; nothing is written).

Импортирует модули todoc: [`todoc.application.state`](../../code/application/state.md), [`todoc.domain.projects`](../../code/domain/projects.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Принадлежность пути лексическая (`project_of`).
- Окно берётся из одного источника по приоритету: флаги CLI → `TODOC_PROJECT(S)` → `state.json` → только `core`.
- Плоский датасет скоупа не имеет: все проверки — no-op.

## Подводные камни

- Без `--project` демо видит только `core`; путь чужого проекта — `project.out_of_scope` (exit 4).
- `core` защищён от записи без явного выбора — `project.core_protected` / `project.core_readonly`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`layout.not_projects`](../../records/diagnostics/layout-not-projects.json), [`project.all_projects_readonly`](../../records/diagnostics/project-all-projects-readonly.json), [`project.core_protected`](../../records/diagnostics/project-core-protected.json), [`project.core_readonly`](../../records/diagnostics/project-core-readonly.json), [`project.invalid_slug`](../../records/diagnostics/project-invalid-slug.json), [`project.not_found`](../../records/diagnostics/project-not-found.json), [`project.not_selected`](../../records/diagnostics/project-not-selected.json), [`project.out_of_scope`](../../records/diagnostics/project-out-of-scope.json), [`project.outside_projects`](../../records/diagnostics/project-outside-projects.json).

## Связи

- Запись: [`code_module:todoc-application-project-scope`](../../records/code_modules/application-project-scope.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-projects`](../../records/capabilities/todoc-projects.json), спека — [projects](../../specs/projects/spec.md).
- Используется в: [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.documents`](../../code/application/documents.md), [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.project_admin`](../../code/application/project-admin.md), [`todoc.application.related_search`](../../code/application/related-search.md), [`todoc.application.sync`](../../code/application/sync.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.application.write_guard`](../../code/application/write-guard.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.service`](../../code/root/service.md).
- Тесты: `tests/unit/test_migrate.py`, `tests/unit/test_project_scope.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
