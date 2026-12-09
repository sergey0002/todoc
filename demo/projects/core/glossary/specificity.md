---
id: glossary:specificity
title: "Специфичность правила"
doc_type: glossary_entry
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, glossary-entry, specificity]
---

# Специфичность правила

Запись термина: [[term:todoc-specificity]].

Вес совпавшего правила типа: число литеральных сегментов маски; точное имя файла (`basename`) — 100, главный файл папки (`main_doc_type`) — 150, `doc_type` из front matter — 200. Побеждает самое специфичное правило; равные дают `ambiguous`.

Где в коде: `literal_segments` в `src/todoc/typing_system/resolver.py` (`code:todoc-typing-system-resolver::literal_segments`).

Другие названия: `specificity`, `специфичность`.

## Связи

- [04. Конфигурация и типы](../../todoc/state/04-config-and-types.md)
