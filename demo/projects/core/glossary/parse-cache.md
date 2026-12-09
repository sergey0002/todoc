---
id: glossary:parse-cache
title: "Кэш парсинга"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, parse-cache]
---

# Кэш парсинга

Запись термина: [[term:todoc-parse-cache]].

Разобранные документы в `.todoc/cache/parse/<key>.json`; запись читается, только если совпали хэш содержимого и версия парсера. Кэш — производное, его можно удалить.

Где в коде: `parse_cache_path` в `src/todoc/application/registry.py` (`code:todoc-application-registry::parse_cache_path`).

Другие названия: `parse cache`.

## Связи

- [09. Хранение и индекс](../../todoc/state/09-storage-and-index.md)
