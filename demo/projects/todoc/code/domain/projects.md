---
id: doc:projects/todoc/code/domain/projects.md
title: "Модуль todoc.domain.projects"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "domain"]
derived_from: ["projects/todoc/records/code_modules/domain-projects.json#/facts@sha256:1899ec6a7140bdfe96450b68274bd3d24adb4c5a45065a9b7983b88e26f9e3fa"]
---

# Модуль `todoc.domain.projects`

## Ответственность

Геометрия проектов DATA_ROOT `projects/<slug>/…`: владелец пути, путь внутри проекта, проверка слага.

Файл `src/todoc/domain/projects.py` (строк кода: 35), слой `domain`.

## Устройство

Публичные символы (первая строка докстроки):

- `project_of` — Slug of the project owning ``rel_path`` (POSIX, DATA_ROOT-relative), else ``None``.
- `project_relative` — Path inside its project (``projects/a/specs/x.md`` → ``specs/x.md``), else ``None``.
- `is_valid_slug`

Модулей todoc не импортирует.

## Инварианты

- Принадлежность лексическая: первый сегмент после `projects` на любой глубине.
- Без I/O, стейта и флагов.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-domain-projects`](../../records/code_modules/domain-projects.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-projects`](../../records/capabilities/todoc-projects.json), спека — [projects](../../specs/projects/spec.md).
- Используется в: [`todoc.application.documents`](../../code/application/documents.md), [`todoc.application.folder_config`](../../code/application/folder-config.md), [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.project_admin`](../../code/application/project-admin.md), [`todoc.application.project_scope`](../../code/application/project-scope.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.typing_system.resolver`](../../code/typing-system/resolver.md).
- Тесты: `tests/unit/test_project_scope.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
