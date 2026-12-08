---
id: doc:projects/todoc/code/application/policy.md
title: "Модуль todoc.application.policy"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-policy.json#/facts@sha256:64e66451217ba7601664b71453796326a125c6dc5b490e960dcb02ecf2394a09"]
---

# Модуль `todoc.application.policy`

## Ответственность

Единая политика вложенности путей: каждый сценарий записи разрешает цель через этот модуль.

Файл `src/todoc/application/policy.py` (строк кода: 96), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `within_root` — Return True if ``candidate`` resolves inside ``root``.
- `normalize_within` — Resolve ``target`` and require it to stay inside ``root``.
- `assert_within_root` — Alias for :func:`normalize_within` — the write-boundary assertion.
- `check_scope` — Resolve a sub-root scope and require it to stay inside ``root``.
- `relative_within` — Return the POSIX relative path of ``target`` within ``root``.
- `resolve_output_within` — Resolve an ``--out`` target and refuse targets outside ``root``.

Импортирует модули todoc: [`todoc.adapters.filesystem.scanner`](../../code/adapters/filesystem-scanner.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Симлинки, `..` и абсолютные пути разрешаются до проверки вложенности.
- Цель вне DATA_ROOT — всегда `access.outside_data_root`.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`access.outside_data_root`](../../records/diagnostics/access-outside-data-root.json).

## Связи

- Запись: [`code_module:todoc-application-policy`](../../records/code_modules/application-policy.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.application.changes`](../../code/application/changes.md), [`todoc.application.metadata_patch`](../../code/application/metadata-patch.md), [`todoc.application.skills`](../../code/application/skills.md), [`todoc.application.staleness`](../../code/application/staleness.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_cli_helpers.py`, `tests/unit/test_policy.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
