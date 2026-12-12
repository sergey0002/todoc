---
id: doc:projects/todoc/code/application/flow-view.md
title: "Модуль todoc.application.flow_view"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-12
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-flow-view.json#/facts@sha256:3adea0fc8c92309cfa2ae1b0efec1f84cc043636e44c7eb5c812d4ddc33b9aab"]
---

# Модуль `todoc.application.flow_view`

## Ответственность

Витрина и навигатор флоу: markdown из записи `flow`/`agent_flow` — state machine, таблица решений, Mermaid, lineage, термины, шаги.

Файл `src/todoc/application/flow_view.py` (строк кода: 343), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `build_flow_view` — Собрать витрину флоу.

Модулей todoc не импортирует.

## Инварианты

- Чистая сборка текста: без I/O.
- Витрина `agent_flow` получает `doc_type: agentflow_doc` и раздел «Шаги».

## Подводные камни

- Витрина — производный файл: прямую правку отклонит `sync` (`docs.derived_edited_directly`); править надо запись.
- У бизнес-флоу без `tree` или без правил полный markdown всё равно несёт обязательные секции `flow_doc` с пометкой «нет» (`_missing_sections`), ключи `sections` остаются пустыми; неактивная версия правила помечена `(superseded)` и не попадает в таблицу решений ([аудит](../../audits/process-skills-limits.md), находки 2 и 4).

## Связи

- Запись: [`code_module:todoc-application-flow-view`](../../records/code_modules/application-flow-view.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-flows-queues`](../../records/capabilities/todoc-flows-queues.json), спека — [flows-queues](../../specs/flows-queues/spec.md); [`capability:todoc-flows-authoring`](../../records/capabilities/todoc-flows-authoring.json), спека — [flows-authoring](../../specs/flows-authoring/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_agent_flows.py`, `tests/unit/test_flow_render.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
