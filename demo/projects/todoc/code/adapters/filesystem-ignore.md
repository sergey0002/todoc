---
id: doc:projects/todoc/code/adapters/filesystem-ignore.md
title: "Модуль todoc.adapters.filesystem.ignore"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-16
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "adapters"]
derived_from: ["projects/todoc/records/code_modules/adapters-filesystem-ignore.json#/facts@sha256:7132ff85e17e5f4c2e5a8af683ff05c7e1c91cc5d2e1ea37e8557dad83170f98"]
---

# Модуль `todoc.adapters.filesystem.ignore`

## Ответственность

Каскадный сопоставитель `.todocignore` на `pathspec.GitIgnoreSpec`: какие пути исключены из индекса и каким правилом.

Файл `src/todoc/adapters/filesystem/ignore.py` (строк кода: 186), слой `adapters`.

## Устройство

Публичные символы (первая строка докстроки):

- `IgnoreRuleHit` (класс) — Winning .todocignore rule for a dataset-relative path.
- `IgnoreMatcher` (класс) — Deterministic root-to-leaf .todocignore evaluator.
- `load_ignore_matcher` — Discover and parse all active .todocignore files under ``root``.

Модулей todoc не импортирует.

## Инварианты

- Правила применяются от корня к листу, побеждает последнее совпавшее (семантика gitignore).
- Результат — победившее правило с источником (`IgnoreRuleHit`), а не только булево.

## Подводные камни

- Нечитаемый `.todocignore` даёт `ignore.unreadable`, а не молчаливое игнорирование правил.
- Служебные hard-excludes (`.todoc`, `.git`, `.skill-manager`) применяются сканером до этих правил.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`ignore.unreadable`](../../records/diagnostics/ignore-unreadable.json).

## Связи

- Запись: [`code_module:todoc-adapters-filesystem-ignore`](../../records/code_modules/adapters-filesystem-ignore.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-paths-navigation`](../../records/capabilities/todoc-paths-navigation.json), спека — [paths-navigation](../../specs/paths-navigation/spec.md).
- Используется в: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.application.folder_config`](../../code/application/folder-config.md), [`todoc.application.folderize`](../../code/application/folderize.md), [`todoc.application.migrate`](../../code/application/migrate.md), [`todoc.application.skills`](../../code/application/skills.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.config`](../../code/root/config.md), [`todoc.service`](../../code/root/service.md).
- Тесты: `tests/unit/test_ignore_matcher.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
