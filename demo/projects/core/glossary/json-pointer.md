---
id: glossary:json-pointer
title: "JSON Pointer"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, json-pointer]
---

# JSON Pointer

Запись термина: [[term:todoc-json-pointer]].

Адрес внутри JSON по RFC 6901: `""` — весь документ, `/a/0` — элемент, `~0` и `~1` экранируют `~` и `/`. Используется в `location` диагностик схем и в якорях `#/facts`.

Где в коде: `resolve_pointer` в `src/todoc/adapters/formats/jsonfmt.py` (`code:todoc-adapters-formats-jsonfmt::resolve_pointer`).

Другие названия: `RFC 6901`, `pointer`.

## Связи

- [05. Форматы источников](../../todoc/state/05-formats.md)
