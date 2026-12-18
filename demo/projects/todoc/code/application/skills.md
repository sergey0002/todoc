---
id: doc:projects/todoc/code/application/skills.md
title: "Модуль todoc.application.skills"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-16
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-skills.json#/facts@sha256:22a6786596be928ec44fa4d274733709eac588e73390c3f29094a020c139f315"]
---

# Модуль `todoc.application.skills`

## Ответственность

Хранилище скилов todoc — тонкий адаптер над пакетом `skill-manager` плюс проектные слои, профиль видимости, `.todocignore` и границы DATA_ROOT.

Файл `src/todoc/application/skills.py` (строк кода: 451), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `to_todoc_error` — Package error → todoc error of the same kind; ``code`` and ``message`` are kept.
- `SkillLayer` (класс) — A skill of one project layer; ``skill`` paths are DATA_ROOT-relative.
- `project_vault`
- `disabled_harness` — Union of ``disabled_harness`` ids from the passports of ``projects``.
- `scan_skill_layers` — Skills of every active project, in scope order (focus → others → core), §4.1 K.
- `scan_skills` — Walk the vault live (package scanner), return ``(skills, per-file diagnostics)``.
- `validate_skills` — Cross-file checks that per-file scanning cannot see (duplicate names).
- `profile_disabled_skill_dirs` — глобальные `disabled` записи профиля skill-manager по каждому vault → папки скилов (DATA_ROOT-relative) + предупреждение `skills.profile_invalid`.
- `TreeRequest` (класс)
- `TreeResult` (класс)
- `SkillRead` (класс)
- `AttachPlan` (класс)
- `ImportPlan` (класс)
- `build_skills_tree` — Живой скан vault и срез дерева (P1: без индекса).
- `find_layered_skill` — Skill by DATA_ROOT path or vault-relative path, first in layer order (task 15).
- `read_skill` — Один SKILL.md с проверкой: путь в vault, хеш при чтении, метаданные не сдвинулись.
- `plan_attach` — План установки диспетчера: пакетная папка ``todoc/`` с ``{ROOT}`` → DATA_ROOT.
- `apply_attach` — Запись по плану: цель не сменилась с момента плана, новые файлы — эксклюзивно.
- `plan_import` — План офлайн-импорта: копируются только папки со SKILL.md, без перезаписи.
- `apply_import` — Копирование по плану; диагностики импортированных скилов, путь от DATA_ROOT.
- `vault_diagnostics` — Проверки пакета (``validate_vault``) для vault ``<root>/<vault_rel>``; пути от DATA_ROOT.

Импортирует модули todoc: [`todoc.adapters.filesystem.ignore`](../../code/adapters/filesystem-ignore.md), [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.documents`](../../code/application/documents.md), [`todoc.application.folder_config`](../../code/application/folder-config.md), [`todoc.application.paging`](../../code/application/paging.md), [`todoc.application.policy`](../../code/application/policy.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Механика скилов живёт только в пакете; модуль переводит его ошибки в `TodocError` с тем же `code`.
- Профиль `.skill-manager/profile.json` читается по каждому vault; суженные `role`/`target` не учитываются, битый профиль — предупреждение и пустой набор выключенных.
- Порядок слоёв: фокус → другие проекты → `core`.

## Подводные камни

- Скил без front matter — `skills.missing_front_matter`; путь вне DATA_ROOT — `access.outside_data_root`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`access.outside_data_root`](../../records/diagnostics/access-outside-data-root.json), [`file.unreadable`](../../records/diagnostics/file-unreadable.json), [`skills.missing_front_matter`](../../records/diagnostics/skills-missing-front-matter.json), [`skills.not_found`](../../records/diagnostics/skills-not-found.json), [`skills.profile_invalid`](../../records/diagnostics/skills-profile-invalid.json).

## Связи

- Запись: [`code_module:todoc-application-skills`](../../records/code_modules/application-skills.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-skills`](../../records/capabilities/todoc-skills.json), спека — [skills](../../specs/skills/spec.md).
- Используется в: [`todoc.application.queue_bindings`](../../code/application/queue-bindings.md), [`todoc.application.validator`](../../code/application/validator.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/cli/test_unified_failures.py`, `tests/unit/test_ignore_integration.py`, `tests/unit/test_release_contracts.py`, `tests/unit/test_skills_adapter.py`, `tests/unit/test_skills_scan.py`, `tests/unit/test_skills_usecases.py`, `tests/unit/test_validator_skills.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
