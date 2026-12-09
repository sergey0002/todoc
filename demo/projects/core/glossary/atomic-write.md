---
id: glossary:atomic-write
title: "atomic_write"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, atomic-write]
---

# atomic_write

Запись термина: [[term:todoc-atomic-write]].

Запись файла без полусостояний: временный файл, `fsync`, затем замена; при `exclusive=True` — создание через жёсткую ссылку, которое падает, если файл уже есть.

Где в коде: `atomic_write` в `src/todoc/adapters/filesystem/scanner.py` (`code:todoc-adapters-filesystem-scanner::atomic_write`).

Другие названия: `атомарная запись`.

## Связи

- [09. Хранение и индекс](../../todoc/state/09-storage-and-index.md)
