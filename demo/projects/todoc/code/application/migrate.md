---
id: doc:projects/todoc/code/application/migrate.md
title: "Модуль todoc.application.migrate"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-08
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-migrate.json#/facts@sha256:29de1e0b2c4e60c4b5b50af61045e4d6554a3cb91f32e21d9cdef63060e7a97f"]
---

# Модуль `todoc.application.migrate`

## Ответственность

`todoc project migrate-flat`: перенос плоского датасета в `projects/` одной транзакцией.

Файл `src/todoc/application/migrate.py` (строк кода: 579), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `MigrationPlan` (класс)
- `target_path` — Where ``rel`` lands: shared sections → ``core`` (with ``--extract-core``), the rest → ``into``.
- `rewrite_ignore_rules` — Re-anchor root ``.todocignore`` rules of moved top-level entries (gitignore semantics).
- `plan_migration` — Pure plan of the whole batch (no source writes); every conflict raises before apply.
- `apply_migration` — Re-plan under the lock, compare hashes, commit once, publish once, drop emptied folders.

Импортирует модули todoc: [`todoc.adapters.filesystem.ignore`](../../code/adapters/filesystem-ignore.md), [`todoc.adapters.filesystem.locks`](../../code/adapters/filesystem-locks.md), [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.move_rewrite`](../../code/application/move-rewrite.md), [`todoc.application.paging`](../../code/application/paging.md), [`todoc.application.placement`](../../code/application/placement.md), [`todoc.application.project_admin`](../../code/application/project-admin.md), [`todoc.application.project_scope`](../../code/application/project-scope.md), [`todoc.application.source_commit`](../../code/application/source-commit.md), [`todoc.application.staleness`](../../code/application/staleness.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.application.write_guard`](../../code/application/write-guard.md), [`todoc.domain.projects`](../../code/domain/projects.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.service`](../../code/root/service.md).

## Инварианты

- Миграция — пакет, а не цикл `docs move`: одна карта старый→новый путь, один проход переписывания ссылок, одна проверка до записи.
- Применение перепланирует под блокировкой, сверяет хэши и коммитит один раз.

## Подводные камни

- Датасет уже в раскладке проектов — `layout.already_projects`.
- Невалидная база до миграции — `migration.baseline_invalid`; конфликт с активным изменением — `migration.active_change_conflict`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`layout.already_projects`](../../records/diagnostics/layout-already-projects.json), [`layout.explicit_flat`](../../records/diagnostics/layout-explicit-flat.json), [`migration.active_change_conflict`](../../records/diagnostics/migration-active-change-conflict.json), [`migration.baseline_invalid`](../../records/diagnostics/migration-baseline-invalid.json), [`migration.ignore_changed`](../../records/diagnostics/migration-ignore-changed.json), [`migration.ignore_rules_kept`](../../records/diagnostics/migration-ignore-rules-kept.json), [`migration.link_unsupported`](../../records/diagnostics/migration-link-unsupported.json), [`migration.owned_record_paths_kept`](../../records/diagnostics/migration-owned-record-paths-kept.json), [`migration.target_exists`](../../records/diagnostics/migration-target-exists.json), [`migration.validation_failed`](../../records/diagnostics/migration-validation-failed.json), [`project.core_protected`](../../records/diagnostics/project-core-protected.json), [`project.invalid_slug`](../../records/diagnostics/project-invalid-slug.json), [`write.hash_mismatch`](../../records/diagnostics/write-hash-mismatch.json).

## Связи

- Запись: [`code_module:todoc-application-migrate`](../../records/code_modules/application-migrate.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-projects`](../../records/capabilities/todoc-projects.json), спека — [projects](../../specs/projects/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_migrate.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
