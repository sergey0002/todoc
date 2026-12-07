---
id: doc:projects/todoc/code/output/capabilities.md
title: "Модуль todoc.output.capabilities"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "output"]
derived_from: ["projects/todoc/records/code_modules/output-capabilities.json#/facts@sha256:5ac4e44289ff68477e63f7063819c06ca20805ad9fc17e2f8486945b12992ecd"]
---

# Модуль `todoc.output.capabilities`

## Ответственность

Инвентарь дерева команд Click и реестр возможностей: эффект, скоуп, форматы, профиль подсказок, канонические ключи запуска.

Файл `src/todoc/output/capabilities.py` (строк кода: 357), слой `output`.

## Устройство

Публичные символы (первая строка докстроки):

- `CommandMetadata` (класс) — Declarative capability metadata for one command.
- `metadata_for` — Compute capability metadata for a command path from the registry tables.
- `LaunchKey` (класс) — A launch option with its canonical name and any deprecated spellings.
- `canonical_key` — Return the canonical spelling for a launch key, or None if unknown.
- `is_deprecated_spelling` — True if the spelling is a deprecated alias of a canonical key.
- `global_log_options` — Global operational logging flags shared by groups and leaf commands.
- `candidate_roots_from_ctx` — Collect active DATA_ROOT candidates from current params, parent prefs, and ENV.
- `Parameter` (класс)
- `CommandCapabilities` (класс)
- `command_inventory` — Describe command spellings, including groups and nested leaves.
- `capability_registry` — Full enriched inventory of the command tree (the capability registry).
- `group_discovery` — Return a bounded command menu from Click's public command definitions.
- `command_preferences` — Return the inherited preferences visible at this point in the command tree.
- `resolved_output` — Nearest parsed ``--output`` for this invocation; JSON when none was parsed.
- `UnifiedCommand` (класс) — Keep the command and renderer available to the application error boundary.
- `command_name`

Импортирует модули todoc: [`todoc.application.action_log`](../../code/application/action-log.md), [`todoc.errors`](../../code/root/errors.md), [`todoc.output.envelope`](../../code/output/envelope.md), [`todoc.output.saved_plan`](../../code/output/saved-plan.md).

## Инварианты

- Реестр — единственный источник метаданных команд; справка, discovery и контрактные тесты читают из него.
- Устаревшие написания ключей распознаются и помечаются.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`usage.error`](../../records/diagnostics/usage-error.json).

## Связи

- Запись: [`code_module:todoc-output-capabilities`](../../records/code_modules/output-capabilities.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.cli`](../../code/root/cli.md), [`todoc.output.filter_options`](../../code/output/filter-options.md).
- Тесты: `tests/cli/test_cli_contract.py`, `tests/unit/test_capability_registry.py`, `tests/unit/test_release_contracts.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
