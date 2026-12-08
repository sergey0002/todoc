---
id: doc:projects/todoc/adr/0008-no-lsp.md
title: "ADR-0008: Не подключать LSP-сервер"
doc_type: adr
status: accepted
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["adr", "architecture", "markdown", "parsing"]
---

# ADR-0008: Не подключать LSP-сервер

- Статус: accepted
- Дата: 2026-12-07

## Контекст и проблема

Нужен ли языковой сервер (LSP) для разбора Markdown и JSON и подсветки проблем. Запись [`decision:no-lsp`](../records/decisions/no-lsp.json).

## Варианты

1. LSP-сервер: интеграция с редакторами; но долгоживущий процесс и новый протокол.
2. Библиотеки разбора внутри CLI: `markdown-it-py` для токенов, `jsonschema` для схем.

## Решение

Выбран вариант 2: он закрывает задачу в рамках офлайн CLI-first контракта (ADR-0002) без фонового процесса.

## Последствия

- Хорошо: нет демона и протокола; диагностики с точными координатами приходят в конверте.
- Плохо: подсветки в редакторе «на лету» нет — только `validate` и `sync`.

Обзор архитектуры — [arc42](../architecture/arc42.md).
