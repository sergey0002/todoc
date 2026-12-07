---
id: doc:projects/todoc/code/adapters/init.md
title: "Модуль todoc.adapters.__init__"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "adapters"]
derived_from: ["projects/todoc/records/code_modules/adapters-init.json#/facts@sha256:d354bda3cc58b3af7f123870728e81f5b3a815b99e122ead0f6388ee2b512fcb"]
---

# Модуль `todoc.adapters.__init__`

## Ответственность

Маркер пакета: докстрока описывает назначение подпакета, кода нет.

Файл `src/todoc/adapters/__init__.py` (строк кода: 1), слой `adapters`.

## Устройство

Публичных функций и классов нет.

Модулей todoc не импортирует.

## Инварианты

- Не содержит логики и не реэкспортирует символы.

## Подводные камни

- Описание в докстроке («indexes, search») историческое: индекс и поиск живут в `application/`.

## Связи

- Запись: [`code_module:todoc-adapters-init`](../../records/code_modules/adapters-init.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Тесты: прямых тестовых файлов генератор не нашёл; модуль покрыт через вызывающих.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
