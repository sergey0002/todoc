---
id: glossary:metadata-filter
title: "Фильтр метаданных"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, metadata-filter]
---

# Фильтр метаданных

Запись термина: [[term:todoc-metadata-filter]].

Условие по полю документа или записи (`--attr-<поле>`, `--status`, `--filter-file`), которое вычисляется до пагинации, поэтому страницы и `total` честные.

Где в коде: `matches_conditions` в `src/todoc/application/filters.py` (`code:todoc-application-filters::matches_conditions`).

Другие названия: `--attr-*`, `filter`.

## Связи

- [07. Поиск и чтение](../../todoc/state/07-search-and-read.md)
