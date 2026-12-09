---
id: doc:projects/todoc/adr/adr-token-links.md
title: "Ссылки и заголовки — из токенов парсера"
doc_type: adr
status: accepted
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: explanation
audience: ["developer", "agent"]
tags: ["adr", "architecture", "markdown", "links"]
legacy_id: "ADR-0011"
---

# Ссылки и заголовки — из токенов парсера

- Статус: accepted
- Дата: 2026-12-07

## Контекст и проблема

Регулярные выражения находили ложные ссылки внутри блоков кода и теряли reference-style ссылки. Запись [`decision:token-links`](../records/decisions/token-links.json).

## Варианты

1. Регулярные выражения по тексту: быстро; но ложные срабатывания и пропуски.
2. Токены `markdown-it-py`; регулярки — только для колонок уже найденной ссылки и wikilinks вне кода.

## Решение

Выбран вариант 2: точные ссылки — основа переписывания при переносе и проверки `markdown.link.*`.

## Последствия

- Хорошо: `docs move` переписывает только настоящие ссылки; блоки кода в документах не ломаются.
- Плохо: ссылки, для которых нет доказуемого диапазона правки, перенос отказывается переписывать (`move.link_unsupported`).

Обзор архитектуры — [arc42](../architecture/arc42.md).
