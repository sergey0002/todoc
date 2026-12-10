---
id: doc:projects/todoc/code/application/project-admin.md
title: "Модуль todoc.application.project_admin"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-project-admin.json#/facts@sha256:1689d651412f81c8c7a0b3a976146b395043f5b4e16ddab4aaac48340528919c"]
---

# Модуль `todoc.application.project_admin`

## Ответственность

Use-case группы `todoc project`: инвентарь проектов, сводка скоупа, `project init` и команды окна `use|add|remove|focus`.

Файл `src/todoc/application/project_admin.py` (строк кода: 188), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `project_inventory` — One row per existing project: passport fields, scope markers, document count.
- `scope_summary` — ``project show``: the scope plus the related projects the focus does not yet see.
- `run_window_command` — Preview or apply ``project use|add|remove|focus`` for one dataset.
- `ProjectInitPlan` (класс)
- `plan_project_init` — Create-only scaffold of ``projects/<slug>/`` (pure; checks layout-independent).
- `apply_project_init` — Write the scaffold under the projects lock: one history event, then index publication.

Импортирует модули todoc: [`todoc.adapters.filesystem.locks`](../../code/adapters/filesystem-locks.md), [`todoc.application.folder_config`](../../code/application/folder-config.md), [`todoc.application.paging`](../../code/application/paging.md), [`todoc.application.project_scope`](../../code/application/project-scope.md), [`todoc.application.source_commit`](../../code/application/source-commit.md), [`todoc.application.state`](../../code/application/state.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.domain.projects`](../../code/domain/projects.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.service`](../../code/root/service.md).

## Инварианты

- Каждая запись сначала предпросмотр; без `--apply` ничего не меняется.
- `project init` — одно событие `commit_sources`, затем публикация индекса; окно — одна атомарная запись `state.json`.

## Подводные камни

- Повторный init — `project.exists`; недопустимый слаг — `project.invalid_slug`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`project.exists`](../../records/diagnostics/project-exists.json), [`project.invalid_slug`](../../records/diagnostics/project-invalid-slug.json), [`project.layout_switch`](../../records/diagnostics/project-layout-switch.json), [`write.hash_mismatch`](../../records/diagnostics/write-hash-mismatch.json).

## Связи

- Запись: [`code_module:todoc-application-project-admin`](../../records/code_modules/application-project-admin.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-projects`](../../records/capabilities/todoc-projects.json), спека — [projects](../../specs/projects/spec.md); [`capability:todoc-project-admin`](../../records/capabilities/todoc-project-admin.json), спека — [project-admin](../../specs/project-admin/spec.md).
- Используется в: [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: прямых тестовых файлов генератор не нашёл; модуль покрыт через вызывающих.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
