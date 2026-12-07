---
id: doc:projects/todoc/code/output/filter-options.md
title: "Модуль todoc.output.filter_options"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "output"]
derived_from: ["projects/todoc/records/code_modules/output-filter-options.json#/facts@sha256:57fa24952325067310028c65c7243c6064fa53726cd59c30278932dc18efa966"]
---

# Модуль `todoc.output.filter_options`

## Ответственность

Опции-фильтры по атрибутам источника как объявленная повторяемая опция Click.

Файл `src/todoc/output/filter_options.py` (строк кода: 40), слой `output`.

## Устройство

Публичные символы (первая строка докстроки):

- `AttributeFilterCommand` (класс)

Импортирует модули todoc: [`todoc.output.capabilities`](../../code/output/capabilities.md).

## Инварианты

- Динамические флаги отображаются на одну объявленную опцию.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-output-filter-options`](../../records/code_modules/output-filter-options.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: прямых тестовых файлов генератор не нашёл; модуль покрыт через вызывающих.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
