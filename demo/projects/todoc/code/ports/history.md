---
id: doc:projects/todoc/code/ports/history.md
title: "Модуль todoc.ports.history"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "ports"]
derived_from: ["projects/todoc/records/code_modules/ports-history.json#/facts@sha256:7ad4e3a55a82433c61d8816c0a0cf5e621a7eb57e828f66269ede12590f69fc2"]
---

# Модуль `todoc.ports.history`

## Ответственность

Порт бэкенда истории `HistoryBackend`: где хранится образ файла «до» изменения.

Файл `src/todoc/ports/history.py` (строк кода: 39), слой `ports`.

## Устройство

Публичные символы (первая строка докстроки):

- `HistoryBackend` (класс) — Где хранится образ файла «до» изменения.

Модулей todoc не импортирует.

## Инварианты

- Ядро работает только с методами порта и не знает, git это или встроенное хранилище.

## Подводные камни

- Специфичных для модуля подводных камней не выявлено; общие риски — в [arc42](../../architecture/arc42.md).

## Связи

- Запись: [`code_module:todoc-ports-history`](../../records/code_modules/ports-history.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Используется в: [`todoc.adapters.history.backends`](../../code/adapters/history-backends.md), [`todoc.composition`](../../code/root/composition.md).
- Тесты: прямых тестовых файлов генератор не нашёл; модуль покрыт через вызывающих.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
