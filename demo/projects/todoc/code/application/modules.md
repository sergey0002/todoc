---
id: doc:projects/todoc/code/application/modules.md
title: "Модуль todoc.application.modules"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-modules.json#/facts@sha256:97dc08cd5280bf169225bc0ada96f57b434fcc0db0ea00f3ed992e0293838d98"]
---

# Модуль `todoc.application.modules`

## Ответственность

Реестр модулей и их включение через декларативный `.todoc/config.json`.

Файл `src/todoc/application/modules.py` (строк кода: 121), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `Module` (класс)
- `ModuleRegistry` (класс) — Registry of declared modules plus their effective enabled state.
- `load_module_config` — Load the declarative module config from ``<root>/.todoc/config.json``.

Модулей todoc не импортирует.

## Инварианты

- Модули объявлены один раз: имя, вид, зависимости, включён ли по умолчанию.
- Неизвестные модули и циклы отключённых зависимостей — явные ошибки, без молчаливых пропусков.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-application-modules`](../../records/code_modules/application-modules.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.composition`](../../code/root/composition.md).
- Тесты: `tests/unit/test_modules.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
