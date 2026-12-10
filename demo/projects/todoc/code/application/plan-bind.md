---
id: doc:projects/todoc/code/application/plan-bind.md
title: "Модуль todoc.application.plan_bind"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-plan-bind.json#/facts@sha256:84539c0560ec528ffea6b3d35e35dd088746415b11363975a2741c2e524cf9af"]
---

# Модуль `todoc.application.plan_bind`

## Ответственность

`todoc plan bind`: привязка идей к плану волны одним вызовом.

Файл `src/todoc/application/plan_bind.py` (строк кода: 72), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `plan_binding` — New plan text plus what changed: ``covers_added``, ``anchors_added``, ``anchors_replaced``.

Импортирует модули todoc: [`todoc.adapters.formats.markdown`](../../code/adapters/formats-markdown.md), [`todoc.application.metadata_patch`](../../code/application/metadata-patch.md), [`todoc.application.staleness`](../../code/application/staleness.md), [`todoc.application.write`](../../code/application/write.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Id идей добавляются в `covers`, текущий якорь фрагмента — в `derived_from` (старый якорь того же фрагмента заменяется).
- Front matter переписывается через общий переписчик атрибутов.

## Подводные камни

- Цель не план или источник не идея — `plan.bind_not_plan` / `plan.bind_not_idea`.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`plan.bind_not_idea`](../../records/diagnostics/plan-bind-not-idea.json), [`plan.bind_not_plan`](../../records/diagnostics/plan-bind-not-plan.json).

## Связи

- Запись: [`code_module:todoc-application-plan-bind`](../../records/code_modules/application-plan-bind.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-context-planning`](../../records/capabilities/todoc-context-planning.json), спека — [context-planning](../../specs/context-planning/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_wave_cli_helpers.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
