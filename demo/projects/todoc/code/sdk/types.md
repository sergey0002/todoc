---
id: doc:projects/todoc/code/sdk/types.md
title: "Модуль todoc.sdk.types"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "sdk"]
derived_from: ["projects/todoc/records/code_modules/sdk-types.json#/facts@sha256:51efad78413b8499594b8486c4c3275c6f88e2293b2a86032f61e076b0bfb6cb"]
---

# Модуль `todoc.sdk.types`

## Ответственность

Публичные типы SDK: `Page`, `DocDetail`, `PlanOperation`, `TodocSDKError`, дайджест плана.

Файл `src/todoc/sdk/types.py` (строк кода: 154), слой `sdk`.

## Устройство

Публичные символы (первая строка докстроки):

- `plan_digest` — Deterministic digest of a plan: same operations in the same order → same hash.
- `TodocSDKError` (класс) — Structured error raised by the Python Agent API.
- `Page` (класс) — One page of results with cursor pagination.
- `DocDetail` (класс) — Document detail: the summary row plus parsed projection fields.
- `PlanOperation` (класс) — One operation in a batch plan.
- `BatchPlan` (класс) — Deterministic batch plan: preview → apply with CAS, one index rebuild.
- `ApplyResult` (класс) — Outcome of an applied batch plan.

Модулей todoc не импортирует.

## Инварианты

- Только dataclass и typing; CLI не импортируется.
- Одинаковые операции в одном порядке дают одинаковый дайджест плана.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-sdk-types`](../../records/code_modules/sdk-types.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.sdk.__init__`](../../code/sdk/init.md), [`todoc.sdk.session`](../../code/sdk/session.md).
- Тесты: `tests/unit/test_sdk.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
